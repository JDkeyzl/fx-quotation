"""
供应商价格（SupplierPrices）模型
"""
from sqlalchemy import Column, String, Integer, Numeric, Date, ForeignKey, Index
from sqlalchemy.orm import relationship
from .base import BaseModel


class SupplierPrice(BaseModel):
    """供应商价格表"""
    __tablename__ = 'supplier_prices'
    
    # 外键关联 Parts
    part_id = Column(Integer, ForeignKey('parts.id', ondelete='CASCADE'), nullable=False, index=True, comment='零件ID')
    
    # 供应商信息
    supplier_name = Column(String(200), nullable=False, index=True, comment='供应商名称')
    
    # 价格信息
    original_price = Column(Numeric(12, 2), comment='配套价')
    aftermarket_price = Column(Numeric(12, 2), comment='副厂价')
    
    # 更新日期
    update_date = Column(Date, nullable=False, index=True, comment='更新日期')
    
    # 备注
    notes = Column(String(500), comment='备注')
    
    # 关系
    part = relationship('Part', back_populates='supplier_prices')
    
    # 索引优化
    __table_args__ = (
        Index('idx_supplier_part', 'part_id', 'supplier_name'),
        Index('idx_supplier_update_date', 'supplier_name', 'update_date'),
        Index('idx_part_supplier', 'part_id', 'supplier_name', 'update_date'),
    )
    
    def __repr__(self):
        return f"<SupplierPrice(part_id={self.part_id}, supplier='{self.supplier_name}', original_price={self.original_price})>"
