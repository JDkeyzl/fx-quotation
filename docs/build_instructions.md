# 打包说明文档

## 概述

本文档说明如何使用 PyInstaller 将卡车零件报价管理系统打包为可执行文件，支持 Windows 和 macOS 平台。

## 前置要求

### 1. 安装 PyInstaller

```bash
pip install pyinstaller
```

### 2. 安装所有依赖

```bash
pip install -r requirements.txt
```

### 3. 确保配置文件存在

确保 `config/settings.json` 文件存在（打包时会包含此文件）。

## 打包步骤

### 方法一：使用 build.py 脚本（推荐）

```bash
python build.py
```

脚本会自动检测当前平台并执行相应的打包命令。

### 方法二：手动打包

#### Windows 平台

```bash
pyinstaller --name=卡车零件报价管理系统 ^
    --onefile ^
    --windowed ^
    --add-data=config;config ^
    --add-data=resources;resources ^
    --hidden-import=PySide6 ^
    --hidden-import=sqlalchemy ^
    --hidden-import=psycopg2 ^
    --hidden-import=pandas ^
    --hidden-import=openpyxl ^
    --hidden-import=psycopg2_binary ^
    --collect-all=PySide6 ^
    --collect-all=sqlalchemy ^
    main.py
```

#### macOS 平台

```bash
pyinstaller --name=卡车零件报价管理系统 \
    --onefile \
    --windowed \
    --add-data=config:config \
    --add-data=resources:resources \
    --hidden-import=PySide6 \
    --hidden-import=sqlalchemy \
    --hidden-import=psycopg2 \
    --hidden-import=pandas \
    --hidden-import=openpyxl \
    --hidden-import=psycopg2_binary \
    --collect-all=PySide6 \
    --collect-all=sqlalchemy \
    main.py
```

#### Linux 平台

```bash
pyinstaller --name=卡车零件报价管理系统 \
    --onefile \
    --add-data=config:config \
    --add-data=resources:resources \
    --hidden-import=PySide6 \
    --hidden-import=sqlalchemy \
    --hidden-import=psycopg2 \
    --hidden-import=pandas \
    --hidden-import=openpyxl \
    --hidden-import=psycopg2_binary \
    --collect-all=PySide6 \
    --collect-all=sqlalchemy \
    main.py
```

## 打包参数说明

### 基本参数

- `--name`: 可执行文件名称
- `--onefile`: 打包为单个可执行文件
- `--windowed`: 不显示控制台窗口（Windows/macOS GUI 应用）

### 数据文件

- `--add-data=config;config` (Windows) 或 `--add-data=config:config` (macOS/Linux): 包含配置文件目录
- `--add-data=resources;resources`: 包含资源文件目录

### 隐藏导入

- `--hidden-import=PySide6`: PySide6 UI 框架
- `--hidden-import=sqlalchemy`: SQLAlchemy ORM
- `--hidden-import=psycopg2`: PostgreSQL 驱动
- `--hidden-import=psycopg2_binary`: PostgreSQL 二进制驱动（重要！）
- `--hidden-import=pandas`: 数据处理库
- `--hidden-import=openpyxl`: Excel 文件处理

### 收集所有子模块

- `--collect-all=PySide6`: 收集 PySide6 的所有子模块
- `--collect-all=sqlalchemy`: 收集 SQLAlchemy 的所有子模块

## PostgreSQL 驱动处理

### 问题

PostgreSQL 驱动（psycopg2）在打包时可能遇到问题，因为它是 C 扩展模块。

### 解决方案

1. **使用 psycopg2-binary**（推荐）
   - 在 `requirements.txt` 中使用 `psycopg2-binary` 而不是 `psycopg2`
   - 这是预编译的二进制版本，更容易打包

2. **显式包含驱动**
   - 使用 `--hidden-import=psycopg2_binary`
   - 使用 `--collect-all=psycopg2_binary`（如果需要）

3. **Windows 特殊处理**
   - 如果遇到 DLL 问题，可能需要将 PostgreSQL 的 DLL 文件复制到打包目录
   - 或者使用 `--paths` 参数指定 PostgreSQL 安装路径

## 打包后的文件结构

```
dist/
└── 卡车零件报价管理系统.exe  (Windows)
    或
└── 卡车零件报价管理系统      (macOS/Linux)
```

打包后的可执行文件是自包含的，包含了所有依赖和资源文件。

## 常见问题

### 1. 打包后无法运行

**问题**: 双击可执行文件没有反应或报错

**解决方案**:
- 检查是否有错误日志（通常在 `build/` 目录）
- 尝试在命令行运行可执行文件查看错误信息
- 确保所有依赖都已正确打包

### 2. PostgreSQL 连接失败

**问题**: 打包后无法连接数据库

**解决方案**:
- 确保 `config/settings.json` 文件已正确打包
- 检查 PostgreSQL 驱动是否正确包含
- 如果使用 `psycopg2`，尝试改用 `psycopg2-binary`

### 3. 缺少模块错误

**问题**: 运行时提示缺少某个模块

**解决方案**:
- 在打包命令中添加 `--hidden-import=模块名`
- 使用 `--collect-all=模块名` 收集所有子模块

### 4. 文件路径问题

**问题**: 打包后无法找到配置文件或资源文件

**解决方案**:
- 确保使用 `--add-data` 参数包含必要的目录
- 在代码中使用 `sys._MEIPASS` 获取临时解压目录（PyInstaller 自动处理）

## 优化建议

### 1. 减小文件大小

- 使用 `--exclude-module` 排除不需要的模块
- 使用 `--strip` 去除调试信息（仅 Linux）

### 2. 提高启动速度

- 使用 `--onedir` 而不是 `--onefile`（多文件模式，启动更快）
- 但分发时需要包含整个目录

### 3. 添加图标

- 准备 `.ico` 文件（Windows）或 `.icns` 文件（macOS）
- 使用 `--icon=图标文件路径` 参数

## 测试打包结果

1. **功能测试**
   - 运行可执行文件
   - 测试所有功能模块
   - 检查数据库连接

2. **兼容性测试**
   - 在没有安装 Python 的机器上测试
   - 测试不同操作系统版本

3. **性能测试**
   - 检查启动速度
   - 测试大数据量处理

## 分发说明

打包完成后，可以：

1. **直接分发可执行文件**
   - Windows: `.exe` 文件
   - macOS: 可执行文件（可能需要签名）
   - Linux: 可执行文件

2. **创建安装包**（可选）
   - Windows: 使用 Inno Setup 或 NSIS
   - macOS: 创建 `.dmg` 文件
   - Linux: 创建 `.deb` 或 `.rpm` 包

3. **包含配置文件模板**
   - 提供 `config/settings.json.example`
   - 用户首次运行时需要配置数据库连接

## 注意事项

1. **配置文件**: 打包时包含的配置文件是默认配置，用户首次运行需要修改
2. **数据库**: 确保目标机器可以访问 PostgreSQL 数据库
3. **权限**: macOS 可能需要授予运行权限
4. **杀毒软件**: 某些杀毒软件可能误报，需要添加白名单
