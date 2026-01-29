# 数据库唯一约束方案分析

## 需求
支持同一零件编号（part_number）可以有不同的单位（unit），即 SKU 唯一性 = part_number + unit

## 方案对比

### 方案1：组合唯一约束 (part_number, unit) ⭐ 推荐

**实现方式：**
- 删除现有的 `CONSTRAINT uk_part_number UNIQUE (part_number)`
- 添加新的 `CONSTRAINT uk_part_number_unit UNIQUE (part_number, unit)`
- 修改 SQLAlchemy 模型，将唯一约束改为组合约束

**优点：**
1. ✅ **符合数据库设计规范**：使用组合唯一约束是标准做法
2. ✅ **数据清晰**：part_number 和 unit 分离，语义明确
3. ✅ **查询灵活**：
   - 可以查询某个 part_number 的所有单位：`WHERE part_number = 'XXX'`
   - 可以精确查询某个 SKU：`WHERE part_number = 'XXX' AND unit = '件'`
4. ✅ **索引优化**：可以创建 (part_number, unit) 的复合索引，查询性能好
5. ✅ **业务逻辑清晰**：SKU = part_number + unit，符合业务需求
6. ✅ **易于维护**：单位可以独立更新，不影响编号
7. ✅ **扩展性好**：如果以后需要添加其他字段到唯一约束，容易扩展

**缺点：**
1. ❌ **需要修改数据库结构**：需要执行 ALTER TABLE 操作
2. ❌ **需要迁移现有数据**：如果有现有数据，需要确保没有冲突
3. ❌ **需要更新代码**：修改模型定义和查询逻辑

**迁移步骤：**
```sql
-- 1. 检查是否有重复的 (part_number, unit) 组合
SELECT part_number, unit, COUNT(*) 
FROM parts 
GROUP BY part_number, unit 
HAVING COUNT(*) > 1;

-- 2. 删除旧约束
ALTER TABLE parts DROP CONSTRAINT IF EXISTS uk_part_number;
ALTER TABLE parts DROP INDEX IF EXISTS idx_part_number;

-- 3. 添加新约束
ALTER TABLE parts ADD CONSTRAINT uk_part_number_unit UNIQUE (part_number, unit);

-- 4. 创建新的复合索引
CREATE INDEX idx_part_number_unit ON parts(part_number, unit);
```

---

### 方案2：把 unit 加到编码中

**实现方式：**
- 在导入时，将 unit 拼接到 part_number 中
- 例如：`part_number = "ABC123" + "_" + "件"` → `"ABC123_件"`
- 保持数据库约束不变（part_number 唯一）

**优点：**
1. ✅ **不需要修改数据库结构**：兼容现有数据库
2. ✅ **实现简单**：只需要在代码层面处理
3. ✅ **无需数据迁移**：现有数据不受影响

**缺点：**
1. ❌ **数据不清晰**：part_number 字段混合了编号和单位信息
2. ❌ **查询困难**：
   - 无法单独查询某个 part_number 的所有单位
   - 需要字符串操作来分离编号和单位
3. ❌ **不符合数据库设计规范**：违反了数据规范化原则
4. ❌ **维护困难**：
   - 如果单位改变，需要修改 part_number，可能影响历史数据
   - 搜索和匹配逻辑复杂
5. ❌ **扩展性差**：如果以后需要添加其他维度，无法扩展
6. ❌ **数据冗余**：单位信息重复存储（在 part_number 和 unit 字段中）
7. ❌ **影响现有功能**：
   - 搜索功能需要修改（用户输入 "ABC123" 需要匹配 "ABC123_件"）
   - 报价匹配逻辑需要修改
   - 所有使用 part_number 的地方都需要处理拼接逻辑

**实现示例：**
```python
# 导入时
part_number_with_unit = f"{part_number}_{unit}"  # "ABC123_件"
# 存储到数据库
part.part_number = part_number_with_unit
part.unit = unit  # 仍然存储，但可能冗余

# 查询时
# 用户输入 "ABC123"，需要查询 "ABC123_件", "ABC123_个" 等
# 需要 LIKE 查询或正则表达式
```

---

## 推荐方案：方案1（组合唯一约束）

### 理由：
1. **长期维护性更好**：符合数据库设计规范，代码更清晰
2. **查询性能更好**：可以使用复合索引，查询效率高
3. **业务逻辑更清晰**：SKU = part_number + unit，语义明确
4. **扩展性更好**：如果以后需要添加其他字段到唯一约束，容易扩展
5. **数据完整性更好**：单位可以独立更新，不影响编号

### 风险评估：
- **数据迁移风险**：低（只需要执行 SQL 语句）
- **代码修改风险**：低（主要是模型定义，查询逻辑已经支持）
- **业务影响**：无（功能不受影响，只是支持更多场景）

### 实施建议：
1. 先备份数据库
2. 检查现有数据是否有冲突
3. 执行数据库结构修改
4. 更新 SQLAlchemy 模型定义
5. 测试导入和查询功能

---

## 总结

| 对比项 | 方案1：组合唯一约束 | 方案2：编码拼接 |
|--------|-------------------|----------------|
| 数据库设计规范 | ✅ 符合 | ❌ 不符合 |
| 数据清晰度 | ✅ 清晰 | ❌ 不清晰 |
| 查询灵活性 | ✅ 灵活 | ❌ 困难 |
| 维护成本 | ✅ 低 | ❌ 高 |
| 扩展性 | ✅ 好 | ❌ 差 |
| 实施难度 | ⚠️ 中等 | ✅ 简单 |
| 长期成本 | ✅ 低 | ❌ 高 |

**结论：强烈推荐方案1（组合唯一约束）**
