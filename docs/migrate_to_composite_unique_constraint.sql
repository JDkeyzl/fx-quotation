-- 数据库迁移脚本：将 part_number 唯一约束改为 (part_number, unit) 组合唯一约束
-- 执行前请先备份数据库！

-- ============================================
-- 步骤1：检查现有数据是否有冲突
-- ============================================
-- 执行以下查询，检查是否有重复的 (part_number, unit) 组合
-- 如果有结果，需要先处理这些冲突数据
SELECT 
    part_number, 
    unit, 
    COUNT(*) as count,
    STRING_AGG(id::text, ', ') as ids
FROM parts 
GROUP BY part_number, unit 
HAVING COUNT(*) > 1;

-- 如果上述查询有结果，需要先处理冲突：
-- 方案A：删除重复记录（保留最新的）
-- DELETE FROM parts 
-- WHERE id NOT IN (
--     SELECT MAX(id) 
--     FROM parts 
--     GROUP BY part_number, unit
-- );

-- 方案B：为重复记录添加后缀区分（例如：unit + '_1', unit + '_2'）
-- 根据实际情况选择处理方式

-- ============================================
-- 步骤2：删除旧约束和索引
-- ============================================
-- 删除旧的唯一约束
ALTER TABLE parts DROP CONSTRAINT IF EXISTS uk_part_number;

-- 删除旧的唯一索引（如果存在）
DROP INDEX IF EXISTS idx_part_number;

-- ============================================
-- 步骤3：添加新的组合唯一约束
-- ============================================
-- 添加新的组合唯一约束
ALTER TABLE parts 
ADD CONSTRAINT uk_part_number_unit UNIQUE (part_number, unit);

-- ============================================
-- 步骤4：创建新的复合索引（优化查询性能）
-- ============================================
-- 创建复合索引（用于快速查询 part_number + unit）
CREATE INDEX IF NOT EXISTS idx_part_number_unit ON parts(part_number, unit);

-- 保留单独的 part_number 索引（用于 Level 2 匹配：仅匹配 part_number）
CREATE INDEX IF NOT EXISTS idx_part_number_only ON parts(part_number);

-- ============================================
-- 步骤5：验证约束
-- ============================================
-- 验证约束是否创建成功
SELECT 
    conname as constraint_name,
    contype as constraint_type,
    pg_get_constraintdef(oid) as constraint_definition
FROM pg_constraint
WHERE conrelid = 'parts'::regclass
AND contype = 'u';  -- 'u' 表示唯一约束

-- 验证索引是否创建成功
SELECT 
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename = 'parts'
AND indexname LIKE '%part_number%';

-- ============================================
-- 完成！
-- ============================================
-- 迁移完成后，请：
-- 1. 重启应用程序
-- 2. 测试导入功能
-- 3. 测试查询功能
-- 4. 验证同一 part_number 可以有不同的 unit
