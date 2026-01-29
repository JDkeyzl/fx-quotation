"""
智能报价生成视图
包含数据导入、匹配、手动补全、自动计算等功能
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView, QPushButton,
    QLabel, QFileDialog, QMessageBox, QHeaderView, QAbstractItemView,
    QComboBox, QLineEdit, QDialog, QListWidget, QListWidgetItem,
    QTextEdit, QSplitter, QTabWidget
)
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, Signal, QThread
from PySide6.QtGui import QColor, QBrush
from typing import List, Dict, Optional
from datetime import datetime
import pandas as pd

from src.controllers.quote_controller import QuoteController
from src.utils.data_processor import DataProcessor
from src.utils.logger import get_logger
from src.utils.quote_exporter import QuoteExporter
from src.utils.quote_engine import QuoteEngine
from src.views.column_mapping_dialog import ColumnMappingDialog

logger = get_logger()


class PartSearchDialog(QDialog):
    """零件搜索对话框（用于手动补全）"""
    
    def __init__(self, controller: QuoteController, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.selected_part = None
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("搜索零件")
        self.setModal(True)
        self.resize(600, 400)
        
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # 搜索框
        search_layout = QHBoxLayout()
        search_label = QLabel("搜索:")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入零件编号或名称...")
        self.search_input.textChanged.connect(self.on_search)
        self.search_input.returnPressed.connect(self.on_search)
        
        search_btn = QPushButton("搜索")
        search_btn.clicked.connect(self.on_search)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_btn)
        layout.addLayout(search_layout)
        
        # 结果列表
        self.result_list = QListWidget()
        self.result_list.itemDoubleClicked.connect(self.on_item_selected)
        layout.addWidget(self.result_list)
        
        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept_selection)
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
    
    def on_search(self):
        """执行搜索"""
        keyword = self.search_input.text().strip()
        if not keyword:
            self.result_list.clear()
            return
        
        results = self.controller.search_parts(keyword)
        self.result_list.clear()
        
        for part in results:
            item_text = f"{part['part_number']} - {part['name']}"
            if part['brand']:
                item_text += f" ({part['brand']})"
            
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, part)
            self.result_list.addItem(item)
    
    def on_item_selected(self, item: QListWidgetItem):
        """双击选择项"""
        self.selected_part = item.data(Qt.UserRole)
        self.accept()
    
    def accept_selection(self):
        """确认选择"""
        current_item = self.result_list.currentItem()
        if current_item:
            self.selected_part = current_item.data(Qt.UserRole)
            self.accept()
        else:
            QMessageBox.warning(self, "提示", "请选择一个零件")


class QuoteTableModel(QAbstractTableModel):
    """报价表格模型"""
    
    def __init__(self, data: List[Dict] = None):
        super().__init__()
        self._data = data or []
        self._headers = ['序号', '零件编号', '商品名称', '商品品牌', '商品分类', '数量', '配套单价', '副厂单价', '总价', '状态', '匹配类型', '供应商']
    
    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._data)
    
    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._headers)
    
    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self._headers[section]
        return None
    
    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid():
            return None
        
        row = index.row()
        col = index.column()
        
        if row >= len(self._data):
            return None
        
        row_data = self._data[row]
        
        # 背景颜色（状态标记）
        if role == Qt.BackgroundRole:
            # 异常数据用橙色背景
            if row_data.get('is_error', False):
                return QBrush(QColor(255, 220, 180))  # 浅橙色
            status = row_data.get('status', 'pending')
            if status == 'matched':
                return QBrush(QColor(200, 255, 200))  # 浅绿色
            elif status == 'not_found' or status == 'missing':
                return QBrush(QColor(255, 200, 200))  # 浅红色
            else:
                return None
        
        # 显示数据
        if role == Qt.DisplayRole or role == Qt.EditRole:
            if col == 0:  # 序号
                return str(row + 1)
            elif col == 1:  # 零件编号
                return str(row_data.get('part_number', ''))
            elif col == 2:  # 商品名称
                return str(row_data.get('name', ''))
            elif col == 3:  # 商品品牌
                return str(row_data.get('brand', ''))
            elif col == 4:  # 商品分类
                return str(row_data.get('category', ''))
            elif col == 5:  # 数量
                return str(row_data.get('quantity', 0))
            elif col == 6:  # 配套单价
                price = row_data.get('original_price', 0)
                return f"{price:.2f}" if price else "0.00"
            elif col == 7:  # 副厂单价
                price = row_data.get('aftermarket_price', 0)
                return f"{price:.2f}" if price else "0.00"
            elif col == 8:  # 总价
                return f"{row_data.get('total', 0):.2f}" if row_data.get('total') else "0.00"
            elif col == 9:  # 状态
                # 如果是异常数据，显示异常原因
                if row_data.get('is_error', False):
                    return row_data.get('error_reason', '数据异常')
                status = row_data.get('status', 'pending')
                status_map = {
                    'matched': '已匹配',
                    'not_found': '未找到',
                    'missing': '编号缺失',
                    'manual': '手动补全',
                    'pending': '待处理',
                    'error': '数据异常'
                }
                return status_map.get(status, status)
            elif col == 10:  # 匹配类型
                match_type = row_data.get('match_type', '')
                type_map = {
                    'exact': '精确匹配',
                    'replacement': '替代号',
                    'manual': '手动',
                    '': ''
                }
                return type_map.get(match_type, match_type)
            elif col == 11:  # 供应商
                return row_data.get('supplier_name', '')
        
        return None
    
    def setData(self, index: QModelIndex, value, role: int = Qt.EditRole) -> bool:
        """设置数据（用于编辑）"""
        if not index.isValid() or role != Qt.EditRole:
            return False
        
        row = index.row()
        col = index.column()
        
        if row >= len(self._data):
            return False
        
        row_data = self._data[row]
        
        try:
            if col == 1:  # 零件编号
                row_data['part_number'] = str(value)
            elif col == 2:  # 商品名称
                row_data['name'] = str(value)
            elif col == 3:  # 商品品牌
                row_data['brand'] = str(value)
            elif col == 4:  # 商品分类
                row_data['category'] = str(value)
            elif col == 5:  # 数量
                row_data['quantity'] = float(value) if value else 0
                # 自动计算总价
                price = float(row_data.get('price', 0) or 0)
            elif col == 6:  # 配套单价
                row_data['original_price'] = float(value) if value else 0
                # 更新默认价格并重新计算总价
                row_data['price'] = row_data['original_price']
                quantity = float(row_data.get('quantity', 0) or 0)
                row_data['total'] = quantity * row_data['price']
            elif col == 7:  # 副厂单价
                row_data['aftermarket_price'] = float(value) if value else 0
                # 如果配套单价为空，使用副厂单价作为默认价格
                if not row_data.get('original_price') or row_data.get('original_price') == 0:
                    row_data['price'] = row_data['aftermarket_price']
                    quantity = float(row_data.get('quantity', 0) or 0)
                    row_data['total'] = quantity * row_data['price']
                row_data['total'] = row_data['quantity'] * price
                # 触发整行更新
                self.dataChanged.emit(
                    self.index(row, 0),
                    self.index(row, self.columnCount() - 1),
                    [role]
                )
            elif col == 3:  # 单价
                row_data['price'] = float(value) if value else 0
                # 自动计算总价
                quantity = float(row_data.get('quantity', 0) or 0)
                row_data['total'] = quantity * row_data['price']
                # 触发整行更新
                self.dataChanged.emit(
                    self.index(row, 0),
                    self.index(row, self.columnCount() - 1),
                    [role]
                )
            
            return True
        except Exception as e:
            logger.error(f"设置数据失败: {e}")
            return False
    
    def flags(self, index: QModelIndex) -> Qt.ItemFlags:
        """设置单元格可编辑性"""
        col = index.column()
        # 数量、单价可编辑
        if col in [2, 3]:
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable
    
    def update_data(self, data: List[Dict]):
        """更新表格数据"""
        self.beginResetModel()
        self._data = data
        self.endResetModel()
    
    def get_row_data(self, row: int) -> Optional[Dict]:
        """获取行数据"""
        if 0 <= row < len(self._data):
            return self._data[row]
        return None
    
    def update_row(self, row: int, data: Dict):
        """更新行数据"""
        if 0 <= row < len(self._data):
            self._data[row].update(data)
            # 触发更新
            top_left = self.index(row, 0)
            bottom_right = self.index(row, self.columnCount() - 1)
            self.dataChanged.emit(top_left, bottom_right, [])


class QuoteView(QWidget):
    """智能报价生成视图"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.controller = QuoteController()
        self.data_processor = DataProcessor()
        self.quote_exporter = QuoteExporter()  # 报价单导出器
        self.quote_engine = QuoteEngine()  # 报价引擎
        self.df = None
        self.log_messages = []  # 日志消息列表
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        
        import_btn = QPushButton("导入 Excel")
        import_btn.clicked.connect(self.on_import_excel)
        toolbar_layout.addWidget(import_btn)
        
        match_btn = QPushButton("执行匹配")
        match_btn.clicked.connect(self.on_match_all)
        toolbar_layout.addWidget(match_btn)
        
        export_btn = QPushButton("导出报价单")
        export_btn.clicked.connect(self.on_export_quote)
        toolbar_layout.addWidget(export_btn)
        
        toolbar_layout.addStretch()
        
        layout.addLayout(toolbar_layout)
        
        # 创建分割器（左侧表格，右侧日志面板）
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧：表格视图（使用标签页分离正常数据和异常数据）
        table_widget = QWidget()
        table_layout = QVBoxLayout()
        table_layout.setContentsMargins(0, 0, 0, 0)  # 移除边距
        table_layout.setSpacing(0)  # 移除间距
        table_widget.setLayout(table_layout)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        self.tab_widget.setMinimumHeight(200)  # 设置最小高度，确保可见
        self.tab_widget.setMinimumWidth(400)  # 设置最小宽度
        logger.info("创建标签页组件")
        
        # 正常数据表格
        self.table_view = QTableView()
        self.table_model = QuoteTableModel()
        self.table_view.setModel(self.table_model)
        
        # 设置表格属性
        self.table_view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_view.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_view.setAlternatingRowColors(False)  # 使用自定义颜色
        self.table_view.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.SelectedClicked)
        
        # 设置列宽
        header = self.table_view.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # 序号
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # 零件编号
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # 商品名称
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # 商品品牌
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # 商品分类
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # 数量
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)  # 配套单价
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)  # 副厂单价
        header.setSectionResizeMode(8, QHeaderView.ResizeToContents)  # 总价
        header.setSectionResizeMode(9, QHeaderView.ResizeToContents)  # 状态
        header.setSectionResizeMode(10, QHeaderView.ResizeToContents)  # 匹配类型
        header.setSectionResizeMode(11, QHeaderView.Stretch)  # 供应商
        
        # 连接双击事件（用于手动补全）
        self.table_view.doubleClicked.connect(self.on_cell_double_clicked)
        
        # 连接数据变化事件（用于自动计算）
        self.table_model.dataChanged.connect(self.on_data_changed)
        
        # 连接单击事件（用于切换供应商）
        self.table_view.clicked.connect(self.on_supplier_column_clicked)
        
        self.tab_widget.addTab(self.table_view, "正常数据")
        
        # 异常数据表格
        self.error_table_view = QTableView()
        self.error_table_model = QuoteTableModel()
        self.error_table_view.setModel(self.error_table_model)
        
        # 设置异常数据表格属性
        self.error_table_view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.error_table_view.setSelectionMode(QAbstractItemView.SingleSelection)
        self.error_table_view.setAlternatingRowColors(False)
        self.error_table_view.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.SelectedClicked)
        
        # 设置异常数据表格列宽
        error_header = self.error_table_view.horizontalHeader()
        error_header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # 序号
        error_header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # 零件编号
        error_header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # 商品名称
        error_header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # 商品品牌
        error_header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # 商品分类
        error_header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # 数量
        error_header.setSectionResizeMode(6, QHeaderView.ResizeToContents)  # 配套单价
        error_header.setSectionResizeMode(7, QHeaderView.ResizeToContents)  # 副厂单价
        error_header.setSectionResizeMode(8, QHeaderView.ResizeToContents)  # 总价
        error_header.setSectionResizeMode(9, QHeaderView.ResizeToContents)  # 状态
        error_header.setSectionResizeMode(10, QHeaderView.ResizeToContents)  # 匹配类型
        error_header.setSectionResizeMode(11, QHeaderView.Stretch)  # 供应商
        
        # 连接异常数据表格事件
        self.error_table_view.doubleClicked.connect(self.on_cell_double_clicked)
        self.error_table_view.clicked.connect(self.on_supplier_column_clicked)
        
        self.tab_widget.addTab(self.error_table_view, "异常数据 (0)")
        logger.info(f"已添加异常数据标签页，当前标签页数量: {self.tab_widget.count()}")
        
        # 确保标签页始终可见（即使没有数据也显示）
        self.tab_widget.setVisible(True)
        self.tab_widget.setTabsClosable(False)  # 禁用关闭按钮，确保标签页不会被关闭
        
        table_layout.addWidget(self.tab_widget)
        logger.info("标签页已添加到布局")
        
        # 初始化时更新标签页标题
        self.tab_widget.setTabText(0, "正常数据 (0)")
        self.tab_widget.setTabText(1, "异常数据 (0)")
        logger.info(f"标签页标题已更新，标签页0: '{self.tab_widget.tabText(0)}', 标签页1: '{self.tab_widget.tabText(1)}'")
        
        # 强制显示标签页（调试用）
        logger.info(f"标签页可见性: {self.tab_widget.isVisible()}, 标签页数量: {self.tab_widget.count()}")
        
        # 核准入库按钮
        approve_btn = QPushButton("核准入库")
        approve_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;")
        approve_btn.clicked.connect(self.on_approve_selected)
        table_layout.addWidget(approve_btn)
        
        splitter.addWidget(table_widget)
        
        # 右侧：日志面板
        log_widget = QWidget()
        log_layout = QVBoxLayout()
        log_widget.setLayout(log_layout)
        
        log_label = QLabel("操作日志")
        log_label.setStyleSheet("font-weight: bold; padding: 5px;")
        log_layout.addWidget(log_label)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumWidth(300)
        self.log_text.setStyleSheet("background-color: #f5f5f5; font-family: monospace; font-size: 10pt;")
        log_layout.addWidget(self.log_text)
        
        # 汇总信息（在日志面板底部）
        self.summary_label = QLabel("总项数: 0 | 商品总数: 0 | 人民币总金额: ¥0.00")
        self.summary_label.setStyleSheet("font-weight: bold; padding: 5px; background-color: #e0e0e0;")
        self.summary_label.setWordWrap(True)
        log_layout.addWidget(self.summary_label)
        
        splitter.addWidget(log_widget)
        
        # 设置分割器比例（表格占70%，日志占30%）
        splitter.setStretchFactor(0, 7)
        splitter.setStretchFactor(1, 3)
        
        layout.addWidget(splitter)
    
    def on_import_excel(self):
        """导入 Excel 文件"""
        try:
            # 选择文件
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "选择 Excel 文件",
                "",
                "Excel Files (*.xlsx *.xls);;All Files (*)"
            )
            
            if not file_path:
                return
            
            # 先读取 Excel（不处理，用于列识别）
            from src.utils.excel_handler import ExcelHandler
            excel_handler = ExcelHandler()
            df_raw = excel_handler.read_excel(file_path)
            
            logger.info(f"Excel 原始列名: {list(df_raw.columns)}")
            
            # 检测列映射
            detected_mapping = self.data_processor.detect_columns(df_raw)
            is_valid, missing = self.data_processor.validate_column_mapping(detected_mapping)
            
            # 如果无法唯一确定，弹出对话框
            if not is_valid or missing:
                logger.warning(f"自动列识别失败，缺失列: {missing}")
                dialog = ColumnMappingDialog(df_raw, detected_mapping, self)
                if dialog.exec() == QDialog.Accepted:
                    column_mapping = dialog.get_column_mapping()
                    # 使用手动映射处理
                    self.df = self.data_processor.process_excel(file_path, column_mapping)
                else:
                    return
            else:
                # 使用自动识别的映射处理
                logger.info("✓ 列识别成功，使用自动映射")
                self.df = self.data_processor.process_excel(file_path, detected_mapping)
            
            # 转换为列表格式
            all_data = self.df.to_dict('records')
            
            # 分离正常数据和异常数据
            normal_data = []
            error_data = []
            
            for row_data in all_data:
                # 验证数据是否异常
                is_error, error_reason = self.data_processor.validate_row_data(row_data)
                
                if is_error:
                    # 标记为异常数据
                    row_data['is_error'] = True
                    row_data['error_reason'] = error_reason
                    row_data['status'] = 'error'
                    error_data.append(row_data)
                    self.add_log(f"[异常数据] 行{len(normal_data) + len(error_data)}: {error_reason}")
                else:
                    # 正常数据
                    row_data['is_error'] = False
                    normal_data.append(row_data)
            
            # 更新表格
            self.table_model.update_data(normal_data)
            self.error_table_model.update_data(error_data)
            logger.info(f"表格数据已更新 - 正常数据: {len(normal_data)} 行, 异常数据: {len(error_data)} 行")
            
            # 确保异常数据标签页存在
            if self.tab_widget.count() < 2:
                logger.warning(f"标签页数量不足 ({self.tab_widget.count()})，重新添加异常数据标签页")
                if self.tab_widget.count() == 1:
                    self.tab_widget.addTab(self.error_table_view, f"异常数据 ({len(error_data)})")
                    logger.info("已重新添加异常数据标签页")
            
            # 更新标签页标题，显示数量
            self.tab_widget.setTabText(0, f"正常数据 ({len(normal_data)})")
            if self.tab_widget.count() >= 2:
                self.tab_widget.setTabText(1, f"异常数据 ({len(error_data)})")
            logger.info(f"标签页标题已更新 - 正常数据: {len(normal_data)}, 异常数据: {len(error_data)}, 标签页数量: {self.tab_widget.count()}")
            
            # 强制显示标签页
            self.tab_widget.setVisible(True)
            self.tab_widget.show()  # 确保显示
            
            # 更新汇总（只计算正常数据）
            self.update_summary()
            
            # 显示导入结果
            message = f"成功导入 {len(all_data)} 行数据\n"
            message += f"正常数据: {len(normal_data)} 行\n"
            message += f"异常数据: {len(error_data)} 行"
            if error_data:
                message += "\n\n异常数据已单独显示在\"异常数据\"标签页中，请手动处理。"
            QMessageBox.information(self, "导入完成", message)
            
        except Exception as e:
            logger.error(f"导入 Excel 失败: {e}")
            QMessageBox.critical(self, "错误", f"导入失败:\n{str(e)}")
    
    def on_match_all(self):
        """执行匹配（使用三级匹配逻辑）"""
        if self.table_model.rowCount() == 0:
            QMessageBox.warning(self, "提示", "请先导入数据")
            return
        
        # 检查数据库是否已初始化
        from src.utils.db_manager import get_db_manager
        db_manager = get_db_manager()
        if db_manager.engine is None:
            QMessageBox.warning(self, "提示", "数据库未连接，请先配置数据库连接")
            return
        
        self.add_log("=" * 50)
        self.add_log("开始执行零件匹配任务")
        self.add_log(f"待匹配行数: {self.table_model.rowCount()}")
        self.add_log("=" * 50)
        
        matched_count = 0
        not_found_count = 0
        exact_match_count = 0
        part_number_match_count = 0
        replacement_match_count = 0
        
        try:
            with db_manager.get_session_context() as session:
                for row in range(self.table_model.rowCount()):
                    row_data = self.table_model.get_row_data(row)
                    if not row_data:
                        continue
                    
                    part_number = str(row_data.get('part_number', '')).strip()
                    unit = str(row_data.get('unit', '')).strip()
                    
                    # 如果单位为空，使用默认值"默认"
                    if not unit:
                        unit = '默认'
                        row_data['unit'] = '默认'
                    
                    # 检查编号是否缺失
                    if not part_number:
                        row_data['status'] = 'missing'
                        self.table_model.update_row(row, row_data)
                        not_found_count += 1
                        continue
                    
                    # 清洗零件编号
                    cleaned_part_number = self.quote_engine.clean_part_number(part_number)
                    
                    # 使用 QuoteEngine 进行三级匹配
                    matched_part, match_level, available_units = self.quote_engine.match_part(
                        cleaned_part_number,
                        unit if unit and unit != '默认' else None,  # 如果是默认值，传None让系统匹配
                        session=session
                    )
                    
                    if matched_part:
                        # 匹配成功
                        matched_count += 1
                        row_data['status'] = 'matched'
                        row_data['matched_part_id'] = matched_part['id']
                        
                        # 根据匹配级别设置状态
                        if match_level == 'exact_match':
                            match_type = 'exact'
                            exact_match_count += 1
                            self.add_log(f"[精确匹配] 行{row+1}: {cleaned_part_number} + {unit}")
                        elif match_level == 'part_number_match':
                            match_type = 'part_number'
                            part_number_match_count += 1
                            # 如果有多个单位，需要用户选择
                            if available_units and len(available_units) > 1:
                                row_data['available_units'] = available_units
                                row_data['status'] = 'unit_selection_needed'
                                self.add_log(f"[编号匹配] 行{row+1}: {cleaned_part_number}, 可用单位: {', '.join(available_units)}")
                            else:
                                self.add_log(f"[编号匹配] 行{row+1}: {cleaned_part_number}")
                        elif match_level == 'replacement_match':
                            match_type = 'replacement'
                            replacement_match_count += 1
                            row_data['is_replacement'] = True
                            row_data['original_part_number'] = cleaned_part_number
                            self.add_log(f"[替代号匹配] 行{row+1}: {cleaned_part_number} -> {matched_part['part_number']}")
                        else:
                            match_type = 'unknown'
                        
                        row_data['match_type'] = match_type
                        
                        # 更新零件信息
                        row_data['name'] = matched_part.get('name', '')
                        row_data['brand'] = matched_part.get('brand', '')
                        row_data['category'] = matched_part.get('category', '')
                        if not unit and matched_part.get('unit'):
                            row_data['unit'] = matched_part.get('unit', '')
                        
                        # 更新价格信息
                        row_data['original_price'] = matched_part.get('original_price', 0) or 0
                        row_data['aftermarket_price'] = matched_part.get('aftermarket_price', 0) or 0
                        row_data['supplier_name'] = matched_part.get('supplier_name', '')
                        
                        # 设置默认价格（优先使用配套价）
                        price = matched_part.get('original_price', 0) or matched_part.get('aftermarket_price', 0) or 0
                        row_data['price'] = price
                        
                        # 重新计算总价
                        quantity = float(row_data.get('quantity', 0) or 0)
                        row_data['total'] = quantity * price
                        
                    else:
                        # 未找到
                        not_found_count += 1
                        row_data['status'] = 'not_found'
                        row_data['match_type'] = ''
                        self.add_log(f"[未找到] 行{row+1}: {cleaned_part_number}")
                    
                    self.table_model.update_row(row, row_data)
                    
                    # 每处理50行记录一次进度
                    if (row + 1) % 50 == 0:
                        self.add_log(f"匹配进度: {row + 1}/{self.table_model.rowCount()} (已匹配: {matched_count}, 未找到: {not_found_count})")
            
            self.add_log("=" * 50)
            self.add_log("零件匹配任务完成")
            self.add_log(f"匹配统计: 成功 {matched_count} 条 (精确: {exact_match_count}, 编号: {part_number_match_count}, 替代: {replacement_match_count}), 未找到 {not_found_count} 条")
            self.add_log("=" * 50)
            
            # 更新汇总
            self.update_summary()
            
            QMessageBox.information(
                self,
                "完成",
                f"匹配完成！\n精确匹配: {exact_match_count}\n编号匹配: {part_number_match_count}\n替代号匹配: {replacement_match_count}\n未找到: {not_found_count}"
            )
            
        except Exception as e:
            logger.error(f"匹配失败: {e}")
            self.add_log(f"[错误] 匹配失败: {str(e)}")
            QMessageBox.critical(self, "错误", f"匹配失败:\n{str(e)}")
    
    def on_cell_double_clicked(self, index: QModelIndex):
        """单元格双击事件（用于手动补全）"""
        row = index.row()
        col = index.column()
        
        row_data = self.table_model.get_row_data(row)
        if not row_data:
            return
        
        # 只处理零件编号列（第1列，索引为1）和红色行（未找到的行）
        if col == 1 and row_data.get('status') in ['not_found', 'missing']:
            # 弹出搜索对话框
            dialog = PartSearchDialog(self.controller, self)
            if dialog.exec() == QDialog.Accepted and dialog.selected_part:
                part = dialog.selected_part
                
                # 更新行数据
                row_data['part_number'] = part['part_number']
                row_data['status'] = 'manual'
                row_data['match_type'] = 'manual'
                row_data['matched_part_id'] = part['id']
                
                # 获取供应商价格
                from src.utils.db_manager import get_db_manager
                db_manager = get_db_manager()
                with db_manager.get_session_context() as session:
                    suppliers = self.controller.get_supplier_prices(part['id'], session)
                    row_data['suppliers'] = suppliers  # 保存供应商列表
                    
                    if suppliers:
                        # 使用第一个供应商（最新的）
                        supplier = suppliers[0]
                        row_data['supplier_name'] = supplier['supplier_name']
                        price = supplier.get('original_price') or supplier.get('aftermarket_price')
                        if price:
                            row_data['price'] = price
                            # 重新计算总价
                            quantity = float(row_data.get('quantity', 0) or 0)
                            row_data['total'] = quantity * price
                        
                        # 如果有多供应商，弹出选择对话框
                        if len(suppliers) > 1:
                            self.show_supplier_selection_dialog(row, suppliers)
                
                self.table_model.update_row(row, row_data)
                self.update_summary()
    
    def on_data_changed(self, top_left: QModelIndex, bottom_right: QModelIndex, roles):
        """数据变化事件（自动计算总价）"""
        # 更新汇总
        self.update_summary()
    
    def show_supplier_selection_dialog(self, row: int, suppliers: List[Dict]):
        """显示供应商选择对话框"""
        dialog = QDialog(self)
        dialog.setWindowTitle("选择供应商")
        dialog.setModal(True)
        dialog.resize(400, 300)
        
        layout = QVBoxLayout()
        dialog.setLayout(layout)
        
        label = QLabel("该零件有多个供应商，请选择：")
        layout.addWidget(label)
        
        list_widget = QListWidget()
        for supplier in suppliers:
            price_text = ""
            if supplier.get('original_price'):
                price_text = f"配套价: ¥{supplier['original_price']:.2f}"
            elif supplier.get('aftermarket_price'):
                price_text = f"副厂价: ¥{supplier['aftermarket_price']:.2f}"
            
            item_text = f"{supplier['supplier_name']} - {price_text}"
            if supplier.get('update_date'):
                item_text += f" (更新: {supplier['update_date']})"
            
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, supplier)
            list_widget.addItem(item)
        
        list_widget.setCurrentRow(0)  # 默认选择第一个
        layout.addWidget(list_widget)
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(dialog.accept)
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
        if dialog.exec() == QDialog.Accepted:
            current_item = list_widget.currentItem()
            if current_item:
                supplier = current_item.data(Qt.UserRole)
                row_data = self.table_model.get_row_data(row)
                if row_data:
                    row_data['supplier_name'] = supplier['supplier_name']
                    price = supplier.get('original_price') or supplier.get('aftermarket_price')
                    if price:
                        row_data['price'] = price
                        # 重新计算总价
                        quantity = float(row_data.get('quantity', 0) or 0)
                        row_data['total'] = quantity * price
                    self.table_model.update_row(row, row_data)
                    self.update_summary()
    
    def on_supplier_column_clicked(self, index: QModelIndex):
        """供应商列点击事件（切换供应商）"""
        row = index.row()
        col = index.column()
        
        if col == 7:  # 供应商列
            row_data = self.table_model.get_row_data(row)
            if row_data and row_data.get('suppliers') and len(row_data['suppliers']) > 1:
                self.show_supplier_selection_dialog(row, row_data['suppliers'])
    
    def on_export_quote(self):
        """导出报价单"""
        if self.table_model.rowCount() == 0:
            QMessageBox.warning(self, "提示", "没有数据可导出")
            return
        
        try:
            # 选择保存位置
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "保存报价单",
                f"报价单_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                "Excel Files (*.xlsx);;All Files (*)"
            )
            
            if not file_path:
                return
            
            # 准备表头信息
            header_info = {
                'customer_name': '',  # 可以从对话框获取
                'quote_date': datetime.now().strftime('%Y-%m-%d'),
                'quote_number': f"QT{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'contact': '',
                'phone': '',
            }
            
            # 获取数据
            data = self.table_model._data
            
            # 导出
            success = self.quote_exporter.export_quote(
                file_path=file_path,
                data=data,
                header_info=header_info,
                user_name=self.current_user
            )
            
            if success:
                QMessageBox.information(self, "成功", f"报价单已导出到:\n{file_path}")
            else:
                QMessageBox.critical(self, "失败", "导出报价单失败")
                
        except Exception as e:
            logger.error(f"导出报价单失败: {e}")
            QMessageBox.critical(self, "错误", f"导出失败:\n{str(e)}")
    
    def set_current_user(self, user_name: str):
        """设置当前用户"""
        self.current_user = user_name
    
    def update_summary(self):
        """更新汇总信息"""
        try:
            total_items = 0
            total_quantity = 0.0
            total_amount = 0.0
            
            for row in range(self.table_model.rowCount()):
                row_data = self.table_model.get_row_data(row)
                if row_data:
                    total_items += 1
                    quantity = float(row_data.get('quantity', 0) or 0)
                    total_quantity += quantity
                    total = float(row_data.get('total', 0) or 0)
                    total_amount += total
            
            self.summary_label.setText(
                f"总项数: {total_items} | "
                f"商品总数: {total_quantity:.2f} | "
                f"人民币总金额: ¥{total_amount:.2f}"
            )
        except Exception as e:
            logger.error(f"更新汇总失败: {e}")
    
    def add_log(self, message: str):
        """
        添加日志消息
        
        Args:
            message: 日志消息
        """
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = f"[{timestamp}] {message}"
        self.log_messages.append(log_entry)
        
        # 只保留最近100条日志
        if len(self.log_messages) > 100:
            self.log_messages = self.log_messages[-100:]
        
        # 更新日志显示
        self.log_text.setPlainText('\n'.join(self.log_messages))
        
        # 自动滚动到底部
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def on_approve_selected(self):
        """核准入库：将选中的行价格更新到数据库"""
        selected_indexes = self.table_view.selectedIndexes()
        if not selected_indexes:
            QMessageBox.warning(self, "提示", "请先选择要核准的行")
            return
        
        # 获取选中的行（去重）
        selected_rows = set()
        for index in selected_indexes:
            if index.isValid():
                selected_rows.add(index.row())
        
        if not selected_rows:
            return
        
        # 确认对话框
        reply = QMessageBox.question(
            self,
            "确认",
            f"确定要将 {len(selected_rows)} 行的价格更新到数据库吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        from src.utils.db_manager import get_db_manager
        db_manager = get_db_manager()
        
        success_count = 0
        error_count = 0
        
        try:
            with db_manager.get_session_context() as session:
                for row in selected_rows:
                    row_data = self.table_model.get_row_data(row)
                    if not row_data:
                        continue
                    
                    part_number = str(row_data.get('part_number', '')).strip()
                    unit = str(row_data.get('unit', '')).strip()
                    brand = str(row_data.get('brand', '')).strip() or None
                    
                    # 如果单位为空，使用默认值"默认"
                    if not unit:
                        unit = '默认'
                    
                    # 清洗零件编号
                    cleaned_part_number = self.quote_engine.clean_part_number(part_number)
                    
                    if not cleaned_part_number:
                        self.add_log(f"[错误] 行{row+1}: 编号为空，跳过")
                        error_count += 1
                        continue
                    
                    # 获取价格
                    original_price = float(row_data.get('original_price', 0) or 0)
                    aftermarket_price = float(row_data.get('aftermarket_price', 0) or 0)
                    
                    if original_price == 0 and aftermarket_price == 0:
                        # 尝试从 price 字段获取
                        price = float(row_data.get('price', 0) or 0)
                        if price > 0:
                            original_price = price
                    
                    if original_price == 0 and aftermarket_price == 0:
                        self.add_log(f"[跳过] 行{row+1}: 编号 {cleaned_part_number}, 价格为空")
                        continue
                    
                    # 获取供应商名称（默认使用"默认供应商"）
                    supplier_name = str(row_data.get('supplier_name', '')).strip() or '默认供应商'
                    
                    try:
                        # 使用 upsert_supplier_price 更新价格
                        self.quote_engine.upsert_supplier_price(
                            part_number=cleaned_part_number,
                            unit=unit,
                            brand=brand,
                            supplier_name=supplier_name,
                            original_price=original_price if original_price > 0 else None,
                            aftermarket_price=aftermarket_price if aftermarket_price > 0 else None,
                            session=session
                        )
                        
                        success_count += 1
                        self.add_log(f"[更新] 编号: {cleaned_part_number}, 单位: {unit}, 配套价: {original_price:.2f}, 副厂价: {aftermarket_price:.2f}")
                        
                    except Exception as e:
                        error_count += 1
                        self.add_log(f"[错误] 行{row+1}: {str(e)}")
                        logger.error(f"核准入库失败 - 行{row+1}: {e}")
            
            QMessageBox.information(
                self,
                "完成",
                f"核准完成！\n成功: {success_count} 条\n失败: {error_count} 条"
            )
            
        except Exception as e:
            logger.error(f"核准入库失败: {e}")
            QMessageBox.critical(self, "错误", f"核准入库失败:\n{str(e)}")