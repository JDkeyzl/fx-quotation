# 本地 PostgreSQL 设置指南

## 检查 PostgreSQL 状态

### 1. 检查服务是否运行

**macOS (Homebrew 安装):**
```bash
brew services list | grep postgres
```

**启动 PostgreSQL (Homebrew):**
```bash
brew services start postgresql@14
# 或
brew services start postgresql@15
# 或
brew services start postgresql@16
```

**macOS (其他安装方式):**
```bash
# 检查进程
ps aux | grep postgres

# 如果未运行，尝试启动
pg_ctl -D /usr/local/var/postgres start
# 或
pg_ctl -D /opt/homebrew/var/postgres start
```

### 2. 检查端口

```bash
lsof -i :5432
```

如果看到 `postgres` 进程，说明服务正在运行。

## 创建数据库

### 方法一：使用 psql 命令行

```bash
# 连接到 PostgreSQL
psql -U postgres

# 在 psql 中执行
CREATE DATABASE truck_parts_quotation;

# 退出
\q
```

### 方法二：使用 Python 脚本

如果无法使用 psql，可以使用以下 Python 脚本：

```python
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# 连接到默认的 postgres 数据库
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    user="postgres",
    password="你的密码",
    database="postgres"  # 连接到默认数据库
)
conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)

cursor = conn.cursor()
cursor.execute("CREATE DATABASE truck_parts_quotation;")
print("数据库创建成功！")
cursor.close()
conn.close()
```

## 配置数据库连接

编辑 `config/settings.json`:

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "database": "truck_parts_quotation",
    "user": "postgres",
    "password": "你的实际密码",  // 修改这里
    "pool_size": 10,
    "max_overflow": 20,
    "pool_timeout": 30,
    "pool_recycle": 3600
  }
}
```

## 初始化数据库表

配置完成后，运行：

```bash
source venv/bin/activate
python init_db.py
```

## 常见问题

### 1. 连接被拒绝 (Connection refused)

**原因**: PostgreSQL 服务未运行

**解决**:
```bash
# Homebrew
brew services start postgresql@版本号

# 或手动启动
pg_ctl -D /usr/local/var/postgres start
```

### 2. 认证失败

**原因**: 用户名或密码错误

**解决**: 检查 `config/settings.json` 中的用户名和密码

### 3. 数据库不存在

**原因**: 数据库 `truck_parts_quotation` 未创建

**解决**: 按照上面的步骤创建数据库

### 4. 找不到 psql 命令

**原因**: PostgreSQL 未安装或未添加到 PATH

**解决**:
```bash
# 使用 Homebrew 安装
brew install postgresql@14

# 添加到 PATH (添加到 ~/.zshrc 或 ~/.bash_profile)
export PATH="/opt/homebrew/opt/postgresql@14/bin:$PATH"
```

## 测试连接

运行检查脚本：

```bash
source venv/bin/activate
python check_db.py
```

如果看到 "✓ 数据库连接正常"，说明配置成功！
