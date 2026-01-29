"""
本地数据库设置脚本
自动创建数据库并初始化表结构
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from src.utils.logger import logger_instance, get_logger

# 初始化日志
config_path = os.path.join(project_root, 'config', 'settings.json')
logger_instance.setup(config_path)
logger = get_logger()


def get_db_config():
    """从配置文件读取数据库配置"""
    import json
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
        return config.get('database', {})


def create_database():
    """创建数据库"""
    print("=" * 50)
    print("本地 PostgreSQL 数据库设置")
    print("=" * 50)
    
    try:
        db_config = get_db_config()
        host = db_config.get('host', 'localhost')
        port = db_config.get('port', 5432)
        user = db_config.get('user', 'postgres')
        password = db_config.get('password', '')
        database_name = db_config.get('database', 'truck_parts_quotation')
        
        print(f"\n1. 连接到 PostgreSQL 服务器...")
        print(f"   主机: {host}:{port}")
        print(f"   用户: {user}")
        
        # 连接到默认的 postgres 数据库
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database='postgres'  # 连接到默认数据库
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        print(f"   ✓ 连接成功")
        
        cursor = conn.cursor()
        
        # 检查数据库是否已存在
        print(f"\n2. 检查数据库 '{database_name}' 是否存在...")
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (database_name,)
        )
        exists = cursor.fetchone()
        
        if exists:
            print(f"   ⚠ 数据库 '{database_name}' 已存在")
            response = input(f"   是否删除并重新创建？(y/N): ").strip().lower()
            if response == 'y':
                # 断开其他连接
                cursor.execute(f"""
                    SELECT pg_terminate_backend(pid)
                    FROM pg_stat_activity
                    WHERE datname = '{database_name}' AND pid <> pg_backend_pid();
                """)
                cursor.execute(f"DROP DATABASE {database_name};")
                print(f"   ✓ 已删除旧数据库")
            else:
                print(f"   ✓ 使用现有数据库")
                cursor.close()
                conn.close()
                return True
        
        # 创建数据库
        if not exists or (exists and input(f"   是否删除并重新创建？(y/N): ").strip().lower() == 'y'):
            print(f"\n3. 创建数据库 '{database_name}'...")
            cursor.execute(f"CREATE DATABASE {database_name};")
            print(f"   ✓ 数据库创建成功")
        
        cursor.close()
        conn.close()
        
        print(f"\n" + "=" * 50)
        print(f"✓ 数据库设置完成！")
        print("=" * 50)
        print(f"\n下一步:")
        print(f"  运行: python init_db.py")
        print(f"  初始化数据库表结构")
        
        return True
        
    except psycopg2.OperationalError as e:
        print(f"\n✗ 连接失败: {e}")
        print(f"\n可能的原因:")
        print(f"  1. PostgreSQL 服务未运行")
        print(f"     - macOS (Homebrew): brew services start postgresql@版本号")
        print(f"  2. 用户名或密码错误")
        print(f"     检查 config/settings.json 中的配置")
        print(f"  3. 端口不正确（默认 5432）")
        return False
    except Exception as e:
        print(f"\n✗ 错误: {e}")
        return False


if __name__ == "__main__":
    success = create_database()
    sys.exit(0 if success else 1)
