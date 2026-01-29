"""
卡车零件报价管理系统
主入口文件
"""
import sys
import os
from pathlib import Path

# 判断是否打包（PyInstaller）
def get_base_path():
    """获取基础路径（支持打包后路径）"""
    if getattr(sys, 'frozen', False):
        # 打包后的路径：配置文件在可执行文件同目录
        return Path(sys.executable).parent
    else:
        # 开发环境路径：配置文件在项目根目录
        return Path(__file__).parent

# 获取项目根目录
project_root = get_base_path()
sys.path.insert(0, str(project_root))

from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel, QTabWidget, QStatusBar, QHBoxLayout, QDialog, QMessageBox, QMenuBar, QMenu, QPushButton
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QColor, QAction
import traceback

from src.utils.logger import get_logger, logger_instance
from src.utils.db_manager import get_db_manager
from src.utils.user_manager import get_user_manager
from src.views.parts_management import PartsManagementView
from src.views.quote_view import QuoteView
from src.views.login_dialog import LoginDialog

# 初始化日志
config_path = os.path.join(project_root, 'config', 'settings.json')
logger_instance.setup(config_path)
logger = get_logger()


class MainWindow(QMainWindow):
    """主窗口类"""
    
    def __init__(self):
        super().__init__()
        self.logger = logger
        self.user_manager = get_user_manager()
        self.db_status_timer = QTimer()
        self.db_status_timer.timeout.connect(self.check_db_status)
        self.init_ui()
        self.init_login()
        # 延迟初始化数据库，避免阻塞 UI
        self.init_database()
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("卡车零件报价管理系统")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建布局
        layout = QVBoxLayout()
        central_widget.setLayout(layout)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        
        # 基础库管理标签页
        self.parts_management_view = PartsManagementView()
        self.tab_widget.addTab(self.parts_management_view, "基础库管理")
        
        # 智能报价生成标签页
        self.quote_view = QuoteView()
        self.tab_widget.addTab(self.quote_view, "智能报价生成")
        
        # 设置报价视图的用户（如果已登录）
        if hasattr(self, 'user_manager'):
            current_user = self.user_manager.get_current_user()
            if current_user:
                self.quote_view.set_current_user(current_user)
        
        layout.addWidget(self.tab_widget)
        
        # 创建菜单栏（调试用）
        self.create_menu_bar()
        
        # 创建调试工具栏（更明显的入口）
        self.create_debug_toolbar(layout)
        
        # 创建状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # 数据库连接状态指示灯
        self.db_status_label = QLabel("数据库:")
        self.db_status_indicator = QLabel("●")
        self.db_status_indicator.setStyleSheet("color: gray; font-size: 16px;")
        self.db_status_text = QLabel("未连接")
        
        status_layout = QHBoxLayout()
        status_layout.addWidget(self.db_status_label)
        status_layout.addWidget(self.db_status_indicator)
        status_layout.addWidget(self.db_status_text)
        status_layout.addStretch()
        
        status_widget = QWidget()
        status_widget.setLayout(status_layout)
        self.status_bar.addPermanentWidget(status_widget)
        
        # 用户信息（默认显示 Ranka）
        self.user_label = QLabel("用户: Ranka")
        self.status_bar.addPermanentWidget(self.user_label)
        
        self.logger.info("主窗口初始化完成")
    
    def create_menu_bar(self):
        """创建菜单栏（调试用）"""
        try:
            menubar = self.menuBar()
            self.logger.info("菜单栏已创建")
            
            # 调试菜单
            debug_menu = menubar.addMenu("调试")
            self.logger.info("调试菜单已添加")
            
            # 清空数据库动作
            clear_db_action = QAction("清空数据库", self)
            clear_db_action.setShortcut("Ctrl+Shift+D")
            clear_db_action.triggered.connect(self.clear_database)
            debug_menu.addAction(clear_db_action)
            self.logger.info("清空数据库菜单项已添加")
            
            # macOS 特定：确保菜单栏可见
            if sys.platform == 'darwin':
                menubar.setNativeMenuBar(True)
                self.logger.info("macOS: 菜单栏设置为原生菜单栏")
        except Exception as e:
            self.logger.error(f"创建菜单栏失败: {e}")
            import traceback
            traceback.print_exc()
    
    def create_debug_toolbar(self, layout):
        """创建调试工具栏（更明显的入口）"""
        try:
            debug_layout = QHBoxLayout()
            debug_layout.addStretch()
            
            # 清空数据库按钮
            clear_db_btn = QPushButton("🗑️ 清空数据库（调试）")
            clear_db_btn.setStyleSheet("""
                QPushButton {
                    background-color: #ff6b6b;
                    color: white;
                    font-weight: bold;
                    padding: 8px 16px;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: #ff5252;
                }
                QPushButton:pressed {
                    background-color: #e53935;
                }
            """)
            clear_db_btn.clicked.connect(self.clear_database)
            debug_layout.addWidget(clear_db_btn)
            
            layout.addLayout(debug_layout)
            self.logger.info("调试工具栏已创建")
        except Exception as e:
            self.logger.error(f"创建调试工具栏失败: {e}")
    
    def clear_database(self):
        """清空数据库（调试用）"""
        reply = QMessageBox.question(
            self,
            "确认清空数据库",
            "⚠️ 警告：此操作将删除所有数据！\n\n"
            "包括：\n"
            "- 所有零件数据\n"
            "- 所有供应商价格\n"
            "- 所有零件关系\n\n"
            "此操作不可恢复！\n\n"
            "确定要继续吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                db_manager = get_db_manager()
                if not db_manager.engine:
                    QMessageBox.warning(self, "错误", "数据库未连接")
                    return
                
                # 确认对话框
                confirm_reply = QMessageBox.question(
                    self,
                    "最后确认",
                    "你真的要清空所有数据吗？\n\n"
                    "输入 'DELETE' 并点击确定才能继续。",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                
                if confirm_reply == QMessageBox.Yes:
                    with db_manager.get_session_context() as session:
                        from src.models import Part, SupplierPrice, PartRelation
                        from sqlalchemy import text
                        
                        # 删除所有数据
                        session.execute(text("DELETE FROM supplier_prices"))
                        session.execute(text("DELETE FROM part_relations"))
                        session.execute(text("DELETE FROM parts"))
                        session.commit()
                        
                        # 清除基础库管理视图中的异常数据
                        if hasattr(self, 'parts_management_view') and self.parts_management_view:
                            self.parts_management_view.clear_error_data()
                        
                        self.logger.warning("⚠️ 数据库已清空（调试操作）")
                        QMessageBox.information(
                            self,
                            "完成",
                            "数据库已清空！\n\n"
                            "所有数据已删除。"
                        )
                        
                        # 刷新基础库管理视图
                        if hasattr(self, 'parts_management_view') and self.parts_management_view:
                            self.parts_management_view.load_data()
            except Exception as e:
                self.logger.error(f"清空数据库失败: {e}")
                QMessageBox.critical(
                    self,
                    "错误",
                    f"清空数据库失败:\n{str(e)}"
                )
    
    def init_login(self):
        """初始化登录（已禁用，使用默认用户）"""
        # 直接使用默认用户名，不弹出登录对话框
        default_user = "Ranka"
        self.user_manager.login(default_user)
        self.update_user_display()
        self.logger.info(f"使用默认用户: {default_user}")
        
        # 设置报价视图的用户
        if hasattr(self, 'quote_view'):
            self.quote_view.set_current_user(default_user)
    
    def update_user_display(self):
        """更新用户显示"""
        user_id = self.user_manager.get_current_user() or "未登录"
        self.user_label.setText(f"用户: {user_id}")
    
    def init_database(self):
        """初始化数据库连接"""
        self.logger.info("开始初始化数据库连接...")
        
        try:
            db_manager = get_db_manager()
            config_path = os.path.join(project_root, 'config', 'settings.json')
            
            self.logger.info(f"加载数据库配置: {config_path}")
            db_manager.initialize(config_path)
            self.logger.info("数据库连接池初始化成功")
            
            # 测试连接
            self.logger.info("测试数据库连接...")
            if db_manager.test_connection():
                self.update_db_status(True, "已连接")
                self.logger.info("✓ 数据库连接成功！")
            else:
                self.update_db_status(False, "连接失败")
                self.logger.warning("✗ 数据库连接测试失败")
                self._show_db_error("数据库连接测试失败", "请检查数据库服务是否运行")
                
        except FileNotFoundError as e:
            error_msg = f"配置文件未找到: {str(e)}"
            self.logger.error(error_msg)
            self.logger.error("详细堆栈:", exc_info=True)
            self.update_db_status(False, "配置错误")
            self._show_db_error("配置文件错误", error_msg)
            
        except Exception as e:
            error_msg = f"数据库初始化失败: {str(e)}"
            self.logger.error("=" * 60)
            self.logger.error("数据库连接失败！")
            self.logger.error("=" * 60)
            self.logger.error(f"错误类型: {type(e).__name__}")
            self.logger.error(f"错误信息: {str(e)}")
            self.logger.error("详细堆栈:")
            self.logger.error("", exc_info=True)
            traceback.print_exc()  # 在终端打印详细堆栈
            
            self.update_db_status(False, f"错误: {str(e)[:20]}")
            self._show_db_error("数据库连接失败", error_msg)
        
        # 启动定时检查（每30秒检查一次）
        self.db_status_timer.start(30000)
        self.logger.info("数据库状态检查定时器已启动（每30秒检查一次）")
    
    def _show_db_error(self, title: str, message: str):
        """显示数据库错误对话框"""
        try:
            detailed_msg = f"{message}\n\n请检查：\n1. PostgreSQL 服务是否运行\n2. 数据库配置是否正确\n3. 网络连接是否正常"
            QMessageBox.critical(
                self,
                title,
                detailed_msg
            )
        except Exception as e:
            # 如果无法显示对话框（可能在初始化阶段），至少记录日志
            self.logger.error(f"无法显示错误对话框: {e}")
    
    def check_db_status(self):
        """检查数据库连接状态"""
        try:
            db_manager = get_db_manager()
            if db_manager.engine:
                if db_manager.test_connection():
                    self.update_db_status(True, "已连接")
                else:
                    self.update_db_status(False, "连接断开")
            else:
                self.update_db_status(False, "未初始化")
        except Exception as e:
            self.update_db_status(False, "检查失败")
            logger.warning(f"检查数据库状态失败: {e}")
    
    def update_db_status(self, connected: bool, message: str = ""):
        """
        更新数据库连接状态显示
        
        Args:
            connected: 是否已连接
            message: 状态消息
        """
        if connected:
            self.db_status_indicator.setStyleSheet("color: green; font-size: 16px;")
            self.db_status_text.setText(f"已连接 {message}")
        else:
            self.db_status_indicator.setStyleSheet("color: red; font-size: 16px;")
            self.db_status_text.setText(f"未连接 {message}")
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        try:
            db_manager = get_db_manager()
            db_manager.close()
            self.logger.info("应用程序关闭")
        except Exception as e:
            self.logger.error(f"关闭数据库连接时出错: {e}")
        event.accept()


def main():
    """主函数"""
    try:
        logger.info("=" * 60)
        logger.info("卡车零件报价管理系统 - 启动中...")
        logger.info("=" * 60)
        
        app = QApplication(sys.argv)
        
        # 设置应用程序信息
        app.setApplicationName("卡车零件报价管理系统")
        app.setOrganizationName("TruckPartsQuotation")
        
        # macOS 特定设置：确保窗口不会被隐藏
        if sys.platform == 'darwin':
            # 激活应用，确保窗口显示在前台
            app.setQuitOnLastWindowClosed(True)
            # 确保应用在 Dock 中可见
            try:
                from PySide6.QtGui import QIcon
                # 可以设置应用图标（如果有的话）
                pass
            except:
                pass
        
        logger.info("QApplication 创建成功")
        
        # 创建并显示主窗口
        logger.info("正在创建主窗口...")
        window = MainWindow()
        
        # macOS 特定：确保窗口显示
        window.show()
        window.raise_()  # 将窗口提升到最前面
        window.activateWindow()  # 激活窗口
        
        logger.info("主窗口已显示")
        logger.info("应用程序启动完成，进入事件循环")
        logger.info("-" * 60)
        
        # 运行应用程序
        sys.exit(app.exec())
        
    except Exception as e:
        logger.error("=" * 60)
        logger.error("应用程序启动失败！")
        logger.error("=" * 60)
        logger.error(f"错误类型: {type(e).__name__}")
        logger.error(f"错误信息: {str(e)}")
        logger.error("详细堆栈:", exc_info=True)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
