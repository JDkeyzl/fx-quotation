#!/bin/bash
# PostgreSQL 安装脚本（macOS）

echo "=========================================="
echo "PostgreSQL 安装指南"
echo "=========================================="
echo ""

# 检查是否已安装
if command -v psql &> /dev/null; then
    echo "✓ PostgreSQL 已安装"
    psql --version
    exit 0
fi

echo "检测到系统未安装 PostgreSQL"
echo ""
echo "请选择安装方式："
echo ""
echo "方式一：使用 Homebrew（推荐）"
echo "  1. 安装 Homebrew（如果未安装）："
echo "     /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
echo ""
echo "  2. 安装 PostgreSQL："
echo "     brew install postgresql@14"
echo ""
echo "  3. 启动服务："
echo "     brew services start postgresql@14"
echo ""
echo "方式二：使用官方安装包"
echo "  1. 访问：https://www.postgresql.org/download/macosx/"
echo "  2. 下载并安装 PostgreSQL"
echo "  3. 安装完成后，PostgreSQL 会自动启动"
echo ""
echo "方式三：使用 Postgres.app（最简单）"
echo "  1. 访问：https://postgresapp.com/"
echo "  2. 下载并安装 Postgres.app"
echo "  3. 打开应用，点击 'Start' 按钮"
echo ""
echo "=========================================="
echo "安装完成后，请运行："
echo "  python setup_local_db.py"
echo "  python init_db.py"
echo "=========================================="
