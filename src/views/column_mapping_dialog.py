"""
列映射对话框
用于让用户手动选择 Excel 列映射关系
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QMessageBox
)
from PySide6.QtCore import Qt
from typing import Dict, List, Optional
import pandas as pd
from src.utils.mapping_store import MappingStore


class ColumnMappingDialog(QDialog):
    """列映射对话框"""
    
    def __init__(self, df: pd.DataFrame, detected_mapping: Dict[str, Optional[int]], parent=None):
        """
        初始化列映射对话框
        
        Args:
            df: 数据框
            detected_mapping: 自动检测的列映射
            parent: 父窗口
        """
        super().__init__(parent)
        self.df = df
        self.detected_mapping = detected_mapping
        self.column_mapping = {}
        self.mapping_store = MappingStore()  # 列映射记忆系统
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("列映射设置")
        self.setModal(True)
        self.resize(400, 300)
        
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # 说明标签
        info_label = QLabel("请为以下列选择对应的 Excel 列：")
        layout.addWidget(info_label)
        
        # 列选择组合框
        self.combo_boxes = {}
        
        column_types = {
            'part_number': '零件编号（必需）',
            'quantity': '数量（可选）',
            'price': '单价（可选）'
        }
        
        for col_type, label in column_types.items():
            row_layout = QHBoxLayout()
            
            type_label = QLabel(label)
            type_label.setFixedWidth(120)
            row_layout.addWidget(type_label)
            
            combo = QComboBox()
            combo.addItem("-- 未选择 --", None)
            
            # 添加所有列
            for idx, col_name in enumerate(self.df.columns):
                combo.addItem(f"{col_name} (第{idx+1}列)", idx)
            
            # 如果自动检测到了，设置为默认值
            if col_type in self.detected_mapping and self.detected_mapping[col_type] is not None:
                detected_idx = self.detected_mapping[col_type]
                for i in range(combo.count()):
                    if combo.itemData(i) == detected_idx:
                        combo.setCurrentIndex(i)
                        break
            
            row_layout.addWidget(combo)
            row_layout.addStretch()
            
            layout.addLayout(row_layout)
            self.combo_boxes[col_type] = combo
        
        layout.addStretch()
        
        # 按钮
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
    
    def get_column_mapping(self) -> Dict[str, Optional[int]]:
        """
        获取列映射结果
        
        Returns:
            Dict[str, Optional[int]]: 列映射字典
        """
        mapping = {}
        for col_type, combo in self.combo_boxes.items():
            current_data = combo.currentData()
            mapping[col_type] = current_data
        
        return mapping
    
    def accept(self):
        """确认按钮点击"""
        mapping = self.get_column_mapping()
        
        # 验证必需列
        if mapping.get('part_number') is None:
            QMessageBox.warning(self, "警告", "必须选择零件编号列！")
            return
        
        # 保存映射到记忆系统
        column_names = [str(col) for col in self.df.columns]
        for col_type, col_idx in mapping.items():
            if col_idx is not None and col_idx < len(column_names):
                excel_col_name = column_names[col_idx]
                self.mapping_store.add_mapping(excel_col_name, col_type)
        
        self.column_mapping = mapping
        super().accept()
