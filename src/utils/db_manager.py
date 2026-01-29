"""
数据库连接管理器
使用 SQLAlchemy 封装 PostgreSQL 连接池
"""
import json
import os
import sys
from pathlib import Path
from contextlib import contextmanager
from typing import Optional
from sqlalchemy import create_engine, Engine, text
from sqlalchemy.pool import QueuePool
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

from .logger import get_logger

logger = get_logger()


class DatabaseManager:
    """数据库管理器，负责连接池和会话管理"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.engine: Optional[Engine] = None
            self.SessionLocal: Optional[sessionmaker] = None
            self._initialized = True
    
    def load_config(self, config_path: str = None) -> dict:
        """
        从配置文件加载数据库配置
        
        Args:
            config_path: 配置文件路径，默认为 config/settings.json
            
        Returns:
            dict: 数据库配置字典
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
        
        config_path = Path(config_path)
        if not config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")
        
        try:
            with open(str(config_path), 'r', encoding='utf-8') as f:
                config = json.load(f)
                db_config = config.get('database', {})
                logger.info(f"成功加载数据库配置: {config_path}")
                return db_config
        except json.JSONDecodeError as e:
            logger.error(f"配置文件JSON格式错误: {e}")
            raise
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            raise
    
    def build_connection_string(self, config: dict) -> str:
        """
        构建数据库连接字符串
        
        Args:
            config: 数据库配置字典
            
        Returns:
            str: PostgreSQL 连接字符串
        """
        host = config.get('host', 'localhost')
        port = config.get('port', 5432)
        database = config.get('database', 'truck_parts_quotation')
        user = config.get('user', 'postgres')
        password = config.get('password', '')
        
        return f"postgresql://{user}:{password}@{host}:{port}/{database}"
    
    def initialize(self, config_path: str = None):
        """
        初始化数据库连接池
        
        Args:
            config_path: 配置文件路径
        """
        try:
            config = self.load_config(config_path)
            connection_string = self.build_connection_string(config)
            
            # 创建引擎，配置连接池
            self.engine = create_engine(
                connection_string,
                poolclass=QueuePool,
                pool_size=config.get('pool_size', 10),
                max_overflow=config.get('max_overflow', 20),
                pool_timeout=config.get('pool_timeout', 30),
                pool_recycle=config.get('pool_recycle', 3600),
                echo=False,  # 设置为True可查看SQL语句
                future=True
            )
            
            # 创建会话工厂
            self.SessionLocal = sessionmaker(
                bind=self.engine,
                autocommit=False,
                autoflush=False,
                expire_on_commit=False
            )
            
            logger.info("数据库连接池初始化成功")
            
        except Exception as e:
            logger.error(f"数据库连接池初始化失败: {e}")
            raise
    
    def get_session(self) -> Session:
        """
        获取数据库会话
        
        Returns:
            Session: SQLAlchemy 会话对象
            
        Raises:
            RuntimeError: 如果数据库未初始化
        """
        if self.SessionLocal is None or self.engine is None:
            raise RuntimeError("数据库未初始化，请先调用 initialize() 方法")
        
        return self.SessionLocal()
    
    @contextmanager
    def get_session_context(self):
        """
        获取数据库会话上下文管理器（推荐使用）
        
        Usage:
            with db_manager.get_session_context() as session:
                # 使用 session 进行数据库操作
                pass
        """
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"数据库操作失败，已回滚: {e}")
            raise
        finally:
            session.close()
    
    def test_connection(self) -> bool:
        """
        测试数据库连接
        
        Returns:
            bool: 连接是否成功
        """
        if self.engine is None:
            logger.error("数据库引擎未初始化")
            return False
        
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("数据库连接测试成功")
            return True
        except SQLAlchemyError as e:
            logger.error(f"数据库连接测试失败: {e}")
            return False
    
    def create_tables(self, models_module=None):
        """
        创建所有数据库表（使用 SQLAlchemy 模型）
        
        Args:
            models_module: 模型模块，如果为None则从 src.models 导入
        """
        if self.engine is None:
            raise RuntimeError("数据库未初始化，请先调用 initialize() 方法")
        
        try:
            if models_module is None:
                # 动态导入模型，避免循环导入
                import sys
                import os
                current_dir = os.path.dirname(os.path.abspath(__file__))
                project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
                if project_root not in sys.path:
                    sys.path.insert(0, project_root)
                
                from src.models import Base
            
            # 创建所有表
            Base.metadata.create_all(bind=self.engine)
            logger.info("数据库表创建成功")
            
        except Exception as e:
            logger.error(f"创建数据库表失败: {e}")
            raise
    
    def drop_tables(self, models_module=None):
        """
        删除所有数据库表（谨慎使用！）
        
        Args:
            models_module: 模型模块，如果为None则从 src.models 导入
        """
        if self.engine is None:
            raise RuntimeError("数据库未初始化，请先调用 initialize() 方法")
        
        try:
            if models_module is None:
                # 动态导入模型
                import sys
                import os
                current_dir = os.path.dirname(os.path.abspath(__file__))
                project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
                if project_root not in sys.path:
                    sys.path.insert(0, project_root)
                
                from src.models import Base
            
            # 删除所有表
            Base.metadata.drop_all(bind=self.engine)
            logger.warning("数据库表已删除")
            
        except Exception as e:
            logger.error(f"删除数据库表失败: {e}")
            raise
    
    def init_from_sql(self, sql_file_path: str = None):
        """
        从 SQL 文件初始化数据库（执行 SQL 脚本）
        
        Args:
            sql_file_path: SQL 文件路径，如果为None则使用默认路径
        """
        if self.engine is None:
            raise RuntimeError("数据库未初始化，请先调用 initialize() 方法")
        
        if sql_file_path is None:
            # 获取项目根目录
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
            sql_file_path = os.path.join(project_root, 'docs', 'init_database.sql')
        
        if not os.path.exists(sql_file_path):
            raise FileNotFoundError(f"SQL 文件不存在: {sql_file_path}")
        
        try:
            with open(sql_file_path, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            # 执行 SQL 脚本
            with self.engine.begin() as conn:
                # 分割 SQL 语句（以分号分隔）
                statements = [s.strip() for s in sql_content.split(';') if s.strip()]
                
                for statement in statements:
                    if statement:
                        try:
                            conn.execute(text(statement))
                        except Exception as e:
                            # 某些语句可能已经存在，记录警告但继续执行
                            logger.warning(f"执行 SQL 语句时出现警告: {e}")
                            logger.debug(f"SQL 语句: {statement[:100]}...")
            
            logger.info(f"成功执行 SQL 初始化脚本: {sql_file_path}")
            
        except Exception as e:
            logger.error(f"执行 SQL 初始化脚本失败: {e}")
            raise
    
    def close(self):
        """关闭数据库连接池"""
        if self.engine:
            self.engine.dispose()
            logger.info("数据库连接池已关闭")


# 全局数据库管理器实例
db_manager = DatabaseManager()


def get_db_manager() -> DatabaseManager:
    """获取数据库管理器的便捷函数"""
    return db_manager
