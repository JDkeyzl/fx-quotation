# 卡车零件报价管理系统 - 打包和部署方案

## 一、项目概述

### 技术栈
- **开发语言**: Python 3.10+
- **UI框架**: PySide6 (Qt for Python)
- **数据库**: PostgreSQL 12+
- **数据处理**: Pandas, openpyxl
- **ORM**: SQLAlchemy 2.0+

### 项目结构
```
报价系统/
├── main.py                 # 主入口文件
├── src/                    # 源代码目录
│   ├── controllers/        # 控制器
│   ├── models/            # 数据模型
│   ├── utils/             # 工具类
│   └── views/             # 视图
├── config/                 # 配置文件
│   ├── settings.json      # 数据库配置
│   └── column_mappings.json
├── resources/              # 资源文件（图标等）
├── docs/                   # 文档
└── logs/                   # 日志文件
```

---

## 二、打包方案（PyInstaller）

### 2.1 打包工具选择

**推荐**: PyInstaller
- ✅ 支持 Windows、macOS、Linux
- ✅ 单文件打包（--onefile）
- ✅ 自动处理依赖
- ✅ 支持隐藏控制台窗口

### 2.2 打包配置

#### Windows 平台
```bash
pyinstaller --name=卡车零件报价管理系统 \
  --onefile \
  --windowed \
  --add-data="config;config" \
  --add-data="resources;resources" \
  --hidden-import=PySide6 \
  --hidden-import=sqlalchemy \
  --hidden-import=psycopg2 \
  --hidden-import=psycopg2_binary \
  --hidden-import=pandas \
  --hidden-import=openpyxl \
  --collect-all=PySide6 \
  --collect-all=sqlalchemy \
  main.py
```

#### macOS 平台
```bash
pyinstaller --name=卡车零件报价管理系统 \
  --onefile \
  --windowed \
  --add-data="config:config" \
  --add-data="resources:resources" \
  --hidden-import=PySide6 \
  --hidden-import=sqlalchemy \
  --hidden-import=psycopg2 \
  --hidden-import=psycopg2_binary \
  --hidden-import=pandas \
  --hidden-import=openpyxl \
  --collect-all=PySide6 \
  --collect-all=sqlalchemy \
  main.py
```

### 2.3 打包步骤

1. **安装 PyInstaller**
   ```bash
   pip install pyinstaller
   ```

2. **执行打包**
   ```bash
   python build.py
   ```
   或直接使用 PyInstaller 命令

3. **打包输出**
   - Windows: `dist/卡车零件报价管理系统.exe`
   - macOS: `dist/卡车零件报价管理系统`
   - 文件大小: 约 100-200 MB（包含所有依赖）

### 2.4 打包注意事项

#### 配置文件处理
- ✅ 配置文件需要包含在打包文件中（使用 `--add-data`）
- ✅ 运行时需要从临时目录读取配置文件
- ⚠️ 需要修改代码以支持打包后的路径

#### 资源文件处理
- ✅ 资源文件（图标、图片）需要包含在打包文件中
- ✅ 使用相对路径或资源路径访问

#### 数据库驱动
- ✅ `psycopg2-binary` 已包含在依赖中
- ✅ PyInstaller 会自动打包二进制驱动

#### 日志文件
- ✅ 日志文件应写入用户目录或应用目录
- ⚠️ 避免写入临时目录（打包后会被删除）

---

## 三、数据库部署方案

### 3.1 部署选项对比

| 方案 | 优点 | 缺点 | 适用场景 |
|------|------|------|----------|
| **方案A: 本地 PostgreSQL** | 性能好、功能完整 | 需要安装配置 | 单机使用、数据量大 |
| **方案B: 嵌入式数据库（SQLite）** | 无需安装、部署简单 | 性能较差、不支持并发 | 单用户、小数据量 |
| **方案C: 远程 PostgreSQL** | 支持多用户、集中管理 | 需要网络、配置复杂 | 多用户、网络环境 |

### 3.2 推荐方案：本地 PostgreSQL（方案A）

#### 3.2.1 Windows 部署

**步骤1: 安装 PostgreSQL**
1. 下载 PostgreSQL 安装包（https://www.postgresql.org/download/windows/）
2. 运行安装程序，设置密码（建议：123456）
3. 安装完成后，PostgreSQL 会自动启动

**步骤2: 创建数据库**
```sql
-- 使用 pgAdmin 或 psql 执行
CREATE DATABASE truck_parts_quotation;
```

