"""
打包脚本
使用 PyInstaller 打包应用程序
支持 Windows 和 macOS
"""
import os
import sys
import subprocess
import platform
from pathlib import Path


def get_pyinstaller_command():
    """获取 PyInstaller 命令"""
    # 检查是否安装了 PyInstaller
    try:
        import PyInstaller
        print(f"PyInstaller 版本: {PyInstaller.__version__}")
    except ImportError:
        print("错误: 未安装 PyInstaller")
        print("请运行: pip install pyinstaller")
        sys.exit(1)
    
    return "pyinstaller"


def build_windows():
    """Windows 平台打包"""
    print("=" * 50)
    print("Windows 平台打包")
    print("=" * 50)
    
    # 检查必要文件
    if not os.path.exists("config/settings.json"):
        print("警告: config/settings.json 不存在，打包后需要手动配置")
    
    cmd = [
        get_pyinstaller_command(),
        "--name=卡车零件报价管理系统",
        "--onefile",
        "--windowed",  # 不显示控制台窗口
        "--icon=NONE",  # 如果有图标文件，可以指定路径
        "--add-data=config;config",  # 包含配置文件（Windows 使用分号）
        "--add-data=resources;resources",  # 包含资源文件
        "--add-data=docs;docs",  # 包含文档（数据库初始化脚本）
        "--hidden-import=PySide6",
        "--hidden-import=sqlalchemy",
        "--hidden-import=psycopg2",
        "--hidden-import=pandas",
        "--hidden-import=openpyxl",
        "--hidden-import=psycopg2_binary",  # PostgreSQL 驱动
        "--hidden-import=sqlalchemy.dialects.postgresql",
        "--collect-all=PySide6",
        "--collect-all=sqlalchemy",
        "--clean",  # 清理临时文件
        "main.py"
    ]
    
    print(f"执行命令: {' '.join(cmd)}")
    try:
        subprocess.run(cmd, check=True)
        print("\n✓ 打包完成！")
        print("可执行文件位置: dist/卡车零件报价管理系统.exe")
        print("\n提示:")
        print("1. 将 dist/卡车零件报价管理系统.exe 复制到部署目录")
        print("2. 将 config/ 目录复制到部署目录（用户可修改配置）")
        print("3. 将 docs/ 目录复制到部署目录（包含数据库初始化脚本）")
        print("4. 将 setup_database.bat 复制到部署目录")
    except subprocess.CalledProcessError as e:
        print(f"\n✗ 打包失败: {e}")
        sys.exit(1)


def build_macos():
    """macOS 平台打包"""
    print("=" * 50)
    print("macOS 平台打包")
    print("=" * 50)
    
    # 检查必要文件
    if not os.path.exists("config/settings.json"):
        print("警告: config/settings.json 不存在，打包后需要手动配置")
    
    cmd = [
        get_pyinstaller_command(),
        "--name=卡车零件报价管理系统",
        "--onefile",
        "--windowed",  # 不显示控制台窗口
        "--icon=NONE",  # 如果有图标文件，可以指定路径
        "--add-data=config:config",  # 包含配置文件（macOS 使用冒号）
        "--add-data=resources:resources",  # 包含资源文件
        "--add-data=docs:docs",  # 包含文档（数据库初始化脚本）
        "--hidden-import=PySide6",
        "--hidden-import=sqlalchemy",
        "--hidden-import=psycopg2",
        "--hidden-import=pandas",
        "--hidden-import=openpyxl",
        "--hidden-import=psycopg2_binary",  # PostgreSQL 驱动
        "--hidden-import=sqlalchemy.dialects.postgresql",
        "--collect-all=PySide6",
        "--collect-all=sqlalchemy",
        "--clean",  # 清理临时文件
        "main.py"
    ]
    
    print(f"执行命令: {' '.join(cmd)}")
    try:
        subprocess.run(cmd, check=True)
        print("\n✓ 打包完成！")
        print("可执行文件位置: dist/卡车零件报价管理系统")
        print("\n提示:")
        print("1. 将 dist/卡车零件报价管理系统 复制到部署目录")
        print("2. 将 config/ 目录复制到部署目录（用户可修改配置）")
        print("3. 将 docs/ 目录复制到部署目录（包含数据库初始化脚本）")
        print("4. 将 setup_database.sh 复制到部署目录并设置执行权限")
        print("5. macOS 首次运行可能需要右键点击应用选择'打开'")
    except subprocess.CalledProcessError as e:
        print(f"\n✗ 打包失败: {e}")
        sys.exit(1)


def build_linux():
    """Linux 平台打包"""
    print("=" * 50)
    print("Linux 平台打包")
    print("=" * 50)
    
    cmd = [
        get_pyinstaller_command(),
        "--name=卡车零件报价管理系统",
        "--onefile",
        "--add-data=config:config",  # Linux 使用冒号
        "--add-data=resources:resources",
        "--hidden-import=PySide6",
        "--hidden-import=sqlalchemy",
        "--hidden-import=psycopg2",
        "--hidden-import=pandas",
        "--hidden-import=openpyxl",
        "--hidden-import=psycopg2_binary",
        "--collect-all=PySide6",
        "--collect-all=sqlalchemy",
        "main.py"
    ]
    
    print(f"执行命令: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)
    print("\n打包完成！")
    print("可执行文件位置: dist/卡车零件报价管理系统")


def main():
    """主函数"""
    print("卡车零件报价管理系统 - 打包脚本")
    print("=" * 50)
    
    # 检查当前目录
    if not os.path.exists("main.py"):
        print("错误: 请在项目根目录运行此脚本")
        sys.exit(1)
    
    # 获取平台信息
    system = platform.system()
    print(f"当前平台: {system}")
    print()
    
    # 根据平台选择打包方式
    if system == "Windows":
        build_windows()
    elif system == "Darwin":  # macOS
        build_macos()
    elif system == "Linux":
        build_linux()
    else:
        print(f"错误: 不支持的平台: {system}")
        sys.exit(1)
    
    print("\n" + "=" * 50)
    print("打包完成！")
    print("=" * 50)
    print("\n注意事项:")
    print("1. 确保 config/settings.json 文件存在")
    print("2. 首次运行需要配置数据库连接信息")
    print("3. PostgreSQL 驱动已包含在打包文件中")
    print("4. 如果遇到问题，请查看 build/ 目录下的日志文件")


if __name__ == "__main__":
    main()
