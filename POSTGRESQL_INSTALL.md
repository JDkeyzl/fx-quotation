# PostgreSQL 安装指南（macOS）

## 🔍 当前状态

检测到系统**未安装 PostgreSQL**。需要先安装 PostgreSQL 才能使用数据库功能。

## 📦 安装方式

### 方式一：使用 Homebrew（推荐，适合开发者）

#### 1. 安装 Homebrew（如果未安装）

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

安装完成后，按照提示将 Homebrew 添加到 PATH。

#### 2. 安装 PostgreSQL

```bash
# 安装 PostgreSQL 14（稳定版本）
brew install postgresql@14

# 或安装最新版本
brew install postgresql
```

#### 3. 启动服务

```bash
# 启动 PostgreSQL 服务
brew services start postgresql@14

# 或（如果安装的是最新版本）
brew services start postgresql
```

#### 4. 验证安装

```bash
# 检查服务状态
brew services list | grep postgres

# 检查端口
lsof -i :5432

# 测试连接
psql -U postgres -d postgres
```

### 方式二：使用官方安装包（适合普通用户）

1. **访问下载页面**
   - https://www.postgresql.org/download/macosx/
   - 选择适合你系统的版本（Intel 或 Apple Silicon）

2. **下载并安装**
   - 下载 `.dmg` 文件
   - 双击安装
   - 按照安装向导完成安装

3. **设置密码**
   - 安装过程中会提示设置 postgres 用户密码
   - 记住这个密码，稍后需要配置到 `config/settings.json`

4. **启动服务**
   - 安装完成后，PostgreSQL 通常会自动启动
   - 可以在"系统偏好设置"中管理服务

### 方式三：使用 Postgres.app（最简单）

1. **下载 Postgres.app**
   - 访问：https://postgresapp.com/
   - 下载并安装

2. **启动服务**
   - 打开 Postgres.app
   - 点击 "Start" 按钮
   - 服务会自动启动

3. **配置 PATH（可选）**
   ```bash
   # 添加到 ~/.zshrc 或 ~/.bash_profile
   export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"
   ```

## ⚙️ 安装后配置

### 1. 设置 postgres 用户密码

如果使用 Homebrew 安装，默认没有密码。需要设置：

```bash
# 连接到 PostgreSQL
psql postgres

# 在 psql 中执行
ALTER USER postgres PASSWORD '你的密码';

# 退出
\q
```

### 2. 更新配置文件

编辑 `config/settings.json`，修改密码：

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "database": "truck_parts_quotation",
    "user": "postgres",
    "password": "你的实际密码"  // 修改这里
  }
}
```

### 3. 创建数据库

```bash
source venv/bin/activate
python setup_local_db.py
```

### 4. 初始化表结构

```bash
python init_db.py
```

### 5. 验证连接

```bash
python check_db.py
```

## 🔧 常见问题

### Q: 安装后无法连接

**A**: 检查以下几点：
1. 服务是否运行：`lsof -i :5432`
2. 密码是否正确
3. 配置文件路径是否正确

### Q: 忘记 postgres 用户密码

**A**: 
1. 编辑 PostgreSQL 配置文件 `pg_hba.conf`
2. 将认证方式改为 `trust`
3. 重启服务
4. 重新设置密码
5. 改回原来的认证方式

### Q: 端口被占用

**A**: 
```bash
# 查看占用端口的进程
lsof -i :5432

# 停止占用端口的进程
kill -9 <PID>
```

## 📝 快速检查清单

- [ ] PostgreSQL 已安装
- [ ] 服务正在运行
- [ ] postgres 用户密码已设置
- [ ] `config/settings.json` 中的密码已更新
- [ ] 数据库 `truck_parts_quotation` 已创建
- [ ] 数据库表已初始化
- [ ] 连接测试通过

## 🚀 下一步

完成安装和配置后：

1. **重启应用**（如果正在运行）
2. **检查状态栏**：应该显示绿色圆点（已连接）
3. **开始使用**：可以导入数据、生成报价单等