**步骤3: 初始化数据库**
```bash
# 使用 psql 执行初始化脚本
psql -U postgres -d truck_parts_quotation -f docs/init_database.sql
```

**步骤4: 配置应用**
- 修改 `config/settings.json` 中的数据库连接信息
- 默认配置：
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

#### 3.2.2 macOS 部署

**步骤1: 安装 PostgreSQL**
```bash
# 使用 Homebrew
brew install postgresql@14

# 或使用 Postgres.app（推荐，图形界面）
# 下载：https://postgresapp.com/
```

**步骤2: 启动 PostgreSQL**
```bash
# Homebrew 方式
brew services start postgresql@14

# Postgres.app 方式：直接打开应用
```

**步骤3: 创建数据库**
```bash
createdb truck_parts_quotation
```

**步骤4: 初始化数据库**
```bash
psql -U postgres -d truck_parts_quotation -f docs/init_database.sql
```

#### 3.2.3 自动化部署脚本

创建 `setup_database.bat` (Windows) 和 `setup_database.sh` (macOS/Linux)：

**Windows (setup_database.bat)**
```batch
@echo off
echo 正在创建数据库...
psql -U postgres -c "CREATE DATABASE truck_parts_quotation;" 2>nul
if errorlevel 1 (
    echo 数据库已存在或创建失败
) else (
    echo 数据库创建成功
)

echo 正在初始化数据库结构...
psql -U postgres -d truck_parts_quotation -f docs\init_database.sql
if errorlevel 1 (
    echo 初始化失败
) else (
    echo 数据库初始化成功
)
pause
```

**macOS/Linux (setup_database.sh)**
```bash
#!/bin/bash
echo "正在创建数据库..."
createdb truck_parts_quotation 2>/dev/null
if [ $? -eq 0 ]; then
    echo "数据库创建成功"
else
    echo "数据库已存在或创建失败"
fi

echo "正在初始化数据库结构..."
psql -U postgres -d truck_parts_quotation -f docs/init_database.sql
if [ $? -eq 0 ]; then
    echo "数据库初始化成功"
else
    echo "初始化失败"
fi
```

### 3.3 备选方案：SQLite（方案B）

如果需要更简单的部署，可以改用 SQLite：

**优点**:
- ✅ 无需安装数据库服务器
- ✅ 单文件数据库，易于备份
- ✅ 部署简单

**缺点**:
- ❌ 性能较差（大数据量时）
- ❌ 不支持并发写入
- ❌ 需要修改代码（SQLAlchemy 支持，但需要调整）

**实施步骤**:
1. 修改 `db_manager.py`，使用 SQLite 连接字符串
2. 修改 `init_database.sql`，适配 SQLite 语法
3. 重新打包应用

---

## 四、完整部署流程

### 4.1 开发环境打包

```bash
# 1. 激活虚拟环境
source venv/bin/activate  # macOS/Linux
# 或
venv\Scripts\activate  # Windows

# 2. 安装打包工具
pip install pyinstaller

# 3. 执行打包
python build.py

# 4. 测试打包后的应用
cd dist
./卡车零件报价管理系统  # macOS/Linux
# 或
卡车零件报价管理系统.exe  # Windows
```

### 4.2 生产环境部署

#### Windows 部署包结构
```
部署包/
├── 卡车零件报价管理系统.exe    # 主程序
├── config/                      # 配置文件（可选，用户可修改）
│   └── settings.json
├── docs/                        # 文档
│   ├── init_database.sql       # 数据库初始化脚本
│   └── deployment_guide.md     # 部署指南
├── setup_database.bat          # 数据库安装脚本
└── README.txt                  # 使用说明
```

#### macOS 部署包结构
```
部署包/
├── 卡车零件报价管理系统          # 主程序
├── config/                      # 配置文件
│   └── settings.json
├── docs/                        # 文档
│   ├── init_database.sql
│   └── deployment_guide.md
├── setup_database.sh            # 数据库安装脚本
└── README.txt                  # 使用说明
```

### 4.3 用户安装步骤

1. **安装 PostgreSQL**（如果未安装）
   - Windows: 运行 PostgreSQL 安装程序
   - macOS: 使用 Homebrew 或 Postgres.app

2. **初始化数据库**
   - 运行 `setup_database.bat` (Windows) 或 `setup_database.sh` (macOS)

