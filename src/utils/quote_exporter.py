"""
报价单导出工具
使用 pandas 和 openpyxl 生成标准的 Excel 报价单
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime
from typing import List, Dict, Optional
from .logger import get_logger

logger = get_logger()


class QuoteExporter:
    """报价单导出器"""
    
    def __init__(self):
        pass
    
    def export_quote(
        self,
        file_path: str,
        data: List[Dict],
        header_info: Optional[Dict] = None,
        user_name: Optional[str] = None
    ) -> bool:
        """
        导出报价单到 Excel
        
        Args:
            file_path: 输出文件路径
            data: 报价数据列表
            header_info: 表头信息（客户名称、日期等）
            user_name: 生成报价的用户名称
            
        Returns:
            bool: 是否成功
        """
        try:
            wb = Workbook()
            ws = wb.active
            ws.title = "报价单"
            
            # 设置表头信息
            row = 1
            self._write_header(ws, header_info or {}, user_name, row)
            row += 6  # 表头占6行
            
            # 写入商品清单
            self._write_items(ws, data, row)
            
            # 设置列宽
            self._adjust_column_width(ws)
            
            # 保存文件
            wb.save(file_path)
            logger.info(f"成功导出报价单到: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"导出报价单失败: {e}")
            return False
    
    def _write_header(self, ws, header_info: Dict, user_name: Optional[str], start_row: int):
        """写入表头信息"""
        # 标题
        title_cell = ws.cell(start_row, 1, "报价单")
        title_cell.font = Font(size=18, bold=True)
        title_cell.alignment = Alignment(horizontal='center', vertical='center')
        ws.merge_cells(f'A{start_row}:H{start_row}')
        
        # 表头信息
        row = start_row + 1
        info_items = [
            ("客户名称", header_info.get('customer_name', '')),
            ("报价日期", header_info.get('quote_date', datetime.now().strftime('%Y-%m-%d'))),
            ("报价单号", header_info.get('quote_number', '')),
            ("联系人", header_info.get('contact', '')),
            ("联系电话", header_info.get('phone', '')),
        ]
        
        col = 1
        for label, value in info_items:
            ws.cell(row, col, label + ":")
            ws.cell(row, col).font = Font(bold=True)
            ws.cell(row, col + 1, value)
            col += 2
            if col > 7:
                col = 1
                row += 1
        
        # 生成人信息
        if user_name:
            ws.cell(row, 1, "生成人:")
            ws.cell(row, 1).font = Font(bold=True)
            ws.cell(row, 2, user_name)
            row += 1
        
        # 空行
        row += 1
    
    def _write_items(self, ws, data: List[Dict], start_row: int):
        """写入商品清单"""
        # 表头行
        headers = ['序号', '零件编号', '名称', '品牌', '数量', '单位', '单价', '金额', '备注']
        header_row = start_row
        
        # 设置表头样式
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_alignment = Alignment(horizontal='center', vertical='center')
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(header_row, col_idx, header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_alignment
            cell.border = border
        
        # 数据行
        total_amount = 0
        for idx, item in enumerate(data, 1):
            row = header_row + idx
            
            # 获取零件信息（如果有匹配的零件）
            part_id = item.get('matched_part_id')
            part_name = item.get('name', '')
            part_brand = item.get('brand', '')
            part_unit = item.get('unit', '')
            
            # 如果匹配了零件，尝试获取详细信息
            if part_id:
                from src.utils.db_manager import get_db_manager
                from src.models import Part
                db_manager = get_db_manager()
                try:
                    with db_manager.get_session_context() as session:
                        part = session.query(Part).filter(Part.id == part_id).first()
                        if part:
                            if not part_name:
                                part_name = part.name or ''
                            if not part_brand:
                                part_brand = part.brand or ''
                            if not part_unit:
                                part_unit = part.unit or ''
                except Exception as e:
                    logger.warning(f"获取零件信息失败: {e}")
            
            # 填充数据
            row_data = [
                idx,  # 序号
                item.get('part_number', ''),  # 零件编号
                part_name,  # 名称
                part_brand,  # 品牌
                item.get('quantity', 0),  # 数量
                part_unit,  # 单位
                item.get('price', 0),  # 单价
                item.get('total', 0),  # 金额
                item.get('notes', ''),  # 备注
            ]
            
            for col_idx, value in enumerate(row_data, 1):
                cell = ws.cell(row, col_idx, value)
                cell.border = border
                cell.alignment = Alignment(horizontal='left', vertical='center')
                
                # 数字列右对齐
                if col_idx in [1, 5, 7, 8]:  # 序号、数量、单价、金额
                    cell.alignment = Alignment(horizontal='right', vertical='center')
                    if col_idx in [7, 8]:  # 单价、金额
                        cell.number_format = '#,##0.00'
            
            total_amount += float(item.get('total', 0) or 0)
        
        # 合计行
        total_row = header_row + len(data) + 1
        ws.cell(total_row, 7, "合计:")
        ws.cell(total_row, 7).font = Font(bold=True)
        ws.cell(total_row, 7).alignment = Alignment(horizontal='right', vertical='center')
        ws.cell(total_row, 8, total_amount)
        ws.cell(total_row, 8).font = Font(bold=True)
        ws.cell(total_row, 8).number_format = '#,##0.00'
        ws.cell(total_row, 8).border = border
        
        # 大写金额
        total_row += 1
        ws.cell(total_row, 7, "大写金额:")
        ws.cell(total_row, 7).font = Font(bold=True)
        ws.cell(total_row, 7).alignment = Alignment(horizontal='right', vertical='center')
        ws.cell(total_row, 8, self._number_to_chinese(total_amount))
        ws.cell(total_row, 8).font = Font(bold=True)
    
    def _number_to_chinese(self, number: float) -> str:
        """数字转中文大写"""
        try:
            import decimal
            decimal_number = decimal.Decimal(str(number))
            integer_part = int(decimal_number)
            decimal_part = decimal_number - integer_part
            
            # 中文数字映射
            chinese_nums = ['零', '壹', '贰', '叁', '肆', '伍', '陆', '柒', '捌', '玖']
            chinese_units = ['', '拾', '佰', '仟']
            chinese_big_units = ['', '万', '亿']
            
            def int_to_chinese(n):
                if n == 0:
                    return '零'
                result = ''
                unit_index = 0
                while n > 0:
                    digit = n % 10
                    if digit != 0:
                        result = chinese_nums[digit] + chinese_units[unit_index] + result
                    elif result and result[0] != '零':
                        result = '零' + result
                    n //= 10
                    unit_index += 1
                return result
            
            result = int_to_chinese(integer_part) + '元'
            
            if decimal_part > 0:
                decimal_str = str(decimal_part)[2:4]  # 取两位小数
                if len(decimal_str) >= 1:
                    result += chinese_nums[int(decimal_str[0])] + '角'
                if len(decimal_str) >= 2 and decimal_str[1] != '0':
                    result += chinese_nums[int(decimal_str[1])] + '分'
            
            return result
        except Exception as e:
            logger.warning(f"数字转中文失败: {e}")
            return f"人民币{number:.2f}元"
    
    def _adjust_column_width(self, ws):
        """调整列宽"""
        column_widths = {
            'A': 8,   # 序号
            'B': 15,  # 零件编号
            'C': 30,  # 名称
            'D': 12,  # 品牌
            'E': 10,  # 数量
            'F': 8,   # 单位
            'G': 12,  # 单价
            'H': 12,  # 金额
            'I': 20,  # 备注
        }
        
        for col_letter, width in column_widths.items():
            ws.column_dimensions[col_letter].width = width
