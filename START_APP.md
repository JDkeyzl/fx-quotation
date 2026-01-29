# 启动应用指南

## ✅ 应用已启动

应用正在后台运行。如果看到图形界面，说明启动成功！

## ⚠️ 数据库连接状态

当前数据库连接失败，但应用仍然可以启动用于：
- 查看 UI 界面
- 测试界面功能
- 查看应用结构

**数据库相关功能（以下功能需要数据库连接）：**
- ❌ 基础库管理（导入/导出零件数据）
- ❌ 智能报价生成（匹配零件、生成报价单）
- ✅ UI 界面可以正常显示

## 🔧 如果需要使用完整功能

### 选项 1: 配置本地 PostgreSQL（推荐）

1. **启动 PostgreSQL 服务**
   ```bash
   # 如果使用 Homebrew
   brew services start postgresql@14
   
   # 或使用 Postgres.app，打开应用并点击 Start
   ```

2. **配置数据库密码**
   - 编辑 `config/settings.json`
   - 修改 `password` 字段为你的实际密码

3. **创建数据库**
   ```bash
   source venv/bin/activate
   python setup_local_db.py
   ```

4. **初始化表结构**
   ```bash
   python init_db.py
   ```

5. **重启应用**
   - 关闭当前应用
   - 重新运行：`python main.py`

### 选项 2: 使用远程数据库

修改 `config/settings.json` 中的数据库配置：
```json
{
  "database": {
    "host": "远程主机地址",
    "port": 5432,
    "database": "truck_parts_quotation",
    "user": "用户名",
    "password": "密码"
  }
}
```

## 📊 查看应用状态

应用启动后：
- **状态栏右侧**会显示数据库连接状态
  - 🟢 绿色圆点 = 已连接
  - 🔴 红色圆点 = 未连接（当前状态）

## 🚀 快速启动命令

```bash
# 激活虚拟环境
source venv/bin/activate

# 启动应用
python main.py

# 或使用启动脚本
./start.sh
```

## 📝 日志文件

查看应用日志：
```bash
tail -f logs/app.log
```

## 💡 提示

即使数据库未连接，你也可以：
- 查看应用界面
- 测试 UI 交互
- 查看功能布局

完成数据库配置后，所有功能即可正常使用！