3. **配置应用**（可选）
   - 修改 `config/settings.json` 中的数据库连接信息

4. **运行应用**
   - 双击 `卡车零件报价管理系统.exe` (Windows)
   - 或运行 `./卡车零件报价管理系统` (macOS)

---

## 五、代码修改需求

### 5.1 路径处理

需要修改代码以支持打包后的路径：

**修改 `main.py`**:
```python
import sys
import os
from pathlib import Path

# 判断是否打包
if getattr(sys, 'frozen', False):
    # 打包后的路径
    base_path = Path(sys._MEIPASS)
    project_root = Path(sys.executable).parent
else:
    # 开发环境路径
    base_path = Path(__file__).parent
    project_root = base_path

# 配置文件路径
config_path = project_root / 'config' / 'settings.json'
```

**修改 `src/utils/db_manager.py`**:
```python
def load_config(self, config_path: str = None):
    if config_path is None:
        # 判断是否打包
        if getattr(sys, 'frozen', False):
            config_path = Path(sys.executable).parent / 'config' / 'settings.json'
        else:
            config_path = Path(__file__).parent.parent.parent / 'config' / 'settings.json'
    # ... 其余代码
```

### 5.2 日志文件路径

**修改 `src/utils/logger.py`**:
```python
def get_log_path():
    """获取日志文件路径"""
    if getattr(sys, 'frozen', False):
        # 打包后：写入应用目录
        log_dir = Path(sys.executable).parent / 'logs'
    else:
        # 开发环境：项目目录
        log_dir = Path(__file__).parent.parent.parent / 'logs'
    
    log_dir.mkdir(exist_ok=True)
    return log_dir / 'app.log'
```

---

## 六、部署检查清单

### 6.1 打包前检查
- [ ] 所有依赖已安装（requirements.txt）
- [ ] 配置文件存在（config/settings.json）
- [ ] 资源文件完整（resources/）
- [ ] 代码已修改支持打包路径
- [ ] 测试应用功能正常

### 6.2 打包后检查
- [ ] 可执行文件生成成功
- [ ] 文件大小合理（100-200 MB）
- [ ] 配置文件包含在打包文件中
- [ ] 测试运行应用（不连接数据库）
- [ ] 检查错误日志

### 6.3 部署后检查
- [ ] PostgreSQL 已安装并运行
- [ ] 数据库已创建并初始化
- [ ] 应用可以连接数据库
- [ ] 导入功能正常
- [ ] 查询功能正常
- [ ] 导出功能正常

---

## 七、常见问题

### Q1: 打包后的应用无法找到配置文件
**A**: 检查 `--add-data` 参数是否正确，以及代码中的路径处理逻辑。

### Q2: 打包后的应用无法连接数据库
**A**: 
1. 检查 PostgreSQL 是否运行
2. 检查 `config/settings.json` 中的连接信息
3. 检查防火墙设置

### Q3: 打包文件太大
**A**: 
- 使用 `--exclude-module` 排除不需要的模块
- 考虑使用 `--onedir` 而不是 `--onefile`（会生成文件夹）

### Q4: macOS 打包后无法运行（安全限制）
**A**: 
- 右键点击应用，选择"打开"
- 或在"系统偏好设置 > 安全性与隐私"中允许运行

---

## 八、推荐方案总结

### 打包方案
✅ **使用 PyInstaller 单文件打包**
- 简单易用
- 跨平台支持
- 自动处理依赖

### 数据库方案
✅ **本地 PostgreSQL**
- 性能好
- 功能完整
- 支持大数据量

### 部署方式
✅ **提供安装包 + 数据库初始化脚本**
- 用户友好
- 自动化程度高
- 易于维护

---

## 九、下一步行动

1. **代码修改**（必须）
   - [ ] 修改路径处理逻辑（支持打包后路径）
   - [ ] 修改日志文件路径
   - [ ] 测试打包后的应用

2. **打包脚本优化**（可选）
   - [ ] 添加图标文件支持
   - [ ] 优化打包参数
   - [ ] 添加版本信息

3. **部署文档**（必须）
   - [ ] 创建用户使用手册
   - [ ] 创建数据库安装指南
   - [ ] 创建故障排除指南

4. **测试验证**（必须）
   - [ ] 在 Windows 上测试打包
   - [ ] 在 macOS 上测试打包
   - [ ] 测试完整部署流程

---

**请确认此方案是否符合您的需求，确认后我将开始实施代码修改。**
