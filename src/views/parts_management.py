"""
基础库管理视图
Tab 页面：搜索栏、QTableView、导入/导出按钮
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView, QLineEdit,
    QPushButton, QLabel, QProgressDialog, QMessageBox, QFileDialog,
    QHeaderView, QAbstractItemView, QDialog, QTabWidget
)
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, Signal, QThread
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from typing import List, Dict
import os
import pandas as pd

from src.controllers.parts_controller import PartsController
from src.utils.import_worker import ImportWorker
from src.utils.logger import get_logger
from src.utils.db_manager import get_db_manager
from src.utils.data_processor import DataProcessor
from src.views.column_mapping_dialog import ColumnMappingDialog

logger = get_logger()


class PartsTableModel(QAbstractTableModel):
    """零件表格模型"""
    
    def __init__(self, data: List[Dict] = None):
        super().__init__()
        self._data = data or []
        self._headers = ['序号', 'ID', '商品编号', '名称', '品牌', '单位', '分类', '配套单价', '副厂单价', '更新时间']
    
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
        
        if role == Qt.DisplayRole:
            row = index.row()
            col = index.column()
            
            if row < len(self._data):
                part = self._data[row]
                if col == 0:  # 序号
                    return str(row + 1)
                elif col == 1:  # ID
                    return str(part.get('id', ''))
                elif col == 2:  # 商品编号
                    return part.get('part_number', '')
                elif col == 3:  # 名称
                    return part.get('name', '')
                elif col == 4:  # 品牌
                    return part.get('brand', '')
                elif col == 5:  # 单位
                    return part.get('unit', '')
                elif col == 6:  # 分类
                    return part.get('category', '')
                elif col == 7:  # 配套单价
                    price = part.get('original_price', 0)
                    return f"{price:.2f}" if price and price > 0 else ""
                elif col == 8:  # 副厂单价
                    price = part.get('aftermarket_price', 0)
                    return f"{price:.2f}" if price and price > 0 else ""
                elif col == 9:  # 更新时间
                    updated_at = part.get('updated_at', '')
                    if updated_at:
                        # 只显示年月日，不显示时分秒
                        if isinstance(updated_at, str):
                            # 如果是字符串，尝试解析
                            try:
                                from datetime import datetime
                                if 'T' in updated_at:
                                    # ISO格式: 2024-01-01T12:00:00
                                    dt = datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
                                elif ' ' in updated_at:
                                    # 标准格式: 2024-01-01 12:00:00
                                    dt = datetime.strptime(updated_at.split('.')[0], '%Y-%m-%d %H:%M:%S')
                                else:
                                    # 只有日期: 2024-01-01
                                    return updated_at
                                return dt.strftime('%Y-%m-%d')
                            except:
                                # 解析失败，返回原值的前10个字符（通常是日期部分）
                                return str(updated_at)[:10] if len(str(updated_at)) >= 10 else str(updated_at)
                        elif hasattr(updated_at, 'strftime'):
                            # 如果是datetime对象
                            return updated_at.strftime('%Y-%m-%d')
                        else:
                            return str(updated_at)[:10] if len(str(updated_at)) >= 10 else str(updated_at)
                    return ''
        
        return None
    
    def update_data(self, data: List[Dict]):
        """更新表格数据"""
        self.beginResetModel()
        self._data = data
        self.endResetModel()
    
    def clear(self):
        """清空表格数据"""
        self.beginResetModel()
        self._data = []
        self.endResetModel()


class PartsManagementView(QWidget):
    """基础库管理视图"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.controller = PartsController()
        self.import_worker = None
        self.progress_dialog = None
        self.data_processor = DataProcessor()  # 使用统一的数据处理器
        # 存储异常数据（用于导入时显示，累积显示）
        self.error_data_list = []
        self.init_ui()
        self.load_data()
    
    def clear_error_data(self):
        """清除异常数据（仅在清空数据库时调用）"""
        self.error_data_list = []
        self.error_table_model.update_data([])
        if self.tab_widget.count() >= 3:
            self.tab_widget.setTabText(2, "异常数据 (0)")
        logger.info("异常数据已清除")
    
    def init_ui(self):
        """初始化用户界面"""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # 搜索栏
        search_layout = QHBoxLayout()
        search_label = QLabel("搜索:")
        search_label.setFixedWidth(50)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入商品编号或名称进行搜索...")
        self.search_input.textChanged.connect(self.on_search_changed)
        self.search_input.returnPressed.connect(self.on_search)
        
        search_btn = QPushButton("搜索")
        search_btn.clicked.connect(self.on_search)
        search_btn.setFixedWidth(80)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_btn)
        search_layout.addStretch()
        
        layout.addLayout(search_layout)
        
        # 创建标签页，分别显示有价格的零件和无价格的零件
        self.tab_widget = QTabWidget()
        
        # 主表格（有价格的零件）
        self.table_view = QTableView()
        self.table_model = PartsTableModel()
        self.table_view.setModel(self.table_model)
        
        # 设置主表格属性
        self.table_view.setSelectionBehavior(QAbstractItemView.SelectItems)  # 允许选择单个单元格
        self.table_view.setSelectionMode(QAbstractItemView.ExtendedSelection)  # 允许多选
        self.table_view.setAlternatingRowColors(True)
        self.table_view.setSortingEnabled(True)
        # 启用文本选择和复制
        self.table_view.setTextElideMode(Qt.ElideRight)
        # 添加复制快捷键
        copy_shortcut = QShortcut(QKeySequence.Copy, self.table_view)
        copy_shortcut.activated.connect(self.copy_selected_text)
        
        # 设置主表格列宽（优化列宽，避免横向滚动）
        header = self.table_view.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)  # 序号 - 固定宽度
        header.resizeSection(0, 50)
        header.setSectionResizeMode(1, QHeaderView.Fixed)  # ID - 固定宽度
        header.resizeSection(1, 60)
        header.setSectionResizeMode(2, QHeaderView.Interactive)  # 商品编号 - 可调整
        header.resizeSection(2, 120)
        header.setSectionResizeMode(3, QHeaderView.Stretch)  # 名称（自适应）
        header.setSectionResizeMode(4, QHeaderView.Interactive)  # 品牌 - 可调整
        header.resizeSection(4, 80)
        header.setSectionResizeMode(5, QHeaderView.Fixed)  # 单位 - 固定宽度
        header.resizeSection(5, 50)
        header.setSectionResizeMode(6, QHeaderView.Interactive)  # 分类 - 可调整
        header.resizeSection(6, 80)
        header.setSectionResizeMode(7, QHeaderView.Fixed)  # 配套单价 - 固定宽度
        header.resizeSection(7, 90)
        header.setSectionResizeMode(8, QHeaderView.Fixed)  # 副厂单价 - 固定宽度
        header.resizeSection(8, 90)
        header.setSectionResizeMode(9, QHeaderView.Fixed)  # 更新时间 - 固定宽度
        header.resizeSection(9, 100)
        
        self.tab_widget.addTab(self.table_view, "有价格零件")
        
        # 无价格零件表格
        self.no_price_table_view = QTableView()
        self.no_price_table_model = PartsTableModel()
        self.no_price_table_view.setModel(self.no_price_table_model)
        
        # 异常数据表格（用于显示导入时的异常数据）
        self.error_table_view = QTableView()
        self.error_table_model = PartsTableModel()
        self.error_table_view.setModel(self.error_table_model)
        
        # 设置无价格表格属性
        self.no_price_table_view.setSelectionBehavior(QAbstractItemView.SelectItems)  # 允许选择单个单元格
        self.no_price_table_view.setSelectionMode(QAbstractItemView.ExtendedSelection)  # 允许多选
        self.no_price_table_view.setAlternatingRowColors(True)
        self.no_price_table_view.setSortingEnabled(True)
        # 启用文本选择和复制
        self.no_price_table_view.setTextElideMode(Qt.ElideRight)
        # 添加复制快捷键
        copy_shortcut_no_price = QShortcut(QKeySequence.Copy, self.no_price_table_view)
        copy_shortcut_no_price.activated.connect(self.copy_selected_text_no_price)
        
        # 设置无价格表格列宽（相同设置）
        no_price_header = self.no_price_table_view.horizontalHeader()
        no_price_header.setSectionResizeMode(0, QHeaderView.Fixed)  # 序号 - 固定宽度
        no_price_header.resizeSection(0, 50)
        no_price_header.setSectionResizeMode(1, QHeaderView.Fixed)  # ID - 固定宽度
        no_price_header.resizeSection(1, 60)
        no_price_header.setSectionResizeMode(2, QHeaderView.Interactive)  # 商品编号 - 可调整
        no_price_header.resizeSection(2, 120)
        no_price_header.setSectionResizeMode(3, QHeaderView.Stretch)  # 名称（自适应）
        no_price_header.setSectionResizeMode(4, QHeaderView.Interactive)  # 品牌 - 可调整
        no_price_header.resizeSection(4, 80)
        no_price_header.setSectionResizeMode(5, QHeaderView.Fixed)  # 单位 - 固定宽度
        no_price_header.resizeSection(5, 50)
        no_price_header.setSectionResizeMode(6, QHeaderView.Interactive)  # 分类 - 可调整
        no_price_header.resizeSection(6, 80)
        no_price_header.setSectionResizeMode(7, QHeaderView.Fixed)  # 配套单价 - 固定宽度
        no_price_header.resizeSection(7, 90)
        no_price_header.setSectionResizeMode(8, QHeaderView.Fixed)  # 副厂单价 - 固定宽度
        no_price_header.resizeSection(8, 90)
        no_price_header.setSectionResizeMode(9, QHeaderView.Fixed)  # 更新时间 - 固定宽度
        no_price_header.resizeSection(9, 100)
        
        self.tab_widget.addTab(self.no_price_table_view, "无价格零件")
        
        # 设置异常数据表格属性
        self.error_table_view.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.error_table_view.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.error_table_view.setAlternatingRowColors(True)
        self.error_table_view.setSortingEnabled(True)
        self.error_table_view.setTextElideMode(Qt.ElideRight)
        copy_shortcut_error = QShortcut(QKeySequence.Copy, self.error_table_view)
        copy_shortcut_error.activated.connect(self.copy_selected_text_error)
        
        # 设置异常数据表格列宽（与主表格相同）
        error_header = self.error_table_view.horizontalHeader()
        error_header.setSectionResizeMode(0, QHeaderView.Fixed)
        error_header.resizeSection(0, 50)
        error_header.setSectionResizeMode(1, QHeaderView.Fixed)
        error_header.resizeSection(1, 60)
        error_header.setSectionResizeMode(2, QHeaderView.Interactive)
        error_header.resizeSection(2, 120)
        error_header.setSectionResizeMode(3, QHeaderView.Stretch)
        error_header.setSectionResizeMode(4, QHeaderView.Interactive)
        error_header.resizeSection(4, 80)
        error_header.setSectionResizeMode(5, QHeaderView.Fixed)
        error_header.resizeSection(5, 50)
        error_header.setSectionResizeMode(6, QHeaderView.Interactive)
        error_header.resizeSection(6, 80)
        error_header.setSectionResizeMode(7, QHeaderView.Fixed)
        error_header.resizeSection(7, 90)
        error_header.setSectionResizeMode(8, QHeaderView.Fixed)
        error_header.resizeSection(8, 90)
        error_header.setSectionResizeMode(9, QHeaderView.Fixed)
        error_header.resizeSection(9, 100)
        
        self.tab_widget.addTab(self.error_table_view, "异常数据 (0)")
        
        layout.addWidget(self.tab_widget)
        
        # 存储异常数据（用于导入时显示）
        self.error_data_list = []
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: gray; padding: 5px;")
        layout.addWidget(self.status_label)
        
        # 按钮栏
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        # 导入按钮
        import_btn = QPushButton("导入 Excel")
        import_btn.setFixedWidth(120)
        import_btn.clicked.connect(self.on_import_excel)
        button_layout.addWidget(import_btn)
        
        # 导出按钮
        export_btn = QPushButton("导出 Excel")
        export_btn.setFixedWidth(120)
        export_btn.clicked.connect(self.on_export_excel)
        button_layout.addWidget(export_btn)
        
        # 刷新按钮
        refresh_btn = QPushButton("刷新")
        refresh_btn.setFixedWidth(80)
        refresh_btn.clicked.connect(self.load_data)
        button_layout.addWidget(refresh_btn)
        
        layout.addLayout(button_layout)
    
    def load_data(self, keyword: str = ""):
        """加载零件数据（分为有价格和无价格两部分）"""
        try:
            # 检查数据库是否已初始化
            db_manager = get_db_manager()
            if db_manager.engine is None:
                self.status_label.setText("数据库未连接，请先配置数据库")
                self.table_model.update_data([])
                self.no_price_table_model.update_data([])
                self.error_table_model.update_data([])  # 清除异常数据
                self.error_data_list = []  # 清除异常数据列表
                if hasattr(self, 'tab_widget') and self.tab_widget.count() >= 3:
                    self.tab_widget.setTabText(2, "异常数据 (0)")
                return
            
            self.status_label.setText("正在加载数据...")
            # 加载所有数据，不限制数量（传入一个很大的limit值）
            parts, total = self.controller.search_parts(keyword=keyword, limit=100000)
            
            # 分离有价格和无价格的零件
            parts_with_price = []
            parts_without_price = []
            
            for part in parts:
                # 获取价格，处理 None、0、空字符串等情况
                original_price = part.get('original_price', 0)
                aftermarket_price = part.get('aftermarket_price', 0)
                
                # 转换为数值进行比较（处理 Decimal、float、int、None 等类型）
                try:
                    original_val = float(original_price) if original_price is not None else 0.0
                except (ValueError, TypeError):
                    original_val = 0.0
                
                try:
                    aftermarket_val = float(aftermarket_price) if aftermarket_price is not None else 0.0
                except (ValueError, TypeError):
                    aftermarket_val = 0.0
                
                # 如果两个价格都没有（都是0或空），放入无价格列表
                if original_val == 0.0 and aftermarket_val == 0.0:
                    parts_without_price.append(part)
                else:
                    parts_with_price.append(part)
            
            # 更新表格
            self.table_model.update_data(parts_with_price)
            self.no_price_table_model.update_data(parts_without_price)
            
            # 注意：刷新数据时不清除异常数据，异常数据只在清空数据库时清除
            # 更新异常数据表格显示（如果存在）
            if hasattr(self, 'error_data_list') and self.error_data_list and len(self.error_data_list) > 0:
                error_display_data = []
                for row in self.error_data_list:
                    error_display_data.append({
                        'id': '',
                        'part_number': row.get('part_number', ''),
                        'name': row.get('name', ''),
                        'brand': row.get('brand', ''),
                        'unit': row.get('unit', '默认'),
                        'category': row.get('category', ''),
                        'original_price': row.get('original_price', 0),
                        'aftermarket_price': row.get('aftermarket_price', 0),
                        'updated_at': '',
                        'error_reason': row.get('error_reason', '')
                    })
                self.error_table_model.update_data(error_display_data)
                if self.tab_widget.count() >= 3:
                    self.tab_widget.setTabText(2, f"异常数据 ({len(self.error_data_list)})")
            else:
                if self.tab_widget.count() >= 3:
                    self.tab_widget.setTabText(2, "异常数据 (0)")
            
            # 更新标签页标题，显示数量
            self.tab_widget.setTabText(0, f"有价格零件 ({len(parts_with_price)})")
            self.tab_widget.setTabText(1, f"无价格零件 ({len(parts_without_price)})")
            
            self.status_label.setText(f"共 {total} 条记录（有价格: {len(parts_with_price)}, 无价格: {len(parts_without_price)}）")
            logger.info(f"加载零件数据: 有价格 {len(parts_with_price)} 条, 无价格 {len(parts_without_price)} 条")
            
            # 如果有无价格零件，确保标签页可见
            if len(parts_without_price) > 0:
                logger.info(f"发现 {len(parts_without_price)} 个无价格零件，标签页应该可见")
        except RuntimeError as e:
            if "数据库未初始化" in str(e):
                self.status_label.setText("数据库未连接，请先配置数据库")
                self.table_model.update_data([])
                self.no_price_table_model.update_data([])
                # 数据库未初始化时，清除异常数据（因为没有数据库，异常数据也没有意义）
                self.error_table_model.update_data([])
                self.error_data_list = []
                if hasattr(self, 'tab_widget') and self.tab_widget.count() >= 3:
                    self.tab_widget.setTabText(2, "异常数据 (0)")
            else:
                self.status_label.setText(f"加载数据失败: {str(e)}")
                logger.error(f"加载零件数据失败: {e}")
                # 其他错误不清除异常数据
        except Exception as e:
            self.status_label.setText(f"加载数据失败: {str(e)}")
            logger.error(f"加载零件数据失败: {e}")
            # 不显示弹窗，只在状态栏显示错误
    
    def on_search_changed(self, text: str):
        """搜索输入变化时的处理（实时搜索，可选）"""
        # 可以在这里实现实时搜索，但为了性能考虑，使用按钮触发搜索
        pass
    
    def on_search(self):
        """执行搜索"""
        keyword = self.search_input.text().strip()
        self.load_data(keyword)
    
    def on_import_excel(self):
        """导入 Excel 文件"""
        # 检查数据库是否已初始化
        db_manager = get_db_manager()
        if db_manager.engine is None:
            QMessageBox.warning(self, "提示", "数据库未连接，请先配置数据库连接")
            return
        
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
            
            # 使用 DataProcessor 处理 Excel（自动识别列名）
            try:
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
                        df_processed = self.data_processor.process_excel(file_path, column_mapping)
                    else:
                        return
                else:
                    # 使用自动识别的映射处理
                    logger.info("✓ 列识别成功，使用自动映射")
                    df_processed = self.data_processor.process_excel(file_path, detected_mapping)
                
                # 分离正常数据和异常数据
                all_data = df_processed.to_dict('records')
                normal_data = []
                error_data = []
                
                for row_data in all_data:
                    # 验证数据是否异常
                    is_error, error_reason = self.data_processor.validate_row_data(row_data)
                    
                    if is_error:
                        # 标记为异常数据，添加错误原因
                        row_data['is_error'] = True
                        row_data['error_reason'] = error_reason
                        error_data.append(row_data)
                        logger.warning(f"[异常数据] 零件编号: {row_data.get('part_number', 'N/A')}, 原因: {error_reason}")
                    else:
                        # 正常数据
                        row_data['is_error'] = False
                        normal_data.append(row_data)
                
                logger.info(f"数据分离完成 - 正常数据: {len(normal_data)} 行, 异常数据: {len(error_data)} 行")
                
                # 将新发现的异常数据追加到现有异常数据列表中（累积显示）
                if error_data:
                    # 追加到现有异常数据列表
                    if not hasattr(self, 'error_data_list') or self.error_data_list is None:
                        self.error_data_list = []
                    self.error_data_list.extend(error_data)
                    logger.info(f"异常数据已累积，当前总数: {len(self.error_data_list)} 条（本次新增 {len(error_data)} 条）")
                
                # 更新异常数据表格（显示所有累积的异常数据）
                if hasattr(self, 'error_data_list') and self.error_data_list and len(self.error_data_list) > 0:
                    # 将异常数据转换为表格显示格式
                    error_display_data = []
                    for row in self.error_data_list:
                        error_display_data.append({
                            'id': '',
                            'part_number': row.get('part_number', ''),
                            'name': row.get('name', ''),
                            'brand': row.get('brand', ''),
                            'unit': row.get('unit', '默认'),
                            'category': row.get('category', ''),
                            'original_price': row.get('original_price', 0),
                            'aftermarket_price': row.get('aftermarket_price', 0),
                            'updated_at': '',
                            'error_reason': row.get('error_reason', '')
                        })
                    self.error_table_model.update_data(error_display_data)
                    self.tab_widget.setTabText(2, f"异常数据 ({len(self.error_data_list)})")
                else:
                    # 如果没有异常数据，保持空列表
                    if not hasattr(self, 'error_data_list'):
                        self.error_data_list = []
                    if len(self.error_data_list) == 0:
                        self.error_table_model.update_data([])
                        self.tab_widget.setTabText(2, "异常数据 (0)")
                
                # 只将正常数据保存为临时文件，供 ImportWorker 使用
                if normal_data:
                    df_normal = pd.DataFrame(normal_data)
                    # 移除错误相关列
                    if 'is_error' in df_normal.columns:
                        df_normal = df_normal.drop(columns=['is_error'])
                    if 'error_reason' in df_normal.columns:
                        df_normal = df_normal.drop(columns=['error_reason'])
                    
                    import tempfile
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')
                    temp_file.close()
                    df_normal.to_excel(temp_file.name, index=False)
                    self._temp_file_path = temp_file.name
                    file_path = temp_file.name
                    logger.info(f"已保存正常数据到临时文件: {temp_file.name} ({len(normal_data)} 行)")
                    
                    # 将处理后的 DataFrame 转换为列名映射字典（用于 ImportWorker）
                    column_mapping = {}  # 空映射，因为列已经处理过了
                else:
                    # 没有正常数据，直接返回
                    QMessageBox.warning(self, "提示", f"所有数据均为异常数据，共 {len(error_data)} 行。\n请检查数据后重新导入。")
                    return
                
            except Exception as e:
                logger.error(f"处理 Excel 文件失败: {e}")
                QMessageBox.critical(self, "错误", f"处理 Excel 文件失败:\n{str(e)}")
                return
            
            # 创建进度对话框
            self.progress_dialog = QProgressDialog("正在导入数据...", "取消", 0, 100, self)
            self.progress_dialog.setWindowTitle("导入进度")
            self.progress_dialog.setWindowModality(Qt.WindowModal)
            self.progress_dialog.setAutoClose(False)
            self.progress_dialog.setAutoReset(False)
            self.progress_dialog.show()
            
            # 创建工作线程
            self.import_worker = ImportWorker(file_path, column_mapping)
            
            # 连接信号
            self.import_worker.progress_updated.connect(self.on_import_progress)
            self.import_worker.import_finished.connect(self.on_import_finished)
            self.import_worker.error_occurred.connect(self.on_import_error)
            
            # 连接取消按钮
            self.progress_dialog.canceled.connect(self.import_worker.cancel)
            
            # 启动工作线程
            self.import_worker.start()
            
        except Exception as e:
            logger.error(f"导入 Excel 失败: {e}")
            QMessageBox.critical(self, "错误", f"导入失败:\n{str(e)}")
    
    def on_import_progress(self, current: int, total: int, message: str):
        """导入进度更新"""
        if self.progress_dialog:
            if total > 0:
                progress = int((current / total) * 100)
                self.progress_dialog.setValue(progress)
                self.progress_dialog.setLabelText(f"正在导入: {message}\n进度: {current}/{total}")
            else:
                self.progress_dialog.setLabelText(f"正在导入: {message}")
    
    def on_import_finished(self, success: bool, message: str, stats: dict):
        """导入完成"""
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        
        if success:
            # 如果有异常数据，在消息中提示
            error_count = len(self.error_data_list) if hasattr(self, 'error_data_list') else 0
            if error_count > 0:
                message += f"\n\n注意：发现 {error_count} 行异常数据，已显示在'异常数据'标签页中，请手动处理。"
            QMessageBox.information(self, "导入完成", message)
            
            # 刷新数据（load_data 方法已经会保留异常数据，不需要额外处理）
            self.load_data(self.search_input.text().strip())
        else:
            QMessageBox.warning(self, "导入失败", message)
        
        self.import_worker = None
    
    def on_import_error(self, error_message: str):
        """导入错误"""
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        
        # 清理临时文件（如果存在）
        if hasattr(self, '_temp_file_path') and os.path.exists(self._temp_file_path):
            try:
                os.unlink(self._temp_file_path)
                logger.info(f"已删除临时文件: {self._temp_file_path}")
            except Exception as e:
                logger.warning(f"删除临时文件失败: {e}")
        
        QMessageBox.critical(self, "导入错误", error_message)
        self.import_worker = None
    
    def on_export_excel(self):
        """导出 Excel 文件"""
        # 检查数据库是否已初始化
        db_manager = get_db_manager()
        if db_manager.engine is None:
            QMessageBox.warning(self, "提示", "数据库未连接，请先配置数据库连接")
            return
        
        try:
            # 选择保存位置
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "保存 Excel 文件",
                f"零件数据_{self.get_timestamp()}.xlsx",
                "Excel Files (*.xlsx);;All Files (*)"
            )
            
            if not file_path:
                return
            
            self.status_label.setText("正在导出数据...")
            
            # 执行导出
            success = self.controller.export_parts(file_path)
            
            if success:
                self.status_label.setText(f"数据已导出到: {file_path}")
                QMessageBox.information(self, "导出成功", f"数据已成功导出到:\n{file_path}")
            else:
                self.status_label.setText("导出失败")
                QMessageBox.critical(self, "导出失败", "导出数据时发生错误")
                
        except Exception as e:
            logger.error(f"导出 Excel 失败: {e}")
            QMessageBox.critical(self, "错误", f"导出失败:\n{str(e)}")
    
    def get_timestamp(self) -> str:
        """获取时间戳字符串"""
        from datetime import datetime
        return datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def copy_selected_text(self):
        """复制主表格中选中的文本"""
        self._copy_table_text(self.table_view)
    
    def copy_selected_text_no_price(self):
        """复制无价格表格中选中的文本"""
        self._copy_table_text(self.no_price_table_view)
    
    def copy_selected_text_error(self):
        """复制异常数据表格中选中的文本"""
        self._copy_table_text(self.error_table_view)
    
    def _copy_table_text(self, table_view: QTableView):
        """复制表格中选中的文本到剪贴板"""
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QClipboard
        
        selected_indexes = table_view.selectedIndexes()
        if not selected_indexes:
            return
        
        # 按行和列排序
        selected_indexes.sort(key=lambda idx: (idx.row(), idx.column()))
        
        # 收集文本
        texts = []
        current_row = -1
        row_texts = []
        
        for index in selected_indexes:
            if index.isValid():
                # 如果是新的一行，保存上一行并开始新行
                if current_row != -1 and index.row() != current_row:
                    texts.append('\t'.join(row_texts))
                    row_texts = []
                
                # 获取单元格文本
                text = table_view.model().data(index, Qt.DisplayRole)
                if text is None:
                    text = ""
                row_texts.append(str(text))
                current_row = index.row()
        
        # 添加最后一行
        if row_texts:
            texts.append('\t'.join(row_texts))
        
        # 复制到剪贴板
        if texts:
            clipboard = QApplication.clipboard()
            clipboard.setText('\n'.join(texts))
            logger.debug(f"已复制 {len(texts)} 行文本到剪贴板")