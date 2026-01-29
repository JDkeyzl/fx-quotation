"""
数据库连接检查脚本
用于测试本地 PostgreSQL 连接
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


def check_database():
    """检查数据库连接"""
    print("=" * 50)
    print("数据库连接检查")
    print("=" * 50)
    
    try:
        db_manager = get_db_manager()
        config_path = os.path.join(project_root, 'config', 'settings.json')
        
        print(f"\n1. 加载配置文件: {config_path}")
        config = db_manager.load_config(config_path)
        print(f"   ✓ 配置文件加载成功")
        print(f"   - 主机: {config.get('host')}")
        print(f"   - 端口: {config.get('port')}")
        print(f"   - 数据库: {config.get('database')}")
        print(f"   - 用户: {config.get('user')}")
        
        print(f"\n2. 初始化数据库连接...")
        db_manager.initialize(config_path)
        print(f"   ✓ 连接池初始化成功")
        
        print(f"\n3. 测试数据库连接...")
        if db_manager.test_connection():
            print(f"   ✓ 数据库连接成功！")
            
            # 检查数据库是否存在
            print(f"\n4. 检查数据库表...")
            with db_manager.get_session_context() as session:
                from sqlalchemy import inspect
                inspector = inspect(db_manager.engine)
                tables = inspector.get_table_names()
                
                if tables:
                    print(f"   ✓ 找到 {len(tables)} 个表:")
                    for table in tables:
                        print(f"     - {table}")
                else:
                    print(f"   ⚠ 数据库中没有表，需要初始化")
                    print(f"   运行: python init_db.py")
            
            print(f"\n" + "=" * 50)
            print("✓ 数据库连接正常，可以正常使用！")
            print("=" * 50)
            return True
        else:
            print(f"   ✗ 数据库连接失败")
            print(f"\n请检查:")
            print(f"  1. PostgreSQL 服务是否运行")
            print(f"  2. 数据库 '{config.get('database')}' 是否存在")
            print(f"  3. 用户名和密码是否正确")
            return False
            
    except FileNotFoundError as e:
        print(f"\n✗ 错误: {e}")
        print(f"\n请确保配置文件存在: {config_path}")
        return False
    except Exception as e:
        print(f"\n✗ 错误: {e}")
        print(f"\n可能的原因:")
        print(f"  1. PostgreSQL 服务未运行")
        print(f"  2. 数据库不存在（需要先创建）")
        print(f"  3. 用户名或密码错误")
        print(f"  4. 网络连接问题")
        return False
    finally:
        try:
            db_manager.close()
        except:
            pass


if __name__ == "__main__":
    success = check_database()
    sys.exit(0 if success else 1)
