"""
零件关系（PartRelations）模型
实现"替代号"逻辑
"""
from sqlalchemy import Column, Integer, String, ForeignKey, Index, CheckConstraint
from sqlalchemy.orm import relationship
from .base import BaseModel


class PartRelation(BaseModel):
    """零件关系表"""
    __tablename__ = 'part_relations'
    
    # 原始零件ID
    original_part_id = Column(
        Integer,
        ForeignKey('parts.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='原始零件ID'
    )
    
    # 替代零件ID
    replacement_part_id = Column(
        Integer,
        ForeignKey('parts.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='替代零件ID'
    )
    
    # 关系类型：替代、通用、兼容等
    relation_type = Column(
        String(50),
        nullable=False,
        index=True,
        comment='关系类型（替代、通用、兼容等）'
    )
    
    # 备注
    notes = Column(String(500), comment='备注')
    
    # 关系
    original_part = relationship(
        'Part',
        foreign_keys=[original_part_id],
        back_populates='original_relations'
    )
    
    replacement_part = relationship(
        'Part',
        foreign_keys=[replacement_part_id],
        back_populates='replacement_relations'
    )
    
    # 索引和约束
    __table_args__ = (
        # 确保不能自己替代自己
        CheckConstraint('original_part_id != replacement_part_id', name='check_no_self_relation'),
        # 唯一约束：同一对零件不能有重复的关系类型
        Index('idx_unique_relation', 'original_part_id', 'replacement_part_id', 'relation_type', unique=True),
        # 查询优化索引
        Index('idx_original_part', 'original_part_id', 'relation_type'),
        Index('idx_replacement_part', 'replacement_part_id', 'relation_type'),
    )
    
    def __repr__(self):
        return f"<PartRelation(original={self.original_part_id}, replacement={self.replacement_part_id}, type='{self.relation_type}')>"
