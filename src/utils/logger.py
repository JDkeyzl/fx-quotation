"""
日志记录工具模块
提供统一的日志记录功能
"""
import logging
import logging.handlers
import json
import os
import sys
from pathlib import Path


class Logger:
    """日志管理器"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Logger, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.logger = None
            self._initialized = True
    
    def setup(self, config_path: str = None):
        """
        初始化日志配置
        
        Args:
            config_path: 配置文件路径，如果为None则使用默认配置
        """
        if config_path and os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                log_config = config.get('logging', {})
        else:
            # 默认配置
            log_config = {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "file": "logs/app.log",
                "max_bytes": 10485760,
                "backup_count": 5
            }
        
        # 获取日志文件路径（支持打包后路径）
        log_file_name = log_config.get('file', 'logs/app.log')
        
        # 判断是否打包
        if getattr(sys, 'frozen', False):
            # 打包后：日志文件在可执行文件同目录
            log_dir = Path(sys.executable).parent / 'logs'
            log_file_path = log_dir / 'app.log'
        else:
            # 开发环境：日志文件在项目根目录
            log_dir = Path(__file__).parent.parent.parent / 'logs'
            log_file_path = log_dir / 'app.log'
        
        # 创建日志目录
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # 配置日志
        self.logger = logging.getLogger('TruckPartsQuotation')
        self.logger.setLevel(getattr(logging, log_config.get('level', 'INFO')))
        
        # 避免重复添加handler
        if self.logger.handlers:
            return
        
        # 格式化器
        formatter = logging.Formatter(log_config.get('format'))
        
        # 控制台处理器（输出到终端）
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)  # 控制台显示更详细的信息
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # 文件处理器（带轮转）
        file_handler = logging.handlers.RotatingFileHandler(
            str(log_file_path),  # 使用完整路径
            maxBytes=log_config.get('max_bytes', 10485760),
            backupCount=log_config.get('backup_count', 5),
            encoding='utf-8'
        )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
    
    def get_logger(self):
        """获取日志记录器"""
        if self.logger is None:
            self.setup()
        return self.logger


# 全局日志实例
logger_instance = Logger()


def get_logger():
    """获取日志记录器的便捷函数"""
    return logger_instance.get_logger()
