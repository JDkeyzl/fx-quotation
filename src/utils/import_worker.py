"""
Excel 导入异步工作线程
使用 QThread 实现异步导入，避免 UI 卡死
"""
from PySide6.QtCore import QThread, Signal
from typing import List, Dict, Optional
from datetime import date, datetime
import pandas as pd

from src.controllers.parts_controller import PartsController
from src.utils.excel_handler import ExcelHandler
from src.utils.logger import get_logger

logger = get_logger()


class ImportWorker(QThread):
    """Excel 导入工作线程"""
    
    # 信号定义
    progress_updated = Signal(int, int, str)  # 当前进度, 总数, 当前处理的零件编号
    import_finished = Signal(bool, str, dict)  # 是否成功, 消息, 统计信息
    error_occurred = Signal(str)  # 错误消息
    
    def __init__(self, file_path: str, column_mapping: Optional[Dict[str, str]] = None):
        """
        初始化导入工作线程
        
        Args:
            file_path: Excel 文件路径
            column_mapping: 列名映射字典 {Excel列名: 标准列名}
        """
        super().__init__()
        self.file_path = file_path
        self.column_mapping = column_mapping or {}
        self.controller = PartsController()
        self.is_cancelled = False
    
    def cancel(self):
        """取消导入"""
        self.is_cancelled = True
        logger.info("导入任务已取消")
    
    def run(self):
        """执行导入任务"""
        try:
            logger.info("=" * 60)
            logger.info("开始 Excel 导入任务")
            logger.info(f"文件路径: {self.file_path}")
            logger.info("=" * 60)
            
            # 读取 Excel 文件
            self.progress_updated.emit(0, 0, "正在读取 Excel 文件...")
            logger.info("正在读取 Excel 文件...")
            df = ExcelHandler.read_excel(self.file_path)
            logger.info(f"✓ Excel 文件读取成功，共 {len(df)} 行数据")
            
            if df.empty:
                error_msg = "Excel 文件为空"
                logger.warning(f"✗ {error_msg}")
                self.error_occurred.emit(error_msg)
                return
            
            # 标准化列名（如果提供了映射）
            if self.column_mapping:
                df = ExcelHandler.normalize_column_names(df, self.column_mapping)
            
            # 检查必需的列
            available_columns = df.columns.tolist()
            logger.info(f"处理后的列名: {available_columns}")
            
            # 验证必需的列是否存在 - 只有编号是必需的
            required_columns = ['part_number']  # 只有编号是必需的
            missing_columns = [col for col in required_columns if col not in available_columns]
            if missing_columns:
                error_msg = f"Excel 文件缺少必需的列: {missing_columns}\n\n请确保 Excel 包含以下列：\n- 商品编号（对应 part_number）"
                logger.error(error_msg)
                self.error_occurred.emit(error_msg)
                return
            
            # 清洗零件编号（如果存在）
            if 'part_number' in df.columns:
                from src.utils.data_processor import DataProcessor
                processor = DataProcessor()
                df['part_number'] = df['part_number'].apply(processor.clean_part_number)
            
            # 统计信息
            stats = {
                'total': len(df),
                'created': 0,
                'updated': 0,
                'skipped': 0,
                'errors': []
            }
            
            # 使用数据库会话上下文（批量处理）
            from src.utils.db_manager import get_db_manager
            db_manager = get_db_manager()
            
            # 先检查数据库中是否有数据（用于调试）
            with db_manager.get_session_context() as check_session:
                from src.models import Part
                existing_count = check_session.query(Part).count()
                if existing_count > 0:
                    logger.warning(f"⚠️ 导入前数据库已有 {existing_count} 条零件记录")
                else:
                    logger.info(f"✓ 导入前数据库为空（0 条记录）")
            
            with db_manager.get_session_context() as session:
                total_rows = len(df)
                
                for index, row in df.iterrows():
                    if self.is_cancelled:
                        self.import_finished.emit(False, "导入已取消", stats)
                        return
                    
                    try:
                        # 获取零件编号
                        part_number = str(row.get('part_number', '')).strip()
                        if not part_number:
                            stats['skipped'] += 1
                            self.progress_updated.emit(index + 1, total_rows, f"跳过空编号行 {index + 1}")
                            continue
                        
                        # 处理单位：如果没有单位或单位为空，使用默认值"默认"
                        unit_value = str(row.get('unit', '')).strip() if pd.notna(row.get('unit')) else None
                        if not unit_value or unit_value == '':
                            unit_value = '默认'
                        
                        # 检查零件是否存在（根据 part_number + unit 查找，因为 SKU 唯一性是 part_number + unit）
                        # 现在数据库约束是 (part_number, unit) 组合唯一，可以直接使用 get_part_by_number_and_unit
                        session.flush()  # 刷新session，使已创建的记录对后续查询可见
                        part = self.controller.get_part_by_number_and_unit(part_number, unit_value, session=session)
                        
                        if part is None:
                            # 零件不存在，创建新零件
                            part = self.controller.create_part(
                                part_number=part_number,
                                name=str(row.get('name', '')).strip() or part_number,
                                brand=str(row.get('brand', '')).strip() if pd.notna(row.get('brand')) else None,
                                unit=unit_value,
                                category=str(row.get('category', '')).strip() if pd.notna(row.get('category')) else None,
                                description=str(row.get('description', '')).strip() if pd.notna(row.get('description')) else None,
                                session=session
                            )
                            session.flush()  # 立即刷新，使新创建的记录对后续查询可见
                            stats['created'] += 1
                            action = "新建"
                            logger.debug(f"新建零件: {part_number} (单位: {unit_value})")
                        else:
                            # 零件已存在，更新零件信息（可选，如果 Excel 中有更新信息）
                            logger.debug(f"找到已存在零件: {part_number} (单位: {unit_value}), ID: {part.id}")
                            # 更新零件信息（可选，如果 Excel 中有更新信息）
                            if 'name' in row and pd.notna(row.get('name')):
                                part.name = str(row.get('name', '')).strip()
                            if 'brand' in row and pd.notna(row.get('brand')):
                                part.brand = str(row.get('brand', '')).strip()
                            # 处理单位：如果没有单位或单位为空，使用默认值"默认"
                            if 'unit' in row and pd.notna(row.get('unit')):
                                unit_value = str(row.get('unit', '')).strip()
                                part.unit = unit_value if unit_value else '默认'
                            elif not part.unit or part.unit.strip() == '':
                                # 如果零件没有单位，也设置默认值
                                part.unit = '默认'
                            if 'category' in row and pd.notna(row.get('category')):
                                part.category = str(row.get('category', '')).strip()
                            if 'description' in row and pd.notna(row.get('description')):
                                part.description = str(row.get('description', '')).strip()
                            
                            session.flush()
                            stats['updated'] += 1
                            action = "更新"
                        
                        # 处理供应商价格（如果 Excel 中有价格信息）
                        # 获取价格值
                        original_price = None
                        aftermarket_price = None
                        
                        if 'original_price' in row and pd.notna(row.get('original_price')):
                            try:
                                price_val = row.get('original_price')
                                if price_val != '' and price_val != 0:
                                    original_price = float(price_val)
                            except (ValueError, TypeError):
                                pass
                        
                        if 'aftermarket_price' in row and pd.notna(row.get('aftermarket_price')):
                            try:
                                price_val = row.get('aftermarket_price')
                                if price_val != '' and price_val != 0:
                                    aftermarket_price = float(price_val)
                            except (ValueError, TypeError):
                                pass
                        
                        # 如果有价格信息，就导入（即使没有供应商名称，使用默认供应商）
                        if original_price is not None or aftermarket_price is not None:
                            # 获取供应商名称，如果没有则使用默认值
                            supplier_name = str(row.get('supplier_name', '')).strip() if pd.notna(row.get('supplier_name')) and str(row.get('supplier_name', '')).strip() else '默认供应商'
                            
                            self.controller.update_supplier_price(
                                part_id=part.id,
                                supplier_name=supplier_name,
                                original_price=original_price,
                                aftermarket_price=aftermarket_price,
                                update_date=None,  # 使用当前日期
                                notes=str(row.get('notes', '')).strip() if pd.notna(row.get('notes')) else None,
                                session=session
                            )
                            logger.debug(f"已导入价格 - 零件: {part_number}, 配套价: {original_price}, 副厂价: {aftermarket_price}, 供应商: {supplier_name}")
                        
                        # 更新进度
                        self.progress_updated.emit(
                            index + 1,
                            total_rows,
                            f"{action}: {part_number}"
                        )
                        
                    except Exception as e:
                        error_msg = f"处理第 {index + 1} 行时出错: {str(e)}"
                        logger.error(error_msg)
                        stats['errors'].append(f"行 {index + 1}: {str(e)}")
                        stats['skipped'] += 1
                        # 如果是数据库事务错误，需要回滚并继续
                        if "Session's transaction has been rolled back" in str(e):
                            try:
                                session.rollback()
                                logger.warning(f"已回滚事务，继续处理下一行")
                            except:
                                pass
                        continue
                
                # 提交所有更改
                session.commit()
            
            # 导入完成
            logger.info("=" * 60)
            logger.info("Excel 导入任务完成")
            logger.info(f"统计信息:")
            logger.info(f"  - 总处理: {stats['total']} 条")
            logger.info(f"  - 新建: {stats['created']} 条")
            logger.info(f"  - 更新: {stats['updated']} 条")
            logger.info(f"  - 跳过: {stats['skipped']} 条")
            if stats['errors']:
                logger.warning(f"  - 错误: {len(stats['errors'])} 条")
            logger.info("=" * 60)
            
            success_msg = f"导入完成！共处理 {stats['total']} 条，新建 {stats['created']} 条，更新 {stats['updated']} 条，跳过 {stats['skipped']} 条"
            if stats['errors']:
                success_msg += f"，错误 {len(stats['errors'])} 条"
            
            self.import_finished.emit(True, success_msg, stats)
            
        except Exception as e:
            error_msg = f"导入失败: {str(e)}"
            logger.error(error_msg)
            self.error_occurred.emit(error_msg)
