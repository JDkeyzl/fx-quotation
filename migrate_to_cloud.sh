#!/bin/bash
# 从本地数据库迁移到云端数据库

# 配置信息（请修改为你的实际信息）
LOCAL_DB="truck_parts_quotation"
LOCAL_USER="postgres"
CLOUD_HOST=""
CLOUD_PORT="3432"
CLOUD_DB="truck_parts_quotation"
CLOUD_USER="postgres"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "========================================"
echo "数据库迁移脚本：本地 → 云端"
echo "========================================"
echo

# 检查参数
if [ -z "$CLOUD_HOST" ]; then
    echo -e "${RED}错误: 请先设置 CLOUD_HOST 变量${NC}"
    echo "编辑此脚本，设置云端数据库地址"
    exit 1
fi

# 步骤1: 导出本地数据库
echo -e "${YELLOW}[1/4] 导出本地数据库...${NC}"
pg_dump -U $LOCAL_USER -d $LOCAL_DB -F c -f truck_parts_quotation.dump
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ 导出成功${NC}"
    DUMP_SIZE=$(du -h truck_parts_quotation.dump | cut -f1)
    echo "  文件大小: $DUMP_SIZE"
else
    echo -e "${RED}✗ 导出失败${NC}"
    exit 1
fi

# 步骤2: 在云端创建数据库（如果不存在）
echo -e "${YELLOW}[2/4] 检查云端数据库...${NC}"
psql -h $CLOUD_HOST -p $CLOUD_PORT -U $CLOUD_USER -d postgres -c "SELECT 1 FROM pg_database WHERE datname='$CLOUD_DB';" -t 2>/dev/null | grep -q 1
if [ $? -ne 0 ]; then
    echo "创建云端数据库..."
    psql -h $CLOUD_HOST -p $CLOUD_PORT -U $CLOUD_USER -d postgres -c "CREATE DATABASE $CLOUD_DB;" 2>/dev/null
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ 数据库创建成功${NC}"
    else
        echo -e "${RED}✗ 数据库创建失败，请检查连接信息${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✓ 数据库已存在${NC}"
fi

# 步骤3: 清空云端数据库（可选，谨慎使用）
read -p "是否清空云端数据库的现有数据？(y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}[3/4] 清空云端数据库...${NC}"
    psql -h $CLOUD_HOST -p $CLOUD_PORT -U $CLOUD_USER -d $CLOUD_DB -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;" 2>/dev/null
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ 清空成功${NC}"
    else
        echo -e "${RED}✗ 清空失败${NC}"
        exit 1
    fi
else
    echo -e "${YELLOW}[3/4] 跳过清空数据库${NC}"
fi

# 步骤4: 导入数据到云端
echo -e "${YELLOW}[4/4] 导入数据到云端...${NC}"
echo "这可能需要几分钟，请耐心等待..."
pg_restore -h $CLOUD_HOST -p $CLOUD_PORT -U $CLOUD_USER -d $CLOUD_DB -v truck_parts_quotation.dump 2>&1 | grep -E "(error|ERROR)" | head -5
if [ ${PIPESTATUS[0]} -eq 0 ]; then
    echo -e "${GREEN}✓ 导入成功${NC}"
else
    echo -e "${RED}✗ 导入失败，请检查错误信息${NC}"
    exit 1
fi

# 步骤5: 验证数据
echo
echo -e "${YELLOW}[验证] 检查数据...${NC}"
PARTS_COUNT=$(psql -h $CLOUD_HOST -p $CLOUD_PORT -U $CLOUD_USER -d $CLOUD_DB -t -c "SELECT COUNT(*) FROM parts;" 2>/dev/null | xargs)
PRICES_COUNT=$(psql -h $CLOUD_HOST -p $CLOUD_PORT -U $CLOUD_USER -d $CLOUD_DB -t -c "SELECT COUNT(*) FROM supplier_prices;" 2>/dev/null | xargs)

if [ ! -z "$PARTS_COUNT" ] && [ ! -z "$PRICES_COUNT" ]; then
    echo -e "${GREEN}✓ 数据验证成功${NC}"
    echo "  零件数量: $PARTS_COUNT"
    echo "  价格记录: $PRICES_COUNT"
else
    echo -e "${RED}✗ 数据验证失败${NC}"
    exit 1
fi

echo
echo "========================================"
echo -e "${GREEN}迁移完成！${NC}"
echo "========================================"
echo
echo "下一步："
echo "1. 更新 config/settings.json 中的数据库连接信息"
echo "2. 重启应用测试连接"
echo
echo "云端数据库信息："
echo "  Host: $CLOUD_HOST"
echo "  Port: $CLOUD_PORT"
echo "  Database: $CLOUD_DB"
echo "  User: $CLOUD_USER"
echo
