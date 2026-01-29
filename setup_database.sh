#!/bin/bash
# 卡车零件报价管理系统 - 数据库初始化脚本

echo "========================================"
echo "卡车零件报价管理系统 - 数据库初始化"
echo "========================================"
echo

# 检查 PostgreSQL 是否安装
if ! command -v psql &> /dev/null; then
    echo "[错误] 未找到 PostgreSQL，请先安装 PostgreSQL"
    echo "macOS: brew install postgresql@14 或使用 Postgres.app"
    echo "Linux: sudo apt-get install postgresql (Ubuntu/Debian)"
    exit 1
fi

echo "[1/3] 检查数据库是否存在..."
if psql -U postgres -lqt | cut -d \| -f 1 | grep -qw truck_parts_quotation; then
    echo "数据库已存在，跳过创建"
else
    echo "[2/3] 创建数据库..."
    createdb -U postgres truck_parts_quotation 2>/dev/null
    if [ $? -eq 0 ]; then
        echo "数据库创建成功"
    else
        echo "[错误] 数据库创建失败，请检查 PostgreSQL 是否运行"
        echo "macOS: brew services start postgresql@14"
        echo "或打开 Postgres.app"
        exit 1
    fi
fi

echo "[3/3] 初始化数据库结构..."
if [ -f "docs/init_database.sql" ]; then
    psql -U postgres -d truck_parts_quotation -f docs/init_database.sql
    if [ $? -eq 0 ]; then
        echo
        echo "========================================"
        echo "数据库初始化成功！"
        echo "========================================"
        echo
        echo "数据库信息:"
        echo "  数据库名: truck_parts_quotation"
        echo "  用户名: postgres"
        echo "  端口: 5432"
        echo
        echo "请在 config/settings.json 中配置数据库连接信息"
    else
        echo "[错误] 数据库初始化失败"
        exit 1
    fi
else
    echo "[警告] 未找到 docs/init_database.sql 文件"
fi
