# 本地 PostgreSQL 设置指南

## 🔍 当前状态

根据检查，PostgreSQL 服务当前**未运行**。需要先启动 PostgreSQL 服务。

## 📋 设置步骤

### 步骤 1: 启动 PostgreSQL 服务

#### 方式一：如果已安装 PostgreSQL（推荐）

**macOS 使用 Homebrew 安装的情况：**
```bash
# 查看已安装的 PostgreSQL 版本
brew services list | grep postgres

# 启动服务（根据你的版本号，可能是 14、15 或 16）
brew services start postgresql@14
# 或
brew services start postgresql@15
# 或
brew services start postgresql@16
```

**macOS 使用官方安装包的情况：**
```bash
# 检查安装位置
ls -la /Library/PostgreSQL/*/bin/

# 启动服务（需要管理员权限）
sudo /Library/PostgreSQL/*/bin/pg_ctl -D /Library/PostgreSQL/*/data start
```

**macOS 使用 Postgres.app：**
- 打开 Postgres.app
- 点击 "Start" 按钮

#### 方式二：如果未安装 PostgreSQL

**使用 Homebrew 安装（推荐）：**
```bash
# 安装 PostgreSQL
brew install postgresql@14

# 启动服务
brew services start postgresql@14

# 初始化数据库（首次安装）
initdb /opt/homebrew/var/postgres@14
```

**或下载官方安装包：**
- 访问：https://www.postgresql.org/download/macosx/
- 下载并安装 PostgreSQL
- 安装完成后启动服务

### 步骤 2: 验证服务运行

```bash
# 检查端口
lsof -i :5432

# 或检查进程
ps aux | grep postgres
```

如果看到 `postgres` 进程，说明服务已启动。

### 步骤 3: 配置数据库密码

**首次使用需要设置 postgres 用户密码：**

```bash
# 连接到 PostgreSQL
psql -U postgres

# 在 psql 中设置密码
ALTER USER postgres PASSWORD '你的密码';

# 退出
\q
```

**如果无法连接，可能需要：**
```bash
# 使用当前系统用户连接
psql postgres

# 然后设置 postgres 用户密码
ALTER USER postgres PASSWORD '你的密码';
```

### 步骤 4: 更新配置文件

编辑 `config/settings.json`，修改密码：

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

### 步骤 5: 创建数据库

运行自动设置脚本：

```bash
source venv/bin/activate
python setup_local_db.py
```

或手动创建：

```bash
psql -U postgres

# 在 psql 中执行
CREATE DATABASE truck_parts_quotation;

# 退出
\q
```

### 步骤 6: 初始化数据库表

```bash
source venv/bin/activate
python init_db.py
```

### 步骤 7: 验证连接

```bash
source venv/bin/activate
python check_db.py
```

如果看到 "✓ 数据库连接正常"，说明配置成功！

## 🚀 快速启动命令

完成上述设置后，可以运行：

```bash
# 1. 激活虚拟环境
source venv/bin/activate

# 2. 启动应用
python main.py
```

## ⚠️ 常见问题

### 1. 找不到 psql 命令

**解决**：将 PostgreSQL bin 目录添加到 PATH

```bash
# 编辑 ~/.zshrc 或 ~/.bash_profile
export PATH="/opt/homebrew/opt/postgresql@14/bin:$PATH"
# 或
export PATH="/Library/PostgreSQL/14/bin:$PATH"

# 重新加载
source ~/.zshrc
```

### 2. 连接被拒绝

**解决**：
- 确保 PostgreSQL 服务正在运行
- 检查端口是否为 5432
- 检查防火墙设置

### 3. 认证失败

**解决**：
- 检查用户名和密码是否正确
- 如果使用默认用户，可能需要设置密码
- 检查 `pg_hba.conf` 配置文件

### 4. 数据库已存在

**解决**：
- 运行 `setup_local_db.py` 时会提示是否删除重建
- 或手动删除：`DROP DATABASE truck_parts_quotation;`

## 📝 检查清单

- [ ] PostgreSQL 服务已启动
- [ ] postgres 用户密码已设置
- [ ] `config/settings.json` 中的密码已更新
- [ ] 数据库 `truck_parts_quotation` 已创建
- [ ] 数据库表已初始化
- [ ] 连接测试通过

完成以上步骤后，就可以正常使用系统了！
