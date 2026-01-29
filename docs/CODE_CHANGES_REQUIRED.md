# 打包支持 - 需要修改的代码

## 一、需要修改的文件清单

### 1. `main.py` - 主入口文件
**修改内容**: 支持打包后的路径处理

### 2. `src/utils/db_manager.py` - 数据库管理器
**修改内容**: 配置文件路径处理

### 3. `src/utils/logger.py` - 日志管理器
**修改内容**: 日志文件路径处理

### 4. `src/utils/user_manager.py` - 用户管理器
**修改内容**: 配置文件路径处理（如果需要）

---

## 二、具体修改内容

### 修改1: main.py

**位置**: 文件开头，导入部分之后

**添加代码**:
```python
import sys
import os
from pathlib import Path

# 判断是否打包（PyInstaller）
def get_base_path():
    """获取基础路径（支持打包后路径）"""
    if getattr(sys, 'frozen', False):
        # 打包后的路径
        return Path(sys.executable).parent
    else:
        # 开发环境路径
        return Path(__file__).parent

# 获取项目根目录
project_root = get_base_path()
```

**修改位置**: `config_path` 的获取方式
```python
# 原代码
config_path = os.path.join(project_root, 'config', 'settings.json')

# 修改为
config_path = project_root / 'config' / 'settings.json'
```

---

### 修改2: src/utils/db_manager.py

**位置**: `load_config` 方法

**原代码**:
```python
if config_path is None:
    # 获取项目根目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
    config_path = os.path.join(project_root, 'config', 'settings.json')
```

**修改为**:
```python
if config_path is None:
    # 判断是否打包
    if getattr(sys, 'frozen', False):
        # 打包后：配置文件在可执行文件同目录
        config_path = Path(sys.executable).parent / 'config' / 'settings.json'
    else:
        # 开发环境：配置文件在项目根目录
        current_dir = Path(__file__).parent
        project_root = current_dir.parent.parent
        config_path = project_root / 'config' / 'settings.json'
```

**需要添加导入**:
```python
import sys
from pathlib import Path
```

---

### 修改3: src/utils/logger.py

**位置**: `setup` 方法

**原代码**:
```python
log_file = log_config.get('file', 'logs/app.log')
log_dir = os.path.dirname(log_file)
if log_dir:
    Path(log_dir).mkdir(parents=True, exist_ok=True)
```

**修改为**:
```python
# 获取日志文件路径
log_file = log_config.get('file', 'logs/app.log')

# 判断是否打包
if getattr(sys, 'frozen', False):
    # 打包后：日志文件在可执行文件同目录
    log_dir = Path(sys.executable).parent / 'logs'
    log_file_path = log_dir / 'app.log'
else:
    # 开发环境：日志文件在项目根目录
    log_dir = Path(__file__).parent.parent.parent / 'logs'
    log_file_path = log_dir / 'app.log'

# 创建日志目录
log_dir.mkdir(parents=True, exist_ok=True)
```

**需要添加导入**:
```python
import sys
```

**修改文件处理器**:
```python
# 原代码
file_handler = logging.handlers.RotatingFileHandler(
    log_file,
    ...
)

# 修改为
file_handler = logging.handlers.RotatingFileHandler(
    str(log_file_path),  # 使用完整路径
    ...
)
```

---

### 修改4: src/utils/user_manager.py（如果需要）

**位置**: `__init__` 方法

**原代码**:
```python
if config_path is None:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
    config_path = os.path.join(project_root, 'config', 'settings.json')
```

**修改为**:
```python
if config_path is None:
    # 判断是否打包
    if getattr(sys, 'frozen', False):
        config_path = Path(sys.executable).parent / 'config' / 'settings.json'
    else:
        current_dir = Path(__file__).parent
        project_root = current_dir.parent.parent
        config_path = project_root / 'config' / 'settings.json'
```

**需要添加导入**:
```python
import sys
from pathlib import Path
```

---

## 三、修改后的文件结构

### 打包后的目录结构
```
部署目录/
├── 卡车零件报价管理系统.exe    # 主程序（Windows）
├── config/                      # 配置文件目录
│   └── settings.json           # 数据库配置（用户可修改）
├── logs/                        # 日志文件目录（自动创建）
│   └── app.log
└── docs/                        # 文档目录（可选）
    └── init_database.sql
```

---

## 四、测试要点

1. **路径测试**
   - 打包后配置文件是否能正确读取
   - 日志文件是否能正确写入
   - 资源文件是否能正确访问

2. **功能测试**
   - 数据库连接是否正常
   - 导入功能是否正常
   - 查询功能是否正常
   - 导出功能是否正常

3. **错误处理**
   - 配置文件不存在时的处理
   - 数据库连接失败时的处理
   - 日志文件写入失败时的处理

---

## 五、注意事项

1. **配置文件位置**
   - 打包后，配置文件应该在可执行文件同目录的 `config/` 文件夹中
   - 用户需要能够修改配置文件（数据库连接信息）

2. **日志文件位置**
   - 打包后，日志文件应该在可执行文件同目录的 `logs/` 文件夹中
   - 日志目录需要自动创建

3. **资源文件**
   - 如果使用资源文件（图标、图片），需要确保路径正确
   - 使用 `--add-data` 参数包含资源文件

4. **临时文件**
   - PyInstaller 打包后，临时文件在 `sys._MEIPASS`
   - 配置文件不应放在临时目录（会被删除）

---

## 六、实施步骤

1. ✅ 修改 `main.py`
2. ✅ 修改 `src/utils/db_manager.py`
3. ✅ 修改 `src/utils/logger.py`
4. ✅ 修改 `src/utils/user_manager.py`（如果需要）
5. ✅ 测试开发环境功能
6. ✅ 执行打包测试
7. ✅ 测试打包后的应用
