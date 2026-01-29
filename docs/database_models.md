# 数据库模型设计文档

## 概述

本系统采用 PostgreSQL 数据库，使用 SQLAlchemy ORM 框架。数据模型设计支持多供应商报价和零件替代号功能。

## 数据模型

### 1. Parts（零件表）

存储零件的基本信息。

**字段：**
- `id` (Integer, Primary Key) - 主键ID
- `part_number` (String(100), Unique, Indexed) - **商品编号（唯一索引）**
- `name` (String(200), Indexed) - 名称
- `brand` (String(100), Indexed) - 品牌
- `unit` (String(20)) - 单位
- `category` (String(100), Indexed) - 分类
- `description` (Text) - 描述
- `created_at` (DateTime) - 创建时间
- `updated_at` (DateTime) - 更新时间

**索引：**
- `idx_part_number` - 商品编号唯一索引（性能优化）
- `idx_part_name` - 名称索引
- `idx_part_brand` - 品牌索引
- `idx_part_category` - 分类索引
- `idx_part_name_brand` - 名称+品牌复合索引

### 2. SupplierPrices（供应商价格表）

存储每个零件对应的多个供应商报价信息。

**字段：**
- `id` (Integer, Primary Key) - 主键ID
- `part_id` (Integer, Foreign Key → Parts.id) - 零件ID（外键，级联删除）
- `supplier_name` (String(200), Indexed) - 供应商名称
- `original_price` (Numeric(12, 2)) - 配套价
- `aftermarket_price` (Numeric(12, 2)) - 副厂价
- `update_date` (Date, Indexed) - 更新日期
- `notes` (String(500)) - 备注
- `created_at` (DateTime) - 创建时间
- `updated_at` (DateTime) - 更新时间

**索引：**
- `idx_supplier_price_part_id` - 零件ID索引
- `idx_supplier_price_supplier` - 供应商名称索引
- `idx_supplier_price_update_date` - 更新日期索引
- `idx_supplier_part` - 零件ID+供应商名称复合索引
- `idx_supplier_update_date` - 供应商+更新日期复合索引
- `idx_part_supplier` - 零件ID+供应商+更新日期复合索引

**关系：**
- 一个 Part 可以对应多个 SupplierPrice（一对多）

### 3. PartRelations（零件关系表）

实现"替代号"逻辑，支持零件之间的替代、通用、兼容等关系。

**字段：**
- `id` (Integer, Primary Key) - 主键ID
- `original_part_id` (Integer, Foreign Key → Parts.id) - 原始零件ID
- `replacement_part_id` (Integer, Foreign Key → Parts.id) - 替代零件ID
- `relation_type` (String(50), Indexed) - 关系类型（替代、通用、兼容等）
- `notes` (String(500)) - 备注
- `created_at` (DateTime) - 创建时间
- `updated_at` (DateTime) - 更新时间

**约束：**
- `check_no_self_relation` - 确保不能自己替代自己
- `uk_relation_unique` - 唯一约束：同一对零件不能有重复的关系类型

**索引：**
- `idx_relation_original_part` - 原始零件ID索引
- `idx_relation_replacement_part` - 替代零件ID索引
- `idx_relation_type` - 关系类型索引
- `idx_original_part` - 原始零件ID+关系类型复合索引
- `idx_replacement_part` - 替代零件ID+关系类型复合索引

**关系：**
- 一个 Part 可以作为原始零件有多个替代关系
- 一个 Part 可以作为替代零件被多个原始零件引用

## 性能优化

### 索引策略

1. **商品编号唯一索引**：`part_number` 字段设置了唯一索引，确保快速查找和唯一性约束
2. **常用查询字段索引**：为名称、品牌、分类等常用查询字段创建了索引
3. **复合索引**：为常见的多字段查询创建了复合索引，如 `(name, brand)`、`(part_id, supplier_name)`
4. **外键索引**：所有外键字段都自动创建了索引

### 数据量支持

设计支持几万级数据量，通过以下方式优化：

1. **合理的索引设计**：避免过度索引，只对常用查询字段建立索引
2. **外键级联删除**：使用 CASCADE 删除策略，保证数据一致性
3. **连接池配置**：在 `settings.json` 中配置了连接池参数

## 使用示例

### 初始化数据库

```bash
# 使用 SQLAlchemy 模型创建表（推荐）
python init_db.py

# 或使用 SQL 脚本创建表
python init_db.py --sql
```

### Python 代码示例

```python
from src.utils.db_manager import get_db_manager
from src.models import Part, SupplierPrice, PartRelation
from datetime import date

# 获取数据库管理器
db_manager = get_db_manager()
db_manager.initialize()

# 使用上下文管理器（推荐）
with db_manager.get_session_context() as session:
    # 创建零件
    part = Part(
        part_number="P001",
        name="刹车片",
        brand="品牌A",
        unit="片",
        category="制动系统"
    )
    session.add(part)
    session.flush()  # 获取 part.id
    
    # 添加供应商价格
    supplier_price = SupplierPrice(
        part_id=part.id,
        supplier_name="供应商1",
        original_price=100.00,
        aftermarket_price=80.00,
        update_date=date.today()
    )
    session.add(supplier_price)
    
    # 添加替代关系
    replacement_part = Part(
        part_number="P002",
        name="刹车片（替代）",
        brand="品牌B",
        unit="片",
        category="制动系统"
    )
    session.add(replacement_part)
    session.flush()
    
    relation = PartRelation(
        original_part_id=part.id,
        replacement_part_id=replacement_part.id,
        relation_type="替代"
    )
    session.add(relation)
```

## 数据库初始化

系统提供了两种初始化方式：

1. **SQLAlchemy 模型方式**（推荐）：自动根据模型定义创建表结构
2. **SQL 脚本方式**：执行 `docs/init_database.sql` 脚本

两种方式都会创建相同的表结构和索引。
