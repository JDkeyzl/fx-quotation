#!/bin/bash
# 快速安装 PostgreSQL（使用 Homebrew）

echo "=========================================="
echo "PostgreSQL 快速安装脚本"
echo "=========================================="
echo ""

# 检查 Homebrew
if ! command -v brew &> /dev/null; then
    echo "❌ 未找到 Homebrew"
    echo ""
    echo "请先安装 Homebrew："
    echo '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    echo ""
    echo "安装完成后，重新运行此脚本"
    exit 1
fi

echo "✓ 找到 Homebrew"
echo ""

# 检查是否已安装 PostgreSQL
if command -v psql &> /dev/null; then
    echo "✓ PostgreSQL 已安装"
    psql --version
    echo ""
    
    # 检查服务是否运行
    if lsof -i :5432 &> /dev/null; then
        echo "✓ PostgreSQL 服务正在运行"
    else
        echo "⚠ PostgreSQL 服务未运行"
        echo ""
        echo "启动服务："
        echo "  brew services start postgresql@14"
        echo "  或"
        echo "  brew services start postgresql"
    fi
    exit 0
fi

echo "开始安装 PostgreSQL..."
echo ""

# 安装 PostgreSQL
echo "1. 安装 PostgreSQL..."
brew install postgresql@14

if [ $? -ne 0 ]; then
    echo "❌ 安装失败"
    exit 1
fi

echo ""
echo "✓ PostgreSQL 安装成功"
echo ""

# 启动服务
echo "2. 启动 PostgreSQL 服务..."
brew services start postgresql@14

if [ $? -ne 0 ]; then
    echo "⚠ 启动服务失败，请手动启动："
    echo "  brew services start postgresql@14"
    exit 1
fi

echo ""
echo "✓ PostgreSQL 服务已启动"
echo ""

# 等待服务启动
echo "3. 等待服务就绪..."
sleep 3

# 检查服务状态
if lsof -i :5432 &> /dev/null; then
    echo "✓ 服务运行正常"
else
    echo "⚠ 服务可能未完全启动，请稍等片刻"
fi

echo ""
echo "=========================================="
echo "安装完成！"
echo "=========================================="
echo ""
echo "下一步："
echo "1. 设置 postgres 用户密码："
echo "   psql postgres"
echo "   ALTER USER postgres PASSWORD '你的密码';"
echo "   \\q"
echo ""
echo "2. 更新 config/settings.json 中的密码"
echo ""
echo "3. 创建数据库："
echo "   source venv/bin/activate"
echo "   python setup_local_db.py"
echo ""
echo "4. 初始化表结构："
echo "   python init_db.py"
echo ""
echo "5. 验证连接："
echo "   python check_db.py"
echo ""
