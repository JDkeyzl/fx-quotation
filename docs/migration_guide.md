# 数据库迁移指南：组合唯一约束

## 概述
将 `parts` 表的唯一约束从 `part_number` 改为 `(part_number, unit)` 组合唯一约束，以支持同一零件编号可以有不同的单位。

## 迁移步骤

### 1. 备份数据库
```bash
# 使用 pg_dump 备份数据库（根据你的数据库配置调整）
pg_dump -U your_username -d your_database > backup_before_migration.sql
```

### 2. 检查现有数据冲突
在 PostgreSQL 客户端执行：
```sql
-- 检查是否有重复的 (part_number, unit) 组合
SELECT 
    part_number, 
    unit, 
    COUNT(*) as count,
    STRING_AGG(id::text, ', ') as ids
FROM parts 
GROUP BY part_number, unit 
HAVING COUNT(*) > 1;
```

**如果有结果**，需要先处理冲突：
- 如果只是测试数据，可以清空数据库
- 如果有重要数据，需要决定保留哪些记录

### 3. 执行迁移脚本
在 PostgreSQL 客户端执行迁移脚本：
```bash
psql -U your_username -d your_database -f docs/migrate_to_composite_unique_constraint.sql
```

或者直接在 PostgreSQL 客户端中执行 `docs/migrate_to_composite_unique_constraint.sql` 文件中的 SQL 语句。

### 4. 验证迁移结果
```sql
-- 验证约束是否创建成功
SELECT 
    conname as constraint_name,
    contype as constraint_type,
    pg_get_constraintdef(oid) as constraint_definition
FROM pg_constraint
WHERE conrelid = 'parts'::regclass
AND contype = 'u';

-- 应该看到：uk_part_number_unit UNIQUE (part_number, unit)

-- 验证索引是否创建成功
SELECT 
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename = 'parts'
AND indexname LIKE '%part_number%';

-- 应该看到：
-- idx_part_number_unit
-- idx_part_number_only
```

### 5. 重启应用程序
```bash
# 停止应用
pkill -f "python main.py"

# 启动应用
./start.sh
```

### 6. 测试验证
1. **测试导入功能**：
   - 导入包含同一 `part_number` 但不同 `unit` 的 Excel 文件
   - 验证可以成功创建多条记录

2. **测试查询功能**：
   - 在"基础库管理"中搜索零件编号
   - 验证可以显示同一编号的不同单位

3. **测试报价匹配**：
   - 在"智能报价生成"中导入采购单
   - 验证 Level 1 和 Level 2 匹配逻辑正常工作

## 回滚方案（如果需要）

如果迁移出现问题，可以回滚：

```sql
-- 1. 删除新约束
ALTER TABLE parts DROP CONSTRAINT IF EXISTS uk_part_number_unit;

-- 2. 删除新索引
DROP INDEX IF EXISTS idx_part_number_unit;
DROP INDEX IF EXISTS idx_part_number_only;

-- 3. 恢复旧约束
ALTER TABLE parts ADD CONSTRAINT uk_part_number UNIQUE (part_number);

-- 4. 恢复旧索引
CREATE INDEX IF NOT EXISTS idx_part_number ON parts(part_number);
```

然后从备份恢复数据：
```bash
psql -U your_username -d your_database < backup_before_migration.sql
```

## 注意事项

1. **数据完整性**：迁移前确保没有重复的 `(part_number, unit)` 组合
2. **应用兼容性**：代码已经更新，支持新的约束结构
3. **性能影响**：新的复合索引应该能提供更好的查询性能
4. **业务逻辑**：现在可以正确支持同一编号不同单位的场景

## 常见问题

**Q: 如果迁移时出现约束冲突怎么办？**
A: 需要先处理冲突数据。可以删除重复记录，或者为重复记录添加后缀区分。

**Q: 迁移后现有数据会受影响吗？**
A: 不会。现有数据保持不变，只是约束规则改变了。

**Q: 如果单位字段为空怎么办？**
A: 系统会将空单位设置为"默认"，所以 `(part_number, '默认')` 是一个有效的组合。
