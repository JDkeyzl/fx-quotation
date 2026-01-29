"""
Excel 文件处理工具
支持读取和写入 Excel 文件
"""
import pandas as pd
from typing import List, Dict, Optional
from pathlib import Path
from .logger import get_logger

logger = get_logger()


class ExcelHandler:
    """Excel 文件处理器"""
    
    @staticmethod
    def read_excel(file_path: str, sheet_name: Optional[str] = None, header_row: Optional[int] = None) -> pd.DataFrame:
        """
        读取 Excel 文件
        
        Args:
            file_path: Excel 文件路径
            sheet_name: 工作表名称，如果为None则读取第一个工作表
            header_row: 表头行号（0-based），如果为None则自动检测
            
        Returns:
            pd.DataFrame: 读取的数据
        """
        try:
            # 先读取前几行用于检测表头
            if header_row is None:
                # 读取前10行用于检测
                df_sample = pd.read_excel(file_path, sheet_name=sheet_name if sheet_name else 0, header=None, nrows=10)
                header_row = ExcelHandler._detect_header_row(df_sample)
                logger.info(f"自动检测到表头行: 第 {header_row + 1} 行")
            
            # 使用检测到的表头行读取完整数据
            if sheet_name:
                df = pd.read_excel(file_path, sheet_name=sheet_name, header=header_row)
            else:
                df = pd.read_excel(file_path, sheet_name=0, header=header_row)
            
            logger.info(f"成功读取 Excel 文件: {file_path}, 共 {len(df)} 行")
            return df
            
        except Exception as e:
            logger.error(f"读取 Excel 文件失败: {e}")
            raise
    
    @staticmethod
    def _detect_header_row(df_sample: pd.DataFrame, max_rows: int = 10) -> int:
        """
        自动检测表头行
        
        检测逻辑：
        1. 查找包含"编号"、"名称"、"数量"等关键词的行
        2. 查找包含多个中文列名的行（通常是表头）
        
        Args:
            df_sample: 样本数据框（前几行）
            max_rows: 最多检测的行数
            
        Returns:
            int: 表头行号（0-based）
        """
        # 关键词列表（表头通常包含这些词）
        header_keywords = ['编号', '名称', '数量', '单价', '金额', '品牌', '分类', '单位', 
                          '商品编号', '商品名称', '序号', 'part', 'number', 'name', 'qty', 'price']
        
        best_row = 0
        best_score = 0
        
        for row_idx in range(min(max_rows, len(df_sample))):
            row_values = df_sample.iloc[row_idx].astype(str).tolist()
            row_text = ' '.join([str(v) for v in row_values if pd.notna(v)])
            
            # 计算匹配分数
            score = 0
            keyword_count = 0
            
            for keyword in header_keywords:
                if keyword in row_text:
                    score += 1
                    keyword_count += 1
            
            # 如果包含多个关键词，很可能是表头
            if keyword_count >= 2:
                score += keyword_count * 0.5
            
            # 如果这一行包含很多非空值，也可能是表头
            non_null_count = sum(1 for v in row_values if pd.notna(v) and str(v).strip() != '' and str(v) != 'nan')
            if non_null_count >= 5:  # 至少5个非空列
                score += 0.3
            
            if score > best_score:
                best_score = score
                best_row = row_idx
        
        logger.debug(f"表头检测: 第 {best_row + 1} 行得分最高 ({best_score:.2f})")
        return best_row
    
    @staticmethod
    def write_excel(data: List[Dict], file_path: str, sheet_name: str = "Sheet1"):
        """
        写入 Excel 文件
        
        Args:
            data: 要写入的数据列表（字典列表）
            file_path: 输出文件路径
            sheet_name: 工作表名称
        """
        try:
            df = pd.DataFrame(data)
            df.to_excel(file_path, sheet_name=sheet_name, index=False)
            logger.info(f"成功写入 Excel 文件: {file_path}, 共 {len(data)} 行")
            
        except Exception as e:
            logger.error(f"写入 Excel 文件失败: {e}")
            raise
    
    @staticmethod
    def validate_excel_columns(df: pd.DataFrame, required_columns: List[str]) -> bool:
        """
        验证 Excel 列是否存在
        
        Args:
            df: 数据框
            required_columns: 必需的列名列表
            
        Returns:
            bool: 是否通过验证
        """
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            logger.warning(f"Excel 文件缺少必需的列: {missing_columns}")
            return False
        return True
    
    @staticmethod
    def normalize_column_names(df: pd.DataFrame, column_mapping: Dict[str, str]) -> pd.DataFrame:
        """
        标准化列名（将中文列名映射到标准列名）
        
        Args:
            df: 数据框
            column_mapping: 列名映射字典 {中文列名: 标准列名}
            
        Returns:
            pd.DataFrame: 标准化后的数据框
        """
        df = df.copy()
        for chinese_name, standard_name in column_mapping.items():
            if chinese_name in df.columns:
                df.rename(columns={chinese_name: standard_name}, inplace=True)
        
        return df
