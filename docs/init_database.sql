-- 卡车零件报价管理系统数据库初始化脚本
-- PostgreSQL

-- 创建扩展（如果需要）
-- CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================
-- 1. 零件表 (parts)
-- ============================================
CREATE TABLE IF NOT EXISTS parts (
    id SERIAL PRIMARY KEY,
    part_number VARCHAR(100) NOT NULL,
    name VARCHAR(200) NOT NULL,
    brand VARCHAR(100),
    unit VARCHAR(20),
    category VARCHAR(100),
    description TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    -- 组合唯一约束：SKU 唯一性是 part_number + unit
    CONSTRAINT uk_part_number_unit UNIQUE (part_number, unit)
);

-- 零件表索引（优化查询性能）
-- 复合索引：用于快速查询 part_number + unit（Level 1 精确匹配）
CREATE INDEX IF NOT EXISTS idx_part_number_unit ON parts(part_number, unit);
-- 单独索引：用于快速查询 part_number（Level 2 匹配：仅匹配 part_number）
CREATE INDEX IF NOT EXISTS idx_part_number_only ON parts(part_number);
CREATE INDEX IF NOT EXISTS idx_part_name ON parts(name);
CREATE INDEX IF NOT EXISTS idx_part_brand ON parts(brand);
CREATE INDEX IF NOT EXISTS idx_part_category ON parts(category);
CREATE INDEX IF NOT EXISTS idx_part_name_brand ON parts(name, brand);

-- 添加注释
COMMENT ON TABLE parts IS '零件表';
COMMENT ON COLUMN parts.id IS '主键ID';
COMMENT ON COLUMN parts.part_number IS '商品编号（唯一）';
COMMENT ON COLUMN parts.name IS '名称';
COMMENT ON COLUMN parts.brand IS '品牌';
COMMENT ON COLUMN parts.unit IS '单位';
COMMENT ON COLUMN parts.category IS '分类';
COMMENT ON COLUMN parts.description IS '描述';
COMMENT ON COLUMN parts.created_at IS '创建时间';
COMMENT ON COLUMN parts.updated_at IS '更新时间';

-- ============================================
-- 2. 供应商价格表 (supplier_prices)
-- ============================================
CREATE TABLE IF NOT EXISTS supplier_prices (
    id SERIAL PRIMARY KEY,
    part_id INTEGER NOT NULL,
    supplier_name VARCHAR(200) NOT NULL,
    original_price NUMERIC(12, 2),
    aftermarket_price NUMERIC(12, 2),
    update_date DATE NOT NULL,
    notes VARCHAR(500),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    CONSTRAINT fk_supplier_price_part 
        FOREIGN KEY (part_id) 
        REFERENCES parts(id) 
        ON DELETE CASCADE
);

-- 供应商价格表索引（优化查询性能）
CREATE INDEX IF NOT EXISTS idx_supplier_price_part_id ON supplier_prices(part_id);
CREATE INDEX IF NOT EXISTS idx_supplier_price_supplier ON supplier_prices(supplier_name);
CREATE INDEX IF NOT EXISTS idx_supplier_price_update_date ON supplier_prices(update_date);
CREATE INDEX IF NOT EXISTS idx_supplier_part ON supplier_prices(part_id, supplier_name);
CREATE INDEX IF NOT EXISTS idx_supplier_update_date ON supplier_prices(supplier_name, update_date);
CREATE INDEX IF NOT EXISTS idx_part_supplier ON supplier_prices(part_id, supplier_name, update_date);

-- 添加注释
COMMENT ON TABLE supplier_prices IS '供应商价格表';
COMMENT ON COLUMN supplier_prices.id IS '主键ID';
COMMENT ON COLUMN supplier_prices.part_id IS '零件ID（外键）';
COMMENT ON COLUMN supplier_prices.supplier_name IS '供应商名称';
COMMENT ON COLUMN supplier_prices.original_price IS '配套价';
COMMENT ON COLUMN supplier_prices.aftermarket_price IS '副厂价';
COMMENT ON COLUMN supplier_prices.update_date IS '更新日期';
COMMENT ON COLUMN supplier_prices.notes IS '备注';
COMMENT ON COLUMN supplier_prices.created_at IS '创建时间';
COMMENT ON COLUMN supplier_prices.updated_at IS '更新时间';

-- ============================================
-- 3. 零件关系表 (part_relations)
-- ============================================
CREATE TABLE IF NOT EXISTS part_relations (
    id SERIAL PRIMARY KEY,
    original_part_id INTEGER NOT NULL,
    replacement_part_id INTEGER NOT NULL,
    relation_type VARCHAR(50) NOT NULL,
    notes VARCHAR(500),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    -- 外键约束
    CONSTRAINT fk_relation_original 
        FOREIGN KEY (original_part_id) 
        REFERENCES parts(id) 
        ON DELETE CASCADE,
    CONSTRAINT fk_relation_replacement 
        FOREIGN KEY (replacement_part_id) 
        REFERENCES parts(id) 
        ON DELETE CASCADE,
    
    -- 约束：不能自己替代自己
    CONSTRAINT check_no_self_relation 
        CHECK (original_part_id != replacement_part_id),
    
    -- 唯一约束：同一对零件不能有重复的关系类型
    CONSTRAINT uk_relation_unique 
        UNIQUE (original_part_id, replacement_part_id, relation_type)
);

-- 零件关系表索引（优化查询性能）
CREATE INDEX IF NOT EXISTS idx_relation_original_part ON part_relations(original_part_id);
CREATE INDEX IF NOT EXISTS idx_relation_replacement_part ON part_relations(replacement_part_id);
CREATE INDEX IF NOT EXISTS idx_relation_type ON part_relations(relation_type);
CREATE INDEX IF NOT EXISTS idx_original_part ON part_relations(original_part_id, relation_type);
CREATE INDEX IF NOT EXISTS idx_replacement_part ON part_relations(replacement_part_id, relation_type);

-- 添加注释
COMMENT ON TABLE part_relations IS '零件关系表（替代号逻辑）';
COMMENT ON COLUMN part_relations.id IS '主键ID';
COMMENT ON COLUMN part_relations.original_part_id IS '原始零件ID';
COMMENT ON COLUMN part_relations.replacement_part_id IS '替代零件ID';
COMMENT ON COLUMN part_relations.relation_type IS '关系类型（替代、通用、兼容等）';
COMMENT ON COLUMN part_relations.notes IS '备注';
COMMENT ON COLUMN part_relations.created_at IS '创建时间';
COMMENT ON COLUMN part_relations.updated_at IS '更新时间';

-- ============================================
-- 4. 创建更新时间触发器函数
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为每个表创建更新时间触发器
CREATE TRIGGER update_parts_updated_at 
    BEFORE UPDATE ON parts 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_supplier_prices_updated_at 
    BEFORE UPDATE ON supplier_prices 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_part_relations_updated_at 
    BEFORE UPDATE ON part_relations 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- 5. 性能优化建议
-- ============================================
-- 对于几万级数据量，已创建的索引应该足够
-- 如果数据量继续增长，可以考虑：
-- 1. 对常用查询字段创建复合索引
-- 2. 使用分区表（如果单表数据量超过百万）
-- 3. 定期执行 VACUUM ANALYZE 优化统计信息
