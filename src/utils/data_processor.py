"""
数据处理器
负责 Excel 数据导入、清洗和智能列识别
"""
import pandas as pd
import re
from typing import Dict, List, Optional, Tuple
from .logger import get_logger
from .excel_handler import ExcelHandler
from .mapping_store import MappingStore

logger = get_logger()


class DataProcessor:
    """数据处理器"""
    
    # 列识别关键词映射
    COLUMN_KEYWORDS = {
        'part_number': ['编号', '零件号', '零件编号', '商品编号', 'part', 'number', 'pn', 'sku', 'partno', 'part_no', '商品编号'],
        'name': ['名称', '零件名称', '商品名称', 'name', 'product_name', 'part_name', '商品名称'],
        'quantity': ['数量', 'qty', 'quantity', 'qty.', '件数', '个数', '数量'],
        'price': ['单价', '价格', 'price', 'unit', 'price', '金额', '单价（元）', '配套单价', '副厂单价'],
        'original_price': ['配套单价', '配套价', '原厂价', 'original_price', '配套单价(元)', '配套单价（元）'],
        'aftermarket_price': ['副厂单价', '副厂价', 'aftermarket_price', '副厂单价(元)', '副厂单价（元）'],
        'brand': ['品牌', '商品品牌', 'brand', 'part_brand', '商品品牌'],
        'category': ['分类', '商品分类', 'category', 'part_category', '商品分类'],
        'unit': ['单位', 'unit', '计量单位', '单位']
    }
    
    def __init__(self):
        self.excel_handler = ExcelHandler()
        self.mapping_store = MappingStore()  # 列映射记忆系统
    
    def clean_part_number(self, part_number: str) -> str:
        """
        清洗零件编号
        去除空格、横杠、斜杠等特殊字符，并转为大写
        如果编号过长（超过100字符），会截断并记录警告
        
        Args:
            part_number: 原始零件编号
            
        Returns:
            str: 清洗后的零件编号（最多100字符）
        """
        if not part_number or pd.isna(part_number):
            return ""
        
        # 转为字符串并去除首尾空格
        cleaned = str(part_number).strip()
        
        # 去除特殊字符：空格、横杠、斜杠、下划线等
        cleaned = re.sub(r'[\s\-/\\_]+', '', cleaned)
        
        # 转为大写
        cleaned = cleaned.upper()
        
        # 检查长度限制（数据库字段限制为100字符）
        MAX_LENGTH = 100
        if len(cleaned) > MAX_LENGTH:
            original_length = len(cleaned)
            cleaned = cleaned[:MAX_LENGTH]
            logger.warning(f"零件编号过长（{original_length}字符），已截断为{MAX_LENGTH}字符: {cleaned[:50]}...")
        
        return cleaned
    
    def validate_row_data(self, row_data: Dict) -> Tuple[bool, str]:
        """
        验证行数据是否异常
        
        Args:
            row_data: 行数据字典
            
        Returns:
            Tuple[bool, str]: (是否异常, 异常原因)
            如果数据正常，返回 (False, "")
            如果数据异常，返回 (True, "异常原因")
        """
        # 检查零件编号
        part_number = str(row_data.get('part_number', '')).strip()
        
        # 1. 编号为空
        if not part_number or part_number == '':
            return True, "零件编号为空"
        
        # 2. 编号过长（清洗前检查原始长度）
        original_number = str(row_data.get('part_number', '')).strip()
        # 去除特殊字符后检查长度
        cleaned = re.sub(r'[\s\-/\\_]+', '', original_number)
        if len(cleaned) > 100:
            return True, f"零件编号过长（{len(cleaned)}字符，超过100字符限制）"
        
        # 3. 编号包含特殊字符（可能的数据格式问题）
        # 这个在清洗时会处理，但可以标记为警告
        
        # 数据正常
        return False, ""
    
    def detect_columns(self, df: pd.DataFrame, sample_rows: int = 5) -> Dict[str, Optional[int]]:
        """
        智能识别列
        首先从映射记忆系统中查找，然后扫描前几行数据，利用关键词自动识别列
        
        Args:
            df: 数据框
            sample_rows: 扫描的行数
            
        Returns:
            Dict[str, Optional[int]]: 列名到列索引的映射
        """
        column_mapping = {
            'part_number': None,
            'name': None,
            'quantity': None,
            'price': None,
            'original_price': None,
            'aftermarket_price': None,
            'brand': None,
            'category': None,
            'unit': None
        }
        
        # 获取列名（保留原始大小写，用于精确匹配）
        column_names = [str(col) for col in df.columns]
        column_names_lower = [col.lower() for col in column_names]
        
        # 首先从映射记忆系统中查找已保存的映射
        saved_mappings = self.mapping_store.get_all_mappings()
        for excel_col, std_col in saved_mappings.items():
            if excel_col in column_names:
                col_idx = column_names.index(excel_col)
                if std_col in column_mapping:
                    column_mapping[std_col] = col_idx
                    logger.info(f"从记忆系统加载映射: '{excel_col}' -> {std_col} (列{col_idx+1})")
        
        # 识别每个列
        for col_type, keywords in self.COLUMN_KEYWORDS.items():
            best_match = None
            best_score = 0
            
            for idx, (col_name, col_name_lower) in enumerate(zip(column_names, column_names_lower)):
                # 先尝试精确匹配（中文列名，完全匹配）
                if col_name in keywords:
                    best_match = idx
                    best_score = 1.0
                    logger.debug(f"精确匹配: {col_name} -> {col_type}")
                    break
                
                # 然后尝试包含匹配（中文列名可能包含关键词）
                for keyword in keywords:
                    if keyword in col_name:
                        best_match = idx
                        best_score = 0.9  # 包含匹配给高分
                        logger.debug(f"包含匹配: {col_name} (包含 '{keyword}') -> {col_type}")
                        break
                    elif col_name in keyword:
                        best_match = idx
                        best_score = 0.8
                        logger.debug(f"反向包含匹配: {col_name} (在 '{keyword}' 中) -> {col_type}")
                        break
                
                if best_score >= 0.8:
                    break
                
                # 最后尝试模糊匹配（英文或部分匹配）
                score = self._calculate_match_score(col_name_lower, [k.lower() for k in keywords])
                if score > best_score:
                    best_score = score
                    best_match = idx
            
            # 如果匹配分数足够高，则使用该列
            if best_score >= 0.3:  # 降低阈值以提高识别率
                column_mapping[col_type] = best_match
        
        logger.info(f"列识别结果: {column_mapping}")
        # 打印识别的列名
        for col_type, col_idx in column_mapping.items():
            if col_idx is not None:
                logger.info(f"  {col_type} -> 列{col_idx+1}: {column_names[col_idx]}")
        
        return column_mapping
    
    def _calculate_match_score(self, column_name: str, keywords: List[str]) -> float:
        """
        计算列名与关键词的匹配分数
        
        Args:
            column_name: 列名
            keywords: 关键词列表
            
        Returns:
            float: 匹配分数 (0-1)
        """
        column_lower = column_name.lower()
        max_score = 0.0
        
        for keyword in keywords:
            keyword_lower = keyword.lower()
            
            # 完全匹配
            if column_lower == keyword_lower:
                return 1.0
            
            # 包含匹配（中文列名通常包含关键词）
            if keyword_lower in column_lower:
                # 如果关键词完全包含在列名中，给高分
                score = min(1.0, len(keyword_lower) / max(len(column_lower), 1))
                max_score = max(max_score, score)
            elif column_lower in keyword_lower:
                # 如果列名包含在关键词中，也给高分
                score = min(1.0, len(column_lower) / max(len(keyword_lower), 1))
                max_score = max(max_score, score)
        
        return max_score
    
    def process_excel(self, file_path: str, column_mapping: Optional[Dict[str, int]] = None) -> pd.DataFrame:
        """
        处理 Excel 文件
        
        Args:
            file_path: Excel 文件路径
            column_mapping: 手动指定的列映射 {列类型: 列索引}
            
        Returns:
            pd.DataFrame: 处理后的数据框
        """
        try:
            # 读取 Excel
            df = self.excel_handler.read_excel(file_path)
            
            if df.empty:
                raise ValueError("Excel 文件为空")
            
            # 如果没有提供列映射，则自动识别
            if column_mapping is None:
                column_mapping = self.detect_columns(df)
            
            # 验证必需的列（只有编号是必需的）
            is_valid, missing = self.validate_column_mapping(column_mapping)
            if not is_valid:
                missing_cols_str = ', '.join(missing)
                raise ValueError(
                    f"Excel 文件缺少必需的列: {missing_cols_str}。\n\n"
                    f"请确保 Excel 包含以下列：\n"
                    f"- 商品编号（对应 part_number）\n\n"
                    f"当前 Excel 列名: {list(df.columns)}"
                )
            
            # 在重命名之前，先保存原始列的值（防止重命名后找不到）
            original_columns = df.columns.tolist()  # 保存原始列名
            saved_values = {}  # 保存原始列的值
            
            # 保存关键列的值（在重命名之前）
            for orig_col in original_columns:
                orig_col_str = str(orig_col)
                if '商品名称' in orig_col_str:
                    saved_values['name'] = df[orig_col].copy()
                    logger.info(f"保存商品名称列: {orig_col}")
                elif '商品品牌' in orig_col_str:
                    saved_values['brand'] = df[orig_col].copy()
                    logger.info(f"保存商品品牌列: {orig_col}")
                elif '商品分类' in orig_col_str:
                    saved_values['category'] = df[orig_col].copy()
                    logger.info(f"保存商品分类列: {orig_col}")
                elif '配套单价' in orig_col_str or '配套单价(元)' in orig_col_str:
                    saved_values['original_price'] = df[orig_col].copy()
                    logger.info(f"保存配套单价列: {orig_col}")
                elif '副厂单价' in orig_col_str or '副厂单价(元)' in orig_col_str:
                    saved_values['aftermarket_price'] = df[orig_col].copy()
                    logger.info(f"保存副厂单价列: {orig_col}")
            
            # 重命名列
            rename_dict = {}
            for col_type, col_idx in column_mapping.items():
                if col_idx is not None and col_idx < len(df.columns):
                    original_col_name = df.columns[col_idx]
                    rename_dict[original_col_name] = col_type
            
            if rename_dict:
                df = df.rename(columns=rename_dict)
                logger.info(f"列重命名完成: {rename_dict}")
            
            # 使用保存的值填充列（确保值正确）
            if 'name' in saved_values:
                df['name'] = saved_values['name']
                logger.info("使用保存的商品名称值")
            elif 'name' not in df.columns:
                df['name'] = ''
            
            if 'brand' in saved_values:
                df['brand'] = saved_values['brand']
                logger.info("使用保存的商品品牌值")
            elif 'brand' not in df.columns:
                df['brand'] = ''
            
            if 'category' in saved_values:
                df['category'] = saved_values['category']
                logger.info("使用保存的商品分类值")
            elif 'category' not in df.columns:
                df['category'] = ''
            
            # 处理单位列：如果没有单位列，设置默认值"默认"
            if 'unit' in df.columns:
                # 如果单位列存在，但值为空，也填充默认值
                df['unit'] = df['unit'].fillna('默认')
                df['unit'] = df['unit'].apply(lambda x: '默认' if pd.isna(x) or str(x).strip() == '' else str(x).strip())
                logger.info("使用Excel中的单位列")
            else:
                df['unit'] = '默认'
                logger.info("未找到单位列，设置默认值: '默认'")
            
            # 清洗零件编号
            if 'part_number' in df.columns:
                df['part_number'] = df['part_number'].apply(self.clean_part_number)
            
            # 确保数量列为数值类型
            if 'quantity' in df.columns:
                df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce').fillna(0)
            else:
                df['quantity'] = 0
            
            # 处理价格列（保留两列：配套单价和副厂单价）
            # 优先使用保存的值，如果没有则使用重命名后的列
            if 'original_price' in saved_values:
                df['original_price'] = pd.to_numeric(saved_values['original_price'], errors='coerce').fillna(0)
                logger.info("使用保存的配套单价值")
            elif 'original_price' in df.columns:
                df['original_price'] = pd.to_numeric(df['original_price'], errors='coerce').fillna(0)
                logger.info("使用重命名后的配套单价列")
            else:
                df['original_price'] = 0
                logger.warning("未找到配套单价列，设为0")
            
            if 'aftermarket_price' in saved_values:
                df['aftermarket_price'] = pd.to_numeric(saved_values['aftermarket_price'], errors='coerce').fillna(0)
                logger.info("使用保存的副厂单价值")
            elif 'aftermarket_price' in df.columns:
                df['aftermarket_price'] = pd.to_numeric(df['aftermarket_price'], errors='coerce').fillna(0)
                logger.info("使用重命名后的副厂单价列")
            else:
                df['aftermarket_price'] = 0
                logger.warning("未找到副厂单价列，设为0")
            
            # 默认使用配套单价作为价格（用于计算总价）
            if 'original_price' in df.columns and df['original_price'].sum() > 0:
                df['price'] = df['original_price']
            elif 'aftermarket_price' in df.columns and df['aftermarket_price'].sum() > 0:
                df['price'] = df['aftermarket_price']
            else:
                df['price'] = 0
            
            # 计算总价（使用默认价格）
            df['total'] = df['quantity'] * df['price']
            
            # 确保所有必需的列都存在（值已经在上面处理了）
            if 'name' not in df.columns:
                df['name'] = ''
            if 'brand' not in df.columns:
                df['brand'] = ''
            if 'category' not in df.columns:
                df['category'] = ''
            if 'original_price' not in df.columns:
                df['original_price'] = 0
            if 'aftermarket_price' not in df.columns:
                df['aftermarket_price'] = 0
            
            # 添加状态列
            df['status'] = 'pending'  # pending, matched, not_found, manual
            df['match_type'] = ''  # exact, replacement, manual
            df['matched_part_id'] = None
            df['supplier_name'] = ''
            
            logger.info(f"处理完成，共 {len(df)} 行数据")
            return df
            
        except Exception as e:
            logger.error(f"处理 Excel 文件失败: {e}")
            raise
    
    def validate_column_mapping(self, column_mapping: Dict[str, Optional[int]]) -> Tuple[bool, List[str]]:
        """
        验证列映射是否完整
        
        Args:
            column_mapping: 列映射字典
            
        Returns:
            Tuple[bool, List[str]]: (是否有效, 缺失的列列表)
        """
        # 只有编号和价格是必需的，名称和其他都是可选的
        required_columns = ['part_number']  # 只有编号是必需的
        missing = []
        
        for col in required_columns:
            if col not in column_mapping or column_mapping[col] is None:
                missing.append(col)
        
        return len(missing) == 0, missing
