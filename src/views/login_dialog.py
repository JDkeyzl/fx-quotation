"""
登录对话框
简单的用户登录界面
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox
)
from PySide6.QtCore import Qt
from typing import Optional


class LoginDialog(QDialog):
    """登录对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.user_id = None
        self.init_ui()
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("用户登录")
        self.setModal(True)
        self.resize(300, 150)
        
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # 用户ID输入
        user_layout = QHBoxLayout()
        user_label = QLabel("用户ID:")
        user_label.setFixedWidth(80)
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("请输入用户ID")
        self.user_input.returnPressed.connect(self.accept)
        
        user_layout.addWidget(user_label)
        user_layout.addWidget(self.user_input)
        layout.addLayout(user_layout)
        
        # 提示信息
        info_label = QLabel("提示: 用户ID将用于记录报价单生成人")
        info_label.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(info_label)
        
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
    
    def accept(self):
        """确认登录"""
        user_id = self.user_input.text().strip()
        if not user_id:
            QMessageBox.warning(self, "提示", "请输入用户ID")
            return
        
        self.user_id = user_id
        super().accept()
    
    def get_user_id(self) -> Optional[str]:
        """获取用户ID"""
        return self.user_id
