# PostgreSQL 数据库部署指南

## 一、Windows 部署

### 步骤1: 安装 PostgreSQL

1. **下载安装包**
   - 访问: https://www.postgresql.org/download/windows/
   - 下载 PostgreSQL 14 或更高版本
   - 推荐使用 EnterpriseDB 提供的安装程序

2. **运行安装程序**
   - 双击下载的 `.exe` 文件
   - 选择安装路径（默认: `C:\Program Files\PostgreSQL\14`）
   - 选择数据目录（默认: `C:\Program Files\PostgreSQL\14\data`）
   - **重要**: 设置 postgres 用户密码（建议: `123456`，与配置文件一致）

3. **完成安装**
   - 安装完成后，PostgreSQL 服务会自动启动
   - 可以在"服务"中查看 `postgresql-x64-14` 服务状态

### 步骤2: 验证安装

打开命令提示符（CMD）或 PowerShell：

```bash
# 检查 PostgreSQL 版本
psql --version

# 测试连接
psql -U postgres
# 输入密码后，如果看到 postgres=# 提示符，说明安装成功
```

### 步骤3: 初始化数据库

**方法1: 使用提供的脚本（推荐）**

1. 将 `setup_database.bat` 复制到项目目录
2. 双击运行 `setup_database.bat`
3. 按提示输入 postgres 用户密码

**方法2: 手动执行**

打开命令提示符，执行：

```bash
# 1. 创建数据库
psql -U postgres -c "CREATE DATABASE truck_parts_quotation;"

# 2. 初始化数据库结构
psql -U postgres -d truck_parts_quotation -f docs\init_database.sql
```

### 步骤4: 配置应用

编辑 `config/settings.json`，确保数据库配置正确：

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "database": "truck_parts_quotation",
    "user": "postgres",
    "password": "123456"
  }
}
```

---

## 二、macOS 部署

### 步骤1: 安装 PostgreSQL

**方法1: 使用 Homebrew（推荐）**

```bash
# 安装 Homebrew（如果未安装）
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 安装 PostgreSQL
brew install postgresql@14

# 启动 PostgreSQL 服务
brew services start postgresql@14
```

**方法2: 使用 Postgres.app（图形界面，更简单）**

1. 下载 Postgres.app: https://postgresapp.com/
2. 将 Postgres.app 拖到 Applications 文件夹
3. 打开 Postgres.app，点击"Initialize"初始化数据库
4. 点击"Start"启动服务

### 步骤2: 验证安装

打开终端（Terminal）：

```bash
# 检查 PostgreSQL 版本
psql --version

# 测试连接（Homebrew 方式）
psql -U postgres

# 或（Postgres.app 方式，使用默认用户）
psql -d postgres
```

### 步骤3: 初始化数据库

**方法1: 使用提供的脚本（推荐）**

```bash
# 给脚本添加执行权限
chmod +x setup_database.sh

# 运行脚本
./setup_database.sh
```

**方法2: 手动执行**

```bash
# 1. 创建数据库
createdb -U postgres truck_parts_quotation

# 2. 初始化数据库结构
psql -U postgres -d truck_parts_quotation -f docs/init_database.sql
```

### 步骤4: 配置应用

编辑 `config/settings.json`，确保数据库配置正确：

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "database": "truck_parts_quotation",
    "user": "postgres",
    "password": ""  # Postgres.app 默认无密码
  }
}
```

**注意**: 如果使用 Postgres.app 且未设置密码，`password` 字段可以为空字符串。

---

## 三、Linux 部署

### 步骤1: 安装 PostgreSQL

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install postgresql postgresql-contrib
```

**CentOS/RHEL:**
```bash
sudo yum install postgresql-server postgresql-contrib
sudo postgresql-setup initdb
```

### 步骤2: 启动 PostgreSQL

```bash
# Ubuntu/Debian
sudo systemctl start postgresql
sudo systemctl enable postgresql

# CentOS/RHEL
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### 步骤3: 设置 postgres 用户密码

```bash
# 切换到 postgres 用户
sudo -u postgres psql

# 在 psql 中执行
ALTER USER postgres PASSWORD '123456';
\q
```

