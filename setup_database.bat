@echo off
chcp 65001 >nul
echo ========================================
echo 卡车零件报价管理系统 - 数据库初始化
echo ========================================
echo.

REM 检查 PostgreSQL 是否安装
where psql >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 PostgreSQL，请先安装 PostgreSQL
    echo 下载地址: https://www.postgresql.org/download/windows/
    pause
    exit /b 1
)

echo [1/3] 检查数据库是否存在...
psql -U postgres -c "SELECT 1 FROM pg_database WHERE datname='truck_parts_quotation';" -t >nul 2>&1
if %errorlevel% equ 0 (
    echo 数据库已存在，跳过创建
) else (
    echo [2/3] 创建数据库...
    psql -U postgres -c "CREATE DATABASE truck_parts_quotation;"
    if %errorlevel% neq 0 (
        echo [错误] 数据库创建失败，请检查 PostgreSQL 是否运行
        pause
        exit /b 1
    )
    echo 数据库创建成功
)

echo [3/3] 初始化数据库结构...
if exist "docs\init_database.sql" (
    psql -U postgres -d truck_parts_quotation -f docs\init_database.sql
    if %errorlevel% equ 0 (
        echo.
        echo ========================================
        echo 数据库初始化成功！
        echo ========================================
        echo.
        echo 数据库信息:
        echo   数据库名: truck_parts_quotation
        echo   用户名: postgres
        echo   端口: 5432
        echo.
        echo 请在 config/settings.json 中配置数据库连接信息
    ) else (
        echo [错误] 数据库初始化失败
        pause
        exit /b 1
    )
) else (
    echo [警告] 未找到 docs\init_database.sql 文件
)

pause
