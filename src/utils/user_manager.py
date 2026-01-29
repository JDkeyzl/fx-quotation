"""
用户管理器
处理用户登录和用户信息
"""
import json
import os
from typing import Optional
from .logger import get_logger

logger = get_logger()


class UserManager:
    """用户管理器"""
    
    def __init__(self, config_path: str = None):
        """
        初始化用户管理器
        
        Args:
            config_path: 配置文件路径
        """
        if config_path is None:
            # 判断是否打包
            if getattr(sys, 'frozen', False):
                # 打包后：配置文件在可执行文件同目录
                config_path = Path(sys.executable).parent / 'config' / 'settings.json'
            else:
                # 开发环境：配置文件在项目根目录
                current_dir = Path(__file__).parent
                project_root = current_dir.parent.parent
                config_path = project_root / 'config' / 'settings.json'
        
        self.config_path = Path(config_path)
        self.current_user = None
        self.load_config()
    
    def load_config(self):
        """加载配置文件"""
        try:
            if self.config_path.exists():
                with open(str(self.config_path), 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # 从配置中读取用户ID（如果存在）
                    self.current_user = config.get('user', {}).get('user_id') or config.get('user_id')
                    logger.info(f"加载用户配置: {self.current_user}")
        except Exception as e:
            logger.warning(f"加载用户配置失败: {e}")
    
    def login(self, user_id: str) -> bool:
        """
        用户登录
        
        Args:
            user_id: 用户ID
            
        Returns:
            bool: 是否成功
        """
        try:
            self.current_user = user_id
            
            # 保存到配置文件
            if self.config_path.exists():
                with open(str(self.config_path), 'r', encoding='utf-8') as f:
                    config = json.load(f)
            else:
                config = {}
            
            if 'user' not in config:
                config['user'] = {}
            config['user']['user_id'] = user_id
            
            # 确保目录存在
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(str(self.config_path), 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            logger.info(f"用户登录成功: {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"用户登录失败: {e}")
            return False
    
    def get_current_user(self) -> Optional[str]:
        """获取当前用户"""
        return self.current_user
    
    def logout(self):
        """用户登出"""
        self.current_user = None
        logger.info("用户已登出")


# 全局用户管理器实例
_user_manager = None


def get_user_manager(config_path: str = None) -> UserManager:
    """获取用户管理器的便捷函数"""
    global _user_manager
    if _user_manager is None:
        _user_manager = UserManager(config_path)
    return _user_manager
