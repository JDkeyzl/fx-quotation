# 本地开发环境设置指南

## 快速开始

### 1. 创建虚拟环境

```bash
python3 -m venv venv
```

### 2. 激活虚拟环境

**macOS/Linux:**
```bash
source venv/bin/activate
```

**Windows:**
```bash
venv\Scripts\activate
```

### 3. 安装依赖

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**注意**: 如果安装 PySide6 时出现模板文件编译警告，可以忽略，不影响使用。

### 4. 配置数据库

编辑 `config/settings.json`，修改数据库连接信息：

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "database": "truck_parts_quotation",
    "user": "postgres",
    "password": "your_password_here"
  }
}
```

### 5. 初始化数据库

```bash
python init_db.py
```

或者使用 SQL 脚本：

```bash
python init_db.py --sql
```

### 6. 启动应用

**方式一：使用启动脚本（macOS/Linux）**
```bash
./start.sh
```

**方式二：直接运行**
```bash
python main.py
```

## 系统要求

- Python 3.9+ (推荐 3.10+)
- PostgreSQL 数据库
- 足够的磁盘空间（PySide6 等依赖较大）

## 常见问题

### 1. 依赖安装失败

如果遇到依赖安装问题：

```bash
# 升级 pip
pip install --upgrade pip

# 清除缓存重新安装
pip cache purge
pip install -r requirements.txt
```

### 2. PySide6 安装警告

如果看到模板文件编译警告，可以忽略。这是 PySide6 包中的模板文件，不影响实际使用。

### 3. 数据库连接失败

- 确保 PostgreSQL 服务正在运行
- 检查 `config/settings.json` 中的连接信息
- 确保数据库已创建：`CREATE DATABASE truck_parts_quotation;`

### 4. 导入错误

如果遇到模块导入错误：

```bash
# 确保虚拟环境已激活
which python  # 应该指向 venv 目录

# 重新安装依赖
pip install -r requirements.txt
```

## 开发调试

### 查看日志

日志文件位置：`logs/app.log`

### 调试模式

可以在代码中设置日志级别为 DEBUG：

编辑 `config/settings.json`:
```json
{
  "logging": {
    "level": "DEBUG"
  }
}
```

## 下一步

1. 初始化数据库表结构
2. 导入测试数据
3. 开始使用系统功能
