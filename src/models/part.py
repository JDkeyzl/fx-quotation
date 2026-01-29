"""
零件（Parts）模型
"""
from sqlalchemy import Column, String, Index, Text
from sqlalchemy.orm import relationship
from .base import BaseModel


class Part(BaseModel):
    """零件表"""
    __tablename__ = 'parts'
    
    # 商品编号（与 unit 组合唯一）
    part_number = Column(String(100), nullable=False, index=True, comment='商品编号')
    
    # 基本信息
    name = Column(String(200), nullable=False, index=True, comment='名称')
    brand = Column(String(100), index=True, comment='品牌')
    unit = Column(String(20), comment='单位')
    category = Column(String(100), index=True, comment='分类')
    
    # 描述信息（可选）
    description = Column(Text, comment='描述')
    
    # 关系
    supplier_prices = relationship(
        'SupplierPrice',
        back_populates='part',
        cascade='all, delete-orphan',
        lazy='dynamic'
    )
    
    # 作为原始零件的替代关系
    original_relations = relationship(
        'PartRelation',
        foreign_keys='PartRelation.original_part_id',
        back_populates='original_part',
        cascade='all, delete-orphan'
    )
    
    # 作为替代零件的替代关系
    replacement_relations = relationship(
        'PartRelation',
        foreign_keys='PartRelation.replacement_part_id',
        back_populates='replacement_part',
        cascade='all, delete-orphan'
    )
    
    # 复合索引和唯一约束：SKU 唯一性是 part_number + unit
    __table_args__ = (
        # 组合唯一约束：part_number + unit 必须唯一（SKU 唯一性）
        Index('uk_part_number_unit', 'part_number', 'unit', unique=True),
        # 单独索引：用于快速查询 part_number（Level 2 匹配）
        Index('idx_part_number_only', 'part_number'),
        # 复合索引：用于快速查询 part_number + unit（Level 1 匹配）
        Index('idx_part_number_unit', 'part_number', 'unit'),
        Index('idx_part_name_brand', 'name', 'brand'),
        Index('idx_part_category', 'category'),
    )
    
    def __repr__(self):
        return f"<Part(part_number='{self.part_number}', name='{self.name}', brand='{self.brand}')>"
