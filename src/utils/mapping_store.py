"""
列名映射记忆系统
负责保存和加载用户手动选择的列名映射，实现智能记忆功能
"""
import json
import os
from typing import Dict, Optional
from pathlib import Path
from .logger import get_logger

logger = get_logger()


class MappingStore:
    """列名映射记忆存储"""
    
    def __init__(self, config_path: str = "config/column_mappings.json"):
        """
        初始化映射存储
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = Path(config_path)
        self.mappings: Dict[str, str] = {}
        self.load()
    
    def load(self) -> None:
        """从文件加载映射"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self.mappings = json.load(f)
                logger.info(f"已加载列映射配置: {len(self.mappings)} 条记录")
            else:
                # 如果文件不存在，创建目录并初始化空映射
                self.config_path.parent.mkdir(parents=True, exist_ok=True)
                self.mappings = {}
                self.save()
                logger.info("创建新的列映射配置文件")
        except Exception as e:
            logger.error(f"加载列映射配置失败: {e}")
            self.mappings = {}
    
    def save(self) -> None:
        """保存映射到文件"""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.mappings, f, ensure_ascii=False, indent=2)
            logger.info(f"已保存列映射配置: {len(self.mappings)} 条记录")
        except Exception as e:
            logger.error(f"保存列映射配置失败: {e}")
    
    def get_mapping(self, excel_column: str) -> Optional[str]:
        """
        获取 Excel 列名对应的标准列名
        
        Args:
            excel_column: Excel 中的列名
            
        Returns:
            标准列名，如果不存在则返回 None
        """
        return self.mappings.get(excel_column)
    
    def add_mapping(self, excel_column: str, standard_column: str) -> None:
        """
        添加新的映射关系
        
        Args:
            excel_column: Excel 中的列名
            standard_column: 标准列名
        """
        if excel_column and standard_column:
            self.mappings[excel_column] = standard_column
            self.save()
            logger.info(f"添加列映射: '{excel_column}' -> '{standard_column}'")
    
    def add_mappings(self, mappings: Dict[str, str]) -> None:
        """
        批量添加映射关系
        
        Args:
            mappings: 映射字典 {Excel列名: 标准列名}
        """
        for excel_col, std_col in mappings.items():
            if excel_col and std_col:
                self.mappings[excel_col] = std_col
        self.save()
        logger.info(f"批量添加列映射: {len(mappings)} 条记录")
    
    def get_all_mappings(self) -> Dict[str, str]:
        """获取所有映射"""
        return self.mappings.copy()
    
    def clear(self) -> None:
        """清空所有映射"""
        self.mappings = {}
        self.save()
        logger.info("已清空所有列映射")
