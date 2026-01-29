# QuoteEngine 和 MappingStore 模块开发完成

## ✅ 已完成的功能

### 1. 列映射记忆系统 (MappingStore)
- ✅ 创建了 `src/utils/mapping_store.py`
- ✅ 实现了 `config/column_mappings.json` 配置文件
- ✅ 自动保存用户手动选择的列映射
- ✅ 下次导入时自动识别已保存的列名

### 2. 报价引擎 (QuoteEngine)
- ✅ 创建了 `src/utils/quote_engine.py`
- ✅ 实现了零件编号清洗功能（去空格、特殊字符、转大写）
- ✅ 实现了三级匹配逻辑：
  - Level 1: 精确匹配 part_number + unit
  - Level 2: 仅匹配 part_number，返回所有可用单位
  - Level 3: 查询 part_relations 表寻找替代号
- ✅ 实现了 `upsert_supplier_price` 函数（真理更新原则）

### 3. UI 改进
- ✅ 添加了右侧日志面板（实时显示操作日志）
- ✅ 添加了"核准入库"按钮
- ✅ 修改了汇总计算逻辑（实时计算）
- ✅ 使用 QSplitter 实现左右分栏布局

### 4. 数据处理器集成
- ✅ 修改了 `DataProcessor` 以使用 `MappingStore`
- ✅ 列映射对话框保存用户选择到记忆系统

## 📝 使用说明

### 列映射记忆
1. 首次导入 Excel 时，如果自动识别失败，会弹出列映射对话框
2. 用户手动选择列映射后，系统会自动保存到 `config/column_mappings.json`
3. 下次导入相同列名的 Excel 时，系统会自动识别

### 三级匹配
1. **Level 1 (精确匹配)**: 如果 part_number + unit 完全匹配，直接使用
2. **Level 2 (编号匹配)**: 如果只有 part_number 匹配，显示所有可用单位供选择
3. **Level 3 (替代号匹配)**: 如果前两级都失败，查询替代号关系

### 核准入库
1. 在表格中选择要核准的行（可以多选）
2. 点击"核准入库"按钮
3. 系统会将价格更新到数据库（使用 upsert_supplier_price）
4. 操作日志会显示在右侧面板

## 🔧 技术细节

### SKU 唯一性
- 在代码逻辑层，将 `part_number + unit` 视为一个独立 SKU
- `upsert_supplier_price` 函数根据 (part_number, unit, brand) 判断是否存在

### 真理更新原则
- 新价格记录总是作为"当前价"插入
- 旧记录通过 `update_date` 排序取最新
- 历史价格记录保留在数据库中

### 异步处理
- Excel 读取使用异步任务（QThread）
- 匹配过程在后台执行，不阻塞 UI

## 📋 待优化项

1. 单位选择对话框（当 Level 2 匹配有多个单位时）
2. 批量核准功能优化
3. 日志面板的过滤和搜索功能
4. 匹配性能优化（大量数据时）