### 步骤4: 初始化数据库

```bash
# 给脚本添加执行权限
chmod +x setup_database.sh

# 运行脚本
./setup_database.sh
```

---

## 四、验证部署

### 1. 检查数据库服务状态

**Windows:**
```bash
# 在服务管理器中查看 postgresql-x64-14 服务状态
# 或在 PowerShell 中执行
Get-Service postgresql*
```

**macOS (Homebrew):**
```bash
brew services list
```

**Linux:**
```bash
sudo systemctl status postgresql
```

### 2. 测试数据库连接

```bash
# 连接数据库
psql -U postgres -d truck_parts_quotation

# 查看表
\dt

# 应该看到以下表：
# - parts
# - supplier_prices
# - part_relations
```

### 3. 测试应用连接

1. 启动应用
2. 检查状态栏的数据库连接指示灯（应该是绿色）
3. 尝试导入一个 Excel 文件
4. 检查日志文件 `logs/app.log` 是否有错误

---

## 五、常见问题

### Q1: 无法连接到数据库

**可能原因**:
1. PostgreSQL 服务未启动
2. 端口被占用
3. 防火墙阻止连接
4. 密码错误

**解决方法**:
1. 检查服务状态（见"验证部署"部分）
2. 检查端口: `netstat -an | grep 5432`
3. 检查防火墙设置
4. 重置密码: `ALTER USER postgres PASSWORD '新密码';`

### Q2: 数据库初始化失败

**可能原因**:
1. 数据库已存在
2. 权限不足
3. SQL 脚本路径错误

**解决方法**:
1. 删除现有数据库: `DROP DATABASE truck_parts_quotation;`
2. 使用 postgres 用户执行脚本
3. 检查 SQL 文件路径是否正确

### Q3: macOS 找不到 psql 命令

**解决方法**:
```bash
# Homebrew 方式
export PATH="/usr/local/opt/postgresql@14/bin:$PATH"

# 或添加到 ~/.zshrc 或 ~/.bash_profile
echo 'export PATH="/usr/local/opt/postgresql@14/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

### Q4: Windows 提示"psql 不是内部或外部命令"

**解决方法**:
1. 将 PostgreSQL 的 bin 目录添加到系统 PATH
   - 默认路径: `C:\Program Files\PostgreSQL\14\bin`
2. 或在命令提示符中使用完整路径:
   ```bash
   "C:\Program Files\PostgreSQL\14\bin\psql.exe" -U postgres
   ```

---

## 六、数据库维护

### 备份数据库

```bash
# Windows
pg_dump -U postgres truck_parts_quotation > backup.sql

# macOS/Linux
pg_dump -U postgres truck_parts_quotation > backup.sql
```

### 恢复数据库

```bash
# Windows
psql -U postgres truck_parts_quotation < backup.sql

# macOS/Linux
psql -U postgres truck_parts_quotation < backup.sql
```

### 查看数据库大小

```sql
SELECT pg_size_pretty(pg_database_size('truck_parts_quotation'));
```

### 优化数据库

```sql
-- 更新统计信息
ANALYZE;

-- 清理数据库
VACUUM;
```

---

## 七、安全建议

1. **修改默认密码**: 生产环境不要使用默认密码
2. **限制访问**: 只允许本地连接（`localhost`）
3. **定期备份**: 设置自动备份任务
4. **更新版本**: 定期更新 PostgreSQL 到最新版本

---

## 八、快速参考

### 常用命令

```bash
# 启动服务
# Windows: 在服务管理器中启动
# macOS: brew services start postgresql@14
# Linux: sudo systemctl start postgresql

# 停止服务
# Windows: 在服务管理器中停止
# macOS: brew services stop postgresql@14
# Linux: sudo systemctl stop postgresql

# 连接数据库
psql -U postgres -d truck_parts_quotation

# 查看所有数据库
psql -U postgres -l

# 查看表
psql -U postgres -d truck_parts_quotation -c "\dt"
```

---

**部署完成后，请运行应用测试数据库连接！**
