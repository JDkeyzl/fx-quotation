# PostgreSQL 安装步骤（macOS）

## 🎯 推荐方式：Postgres.app（最简单，5分钟完成）

### 步骤 1: 下载 Postgres.app

访问：**https://postgresapp.com/**

点击 "Download" 下载最新版本。

### 步骤 2: 安装

1. 打开下载的 `.dmg` 文件
2. 将 Postgres.app 拖拽到 Applications 文件夹
3. 打开 Applications，双击 Postgres.app

### 步骤 3: 启动服务

1. 在 Postgres.app 窗口中，点击 **"Start"** 按钮
2. 看到绿色指示灯表示服务已启动

### 步骤 4: 配置 PATH（可选，方便使用 psql 命令）

```bash
# 编辑 ~/.zshrc
nano ~/.zshrc

# 添加以下行
export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"

# 保存并退出（Ctrl+X, Y, Enter）

# 重新加载配置
source ~/.zshrc
```

### 步骤 5: 设置密码

```bash
# 连接到 PostgreSQL
psql postgres

# 在 psql 中执行（将 'your_password' 替换为你的密码）
ALTER USER postgres PASSWORD 'your_password';

# 退出
\q
```

### 步骤 6: 更新配置文件

编辑 `config/settings.json`，修改密码：

```json
{
  "database": {
    "password": "your_password"  // 修改这里
  }
}
```

### 步骤 7: 创建数据库

```bash
source venv/bin/activate
python setup_local_db.py
```

### 步骤 8: 初始化表结构

```bash
python init_db.py
```

### 步骤 9: 验证连接

```bash
python check_db.py
```

---

## 方式二：使用 Homebrew（适合开发者）

### 前提条件：安装 Homebrew

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

安装完成后，按照提示将 Homebrew 添加到 PATH。

### 安装 PostgreSQL

```bash
# 安装 PostgreSQL 14
brew install postgresql@14

# 启动服务
brew services start postgresql@14

# 验证安装
psql --version
lsof -i :5432
```

然后按照上面的步骤 5-9 继续配置。

---

## 方式三：使用官方安装包

1. 访问：https://www.postgresql.org/download/macosx/
2. 下载适合你系统的版本（Intel 或 Apple Silicon）
3. 双击 `.dmg` 文件安装
4. 安装过程中会提示设置 postgres 用户密码
5. 安装完成后，PostgreSQL 会自动启动

然后按照上面的步骤 6-9 继续配置。

---

## ✅ 安装验证

安装完成后，运行以下命令验证：

```bash
# 检查服务是否运行
lsof -i :5432

# 测试连接
psql -U postgres -d postgres
```

如果看到 PostgreSQL 提示符，说明安装成功！

---

## 🚀 快速开始（Postgres.app 方式）

如果你选择 Postgres.app，可以按以下顺序执行：

```bash
# 1. 下载并安装 Postgres.app（手动操作）
# 2. 启动 Postgres.app 并点击 Start（手动操作）
# 3. 设置密码（在终端执行）
psql postgres -c "ALTER USER postgres PASSWORD 'your_password';"

# 4. 更新配置文件（编辑 config/settings.json）

# 5. 创建数据库
source venv/bin/activate
python setup_local_db.py

# 6. 初始化表结构
python init_db.py

# 7. 验证连接
python check_db.py

# 8. 重启应用（如果正在运行）
python main.py
```

---

## 📝 注意事项

1. **密码安全**：设置一个安全的密码，并妥善保管
2. **配置文件**：确保 `config/settings.json` 中的密码与数据库密码一致
3. **服务状态**：确保 PostgreSQL 服务始终运行（Postgres.app 需要手动启动）

完成安装后，应用的状态栏应该显示绿色圆点（已连接）！
