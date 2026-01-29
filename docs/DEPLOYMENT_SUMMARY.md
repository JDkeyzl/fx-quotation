# 打包和部署方案总结

## 📦 打包方案

### 工具
- **PyInstaller** - Python 应用打包工具
- 支持 Windows、macOS、Linux

### 打包命令
```bash
# 安装 PyInstaller
pip install pyinstaller

# 执行打包（自动识别平台）
python build.py
```

### 打包输出
- **Windows**: `dist/卡车零件报价管理系统.exe` (约 100-200 MB)
- **macOS**: `dist/卡车零件报价管理系统` (约 100-200 MB)

---

## 🗄️ 数据库部署方案

### 推荐方案：本地 PostgreSQL

#### Windows
1. 下载安装 PostgreSQL: https://www.postgresql.org/download/windows/
2. 运行 `setup_database.bat` 初始化数据库

#### macOS
1. 安装 PostgreSQL:
   ```bash
   brew install postgresql@14
   # 或使用 Postgres.app
   ```
2. 运行 `setup_database.sh` 初始化数据库

#### Linux
1. 安装 PostgreSQL:
   ```bash
   sudo apt-get install postgresql  # Ubuntu/Debian
   ```
2. 运行 `setup_database.sh` 初始化数据库

---

## 📋 完整部署流程

### 1. 开发环境打包
```bash
# 激活虚拟环境
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# 执行打包
python build.py
```

### 2. 创建部署包
```
部署包/
├── 卡车零件报价管理系统.exe    # 主程序（Windows）
├── 卡车零件报价管理系统         # 主程序（macOS/Linux）
├── config/                      # 配置文件目录
│   └── settings.json           # 数据库配置（用户可修改）
├── docs/                        # 文档目录
│   ├── init_database.sql       # 数据库初始化脚本
│   └── deployment_plan.md      # 详细部署文档
├── setup_database.bat           # Windows 数据库安装脚本
├── setup_database.sh            # macOS/Linux 数据库安装脚本
└── README.txt                   # 用户使用说明
```

### 3. 用户安装步骤
1. **安装 PostgreSQL**（如果未安装）
2. **运行数据库初始化脚本** (`setup_database.bat` 或 `setup_database.sh`)
3. **配置数据库连接**（可选，修改 `config/settings.json`）
4. **运行应用**

---

## ⚠️ 需要修改的代码

### 1. 路径处理（支持打包后路径）
- `main.py` - 配置文件路径
- `src/utils/db_manager.py` - 配置文件路径
- `src/utils/logger.py` - 日志文件路径

### 2. 资源文件访问
- 确保所有资源文件使用相对路径
- 配置文件需要包含在打包文件中

---

## ✅ 部署检查清单

### 打包前
- [ ] 所有依赖已安装
- [ ] 配置文件存在
- [ ] 代码已修改支持打包路径
- [ ] 功能测试通过

### 打包后
- [ ] 可执行文件生成成功
- [ ] 配置文件包含在打包文件中
- [ ] 测试运行应用

### 部署后
- [ ] PostgreSQL 已安装
- [ ] 数据库已初始化
- [ ] 应用可以连接数据库
- [ ] 所有功能正常

---

## 📝 详细文档

完整部署方案请查看: `docs/deployment_plan.md`

---

**请确认此方案，确认后我将开始实施代码修改。**
