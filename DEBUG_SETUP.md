# 调试环境设置完成

## ✅ 已完成的改进

### 1. UI 启动优化（Mac 支持）

**位置**: `main.py`

**改进内容**:
- ✅ 添加 macOS 特定设置，确保窗口显示在前台
- ✅ 使用 `window.raise_()` 和 `window.activateWindow()` 确保窗口可见
- ✅ 添加启动日志，记录关键步骤

**关键代码**:
```python
# macOS 特定设置
if sys.platform == 'darwin':
    app.setQuitOnLastWindowClosed(True)
    
window.show()
window.raise_()  # 将窗口提升到最前面
window.activateWindow()  # 激活窗口
```

### 2. 实时 Log 输出

**位置**: `src/utils/logger.py`

**改进内容**:
- ✅ 日志同时输出到终端（Console）和文件（app.log）
- ✅ 控制台显示 DEBUG 级别及以上
- ✅ 文件记录所有日志（带轮转）
- ✅ 使用标准 Python logging 模块

**日志格式**:
```
2026-01-23 11:30:01,058 - TruckPartsQuotation - INFO - 消息内容
```

### 3. 关键节点日志记录

已在以下关键节点添加 `logger.info()` 记录：

#### 应用启动
- ✅ 应用程序启动
- ✅ QApplication 创建
- ✅ 主窗口创建和显示

#### 数据库操作
- ✅ 数据库连接开始
- ✅ 数据库连接成功/失败
- ✅ 数据库状态检查

#### Excel 导入
- ✅ Excel 导入任务开始
- ✅ Excel 文件读取成功
- ✅ 处理进度（每100条记录）
- ✅ 导入完成统计

#### 零件匹配
- ✅ 匹配任务开始
- ✅ 匹配进度（每50行）
- ✅ 匹配统计（成功/未找到数量）

#### 价格计算
- ✅ 总价汇总计算

### 4. 错误捕获和提示

**位置**: `main.py` - `init_database()`

**改进内容**:
- ✅ 数据库连接失败时弹出 QMessageBox
- ✅ 终端打印详细堆栈信息
- ✅ 错误信息包含解决建议

**错误处理流程**:
1. 捕获异常
2. 记录详细日志（包含堆栈）
3. 在终端打印堆栈（`traceback.print_exc()`）
4. 弹出用户友好的错误对话框
5. 更新状态栏显示

## 📊 日志输出位置

### 终端输出
- 实时显示在运行应用的终端窗口
- 包含所有 INFO、WARNING、ERROR 级别日志

### 文件输出
- 位置: `logs/app.log`
- 包含所有级别的日志（DEBUG、INFO、WARNING、ERROR）
- 自动轮转（最大 10MB，保留 5 个备份）

## 🔍 查看日志

### 实时查看终端日志
直接运行应用即可在终端看到日志输出。

### 查看文件日志
```bash
# 查看最新日志
tail -f logs/app.log

# 查看最后 100 行
tail -n 100 logs/app.log

# 搜索错误
grep ERROR logs/app.log
```

## 🚀 启动应用

```bash
source venv/bin/activate
python main.py
```

启动后你会看到：
1. **终端输出**: 详细的启动日志
2. **窗口显示**: 应用界面（Mac 上确保显示在前台）
3. **状态栏**: 数据库连接状态

## 📝 日志示例

### 正常启动
```
============================================================
卡车零件报价管理系统 - 启动中...
============================================================
2026-01-23 11:30:01,058 - TruckPartsQuotation - INFO - QApplication 创建成功
2026-01-23 11:30:01,059 - TruckPartsQuotation - INFO - 正在创建主窗口...
2026-01-23 11:30:01,100 - TruckPartsQuotation - INFO - 主窗口初始化完成
2026-01-23 11:30:01,101 - TruckPartsQuotation - INFO - 主窗口已显示
2026-01-23 11:30:01,102 - TruckPartsQuotation - INFO - 开始初始化数据库连接...
2026-01-23 11:30:01,103 - TruckPartsQuotation - INFO - 加载数据库配置: ...
```

### 数据库连接失败
```
2026-01-23 11:30:01,139 - TruckPartsQuotation - ERROR - ============================================================
2026-01-23 11:30:01,139 - TruckPartsQuotation - ERROR - 数据库连接失败！
2026-01-23 11:30:01,139 - TruckPartsQuotation - ERROR - ============================================================
2026-01-23 11:30:01,139 - TruckPartsQuotation - ERROR - 错误类型: OperationalError
2026-01-23 11:30:01,139 - TruckPartsQuotation - ERROR - 错误信息: connection to server at "localhost"...
2026-01-23 11:30:01,139 - TruckPartsQuotation - ERROR - 详细堆栈:
Traceback (most recent call last):
  ...
```

同时会弹出错误对话框提示用户。

## ✅ 验证清单

- [x] UI 在 Mac 上正常显示（不会被隐藏）
- [x] 日志同时输出到终端和文件
- [x] 关键节点都有日志记录
- [x] 数据库错误有友好提示和详细堆栈
- [x] 应用不会因错误而闪退

现在可以开始调试了！
