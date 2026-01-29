"""
数据库初始化脚本
用于创建数据库表结构
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.utils.db_manager import get_db_manager
from src.utils.logger import logger_instance, get_logger

# 初始化日志
config_path = os.path.join(project_root, 'config', 'settings.json')
logger_instance.setup(config_path)
logger = get_logger()


def init_database(use_sql=False):
    """
    初始化数据库
    
    Args:
        use_sql: 如果为True，使用SQL脚本初始化；否则使用SQLAlchemy模型
    """
    db_manager = get_db_manager()
    
    try:
        # 初始化数据库连接
        config_path = os.path.join(project_root, 'config', 'settings.json')
        db_manager.initialize(config_path)
        
        # 测试连接
        if not db_manager.test_connection():
            logger.error("数据库连接失败，请检查配置")
            return False
        
        # 创建表
        if use_sql:
            logger.info("使用 SQL 脚本初始化数据库...")
            db_manager.init_from_sql()
        else:
            logger.info("使用 SQLAlchemy 模型创建数据库表...")
            db_manager.create_tables()
        
        logger.info("数据库初始化完成！")
        return True
        
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db_manager.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='初始化数据库')
    parser.add_argument(
        '--sql',
        action='store_true',
        help='使用 SQL 脚本初始化（默认使用 SQLAlchemy 模型）'
    )
    
    args = parser.parse_args()
    
    print("=" * 50)
    print("卡车零件报价管理系统 - 数据库初始化")
    print("=" * 50)
    
    success = init_database(use_sql=args.sql)
    
    if success:
        print("\n✓ 数据库初始化成功！")
        sys.exit(0)
    else:
        print("\n✗ 数据库初始化失败！")
        sys.exit(1)
