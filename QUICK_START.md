# 快速启动指南

## ✅ 依赖安装完成

所有依赖包已成功安装：
- ✅ PySide6 6.10.1
- ✅ SQLAlchemy 2.0.46
- ✅ psycopg2-binary 2.9.11
- ✅ pandas 2.3.3
- ✅ openpyxl 3.1.5

## 🚀 启动应用

### 方式一：使用启动脚本（推荐）

```bash
./start.sh
```

### 方式二：手动启动

```bash
# 1. 激活虚拟环境
source venv/bin/activate

# 2. 运行应用
python main.py
```

## ⚙️ 首次使用配置

### 1. 配置数据库连接

编辑 `config/settings.json`，修改以下信息：

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "database": "truck_parts_quotation",
    "user": "postgres",
    "password": "你的数据库密码"
  }
}
```

### 2. 创建数据库

在 PostgreSQL 中执行：

```sql
CREATE DATABASE truck_parts_quotation;
```

### 3. 初始化数据库表

```bash
# 激活虚拟环境
source venv/bin/activate

# 初始化数据库（使用 SQLAlchemy 模型）
python init_db.py

# 或使用 SQL 脚本
python init_db.py --sql
```

## 📋 使用流程

1. **启动应用** → 会弹出登录对话框，输入用户ID
2. **基础库管理** → 导入零件数据，管理供应商价格
3. **智能报价生成** → 导入 Excel，自动匹配，生成报价单

## 🔍 检查状态

### 查看数据库连接状态

应用启动后，状态栏右侧会显示：
- 🟢 **绿色圆点**：数据库已连接
- 🔴 **红色圆点**：数据库未连接

### 查看日志

日志文件位置：`logs/app.log`

## ⚠️ 常见问题

### 数据库连接失败

1. 检查 PostgreSQL 服务是否运行
2. 检查 `config/settings.json` 中的连接信息
3. 确保数据库已创建

### 应用无法启动

1. 确保虚拟环境已激活
2. 检查所有依赖是否安装：`pip list`
3. 查看日志文件：`logs/app.log`

## 📝 下一步

- 导入测试数据到基础库
- 尝试生成报价单
- 查看使用文档：`docs/` 目录
