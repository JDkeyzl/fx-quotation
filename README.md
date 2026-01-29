# 卡车零件报价管理系统

跨平台的卡车零件报价管理系统，支持 Windows 和 macOS。

## 技术栈

- **Python**: 3.10+
- **UI框架**: PySide6
- **数据库**: PostgreSQL
- **数据处理**: Pandas
- **ORM**: SQLAlchemy

## 项目结构

```
报价系统/
├── src/                    # 源代码目录
│   ├── models/            # 数据模型
│   ├── views/             # 视图（UI组件）
│   ├── controllers/       # 控制器（业务逻辑）
│   └── utils/             # 工具模块
│       ├── db_manager.py  # 数据库连接管理器
│       └── logger.py      # 日志记录模块
├── resources/             # 资源文件（图标等）
├── config/                # 配置文件
│   └── settings.json      # 应用配置
├── docs/                  # 开发文档
├── logs/                  # 日志文件（自动生成）
├── main.py               # 主入口文件
├── requirements.txt      # Python依赖
└── README.md            # 项目说明
```

## 安装与配置

### 1. 创建虚拟环境

```bash
# 使用 venv
python3 -m venv venv

# 激活虚拟环境
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置数据库

编辑 `config/settings.json`，配置 PostgreSQL 数据库连接信息：

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "database": "truck_parts_quotation",
    "user": "postgres",
    "password": "your_password_here",
    "pool_size": 10,
    "max_overflow": 20
  }
}
```

### 4. 创建数据库

在 PostgreSQL 中创建数据库：

```sql
CREATE DATABASE truck_parts_quotation;
```

## 运行

```bash
python main.py
```

## 开发规范

- 采用 MVC 架构模式
- 使用 SQLAlchemy ORM 进行数据库操作
- 统一的日志记录系统
- 配置文件统一管理

## 许可证

[待定]
