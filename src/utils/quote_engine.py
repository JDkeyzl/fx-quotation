"""
报价引擎
实现智能报价匹配逻辑（三级匹配）
"""
from typing import Dict, List, Optional, Tuple
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from src.models import Part, SupplierPrice, PartRelation
from src.utils.db_manager import get_db_manager
from src.utils.logger import get_logger
from src.utils.data_processor import DataProcessor

logger = get_logger()


class QuoteEngine:
    """报价引擎"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        self.data_processor = DataProcessor()
    
    def clean_part_number(self, part_number: str) -> str:
        """
        清洗零件编号
        去除空格、横杠、斜杠等特殊字符，并转为大写
        如果编号过长（超过100字符），会截断并记录警告
        
        Args:
            part_number: 原始零件编号
            
        Returns:
            str: 清洗后的零件编号（最多100字符）
        """
        return self.data_processor.clean_part_number(part_number)
    
    def match_part(
        self,
        part_number: str,
        unit: Optional[str] = None,
        session: Optional[Session] = None
    ) -> Tuple[Optional[Dict], str, List[str]]:
        """
        三级匹配逻辑
        
        Level 1: 精确匹配 part_number + unit
        Level 2: 仅匹配 part_number，返回所有可用的 unit
        Level 3: 查询 part_relations 表寻找替代号
        
        Args:
            part_number: 零件编号（已清洗）
            unit: 单位（可选）
            session: 数据库会话（可选）
            
        Returns:
            Tuple[Optional[Dict], str, List[str]]: 
                (匹配的零件信息, 匹配级别, 可用的单位列表)
                如果未匹配到，返回 (None, 'not_found', [])
        """
        use_session = session is not None
        if not use_session:
            session = self.db_manager.get_session()
        
        try:
            # Level 1: 精确匹配 part_number + unit
            if unit:
                part = session.query(Part).filter(
                    Part.part_number == part_number,
                    Part.unit == unit
                ).first()
                
                if part:
                    # 获取最新价格
                    price_info = self._get_latest_price(part.id, session)
                    result = {
                        'id': part.id,
                        'part_number': part.part_number,
                        'name': part.name,
                        'brand': part.brand or '',
                        'unit': part.unit or '',
                        'category': part.category or '',
                        **price_info
                    }
                    logger.debug(f"Level 1 匹配成功: {part_number} + {unit}")
                    return result, 'exact_match', [part.unit] if part.unit else []
            
            # Level 2: 仅匹配 part_number
            parts = session.query(Part).filter(
                Part.part_number == part_number
            ).all()
            
            if parts:
                # 收集所有可用的单位
                available_units = list(set([p.unit for p in parts if p.unit]))
                
                # 如果有多个单位，返回第一个零件的信息和所有单位
                if parts:
                    part = parts[0]
                    price_info = self._get_latest_price(part.id, session)
                    result = {
                        'id': part.id,
                        'part_number': part.part_number,
                        'name': part.name,
                        'brand': part.brand or '',
                        'unit': part.unit or '',
                        'category': part.category or '',
                        **price_info,
                        'available_units': available_units  # 添加可用单位列表
                    }
                    logger.debug(f"Level 2 匹配成功: {part_number}, 可用单位: {available_units}")
                    return result, 'part_number_match', available_units
            
            # Level 3: 查询替代号
            replacement_parts = session.query(Part, PartRelation).join(
                PartRelation,
                PartRelation.replacement_part_id == Part.id
            ).filter(
                PartRelation.original_part_id.in_(
                    session.query(Part.id).filter(Part.part_number == part_number)
                )
            ).all()
            
            if replacement_parts:
                # 找到替代零件
                replacement_part, relation = replacement_parts[0]
                price_info = self._get_latest_price(replacement_part.id, session)
                result = {
                    'id': replacement_part.id,
                    'part_number': replacement_part.part_number,
                    'name': replacement_part.name,
                    'brand': replacement_part.brand or '',
                    'unit': replacement_part.unit or '',
                    'category': replacement_part.category or '',
                    'is_replacement': True,  # 标记为替代零件
                    'original_part_number': part_number,
                    'relation_type': relation.relation_type,
                    **price_info
                }
                logger.debug(f"Level 3 匹配成功: {part_number} -> 替代号 {replacement_part.part_number}")
                return result, 'replacement_match', [replacement_part.unit] if replacement_part.unit else []
            
            # 未找到匹配
            logger.debug(f"未找到匹配: {part_number}")
            return None, 'not_found', []
            
        finally:
            if not use_session:
                session.close()
    
    def _get_latest_price(self, part_id: int, session: Session) -> Dict:
        """
        获取零件的最新价格
        
        Args:
            part_id: 零件ID
            session: 数据库会话
            
        Returns:
            Dict: 价格信息
        """
        latest_price = session.query(SupplierPrice).filter(
            SupplierPrice.part_id == part_id
        ).order_by(SupplierPrice.update_date.desc()).first()
        
        if latest_price:
            return {
                'original_price': float(latest_price.original_price) if latest_price.original_price else 0.0,
                'aftermarket_price': float(latest_price.aftermarket_price) if latest_price.aftermarket_price else 0.0,
                'supplier_name': latest_price.supplier_name,
                'update_date': latest_price.update_date.strftime('%Y-%m-%d') if latest_price.update_date else ''
            }
        else:
            return {
                'original_price': 0.0,
                'aftermarket_price': 0.0,
                'supplier_name': '',
                'update_date': ''
            }
    
    def upsert_supplier_price(
        self,
        part_number: str,
        unit: str,
        brand: Optional[str],
        supplier_name: str,
        original_price: Optional[float] = None,
        aftermarket_price: Optional[float] = None,
        session: Optional[Session] = None
    ) -> SupplierPrice:
        """
        更新或插入供应商价格
        
        真理更新原则：如果 (part_number, unit, brand) 已存在，则插入新记录作为"当前价"
        旧记录通过 update_date 排序取最新
        
        Args:
            part_number: 零件编号（已清洗）
            unit: 单位
            brand: 品牌（可选）
            supplier_name: 供应商名称
            original_price: 配套价
            aftermarket_price: 副厂价
            session: 数据库会话（可选）
            
        Returns:
            SupplierPrice: 新创建的价格记录
        """
        use_session = session is not None
        if not use_session:
            session = self.db_manager.get_session()
        
        try:
            # 查找零件（根据 part_number + unit 作为 SKU）
            part = session.query(Part).filter(
                Part.part_number == part_number,
                Part.unit == unit
            ).first()
            
            if not part:
                # 如果零件不存在，先创建零件
                part = Part(
                    part_number=part_number,
                    name=part_number,  # 默认使用编号作为名称
                    unit=unit,
                    brand=brand
                )
                session.add(part)
                session.flush()
                logger.info(f"创建新零件: {part_number} ({unit})")
            
            # 插入新的价格记录（作为当前价）
            new_price = SupplierPrice(
                part_id=part.id,
                supplier_name=supplier_name,
                original_price=original_price,
                aftermarket_price=aftermarket_price,
                update_date=date.today()
            )
            session.add(new_price)
            session.flush()
            
            logger.info(f"插入新价格记录: {part_number} ({unit}), 供应商: {supplier_name}, 配套价: {original_price}, 副厂价: {aftermarket_price}")
            
            if not use_session:
                session.commit()
            
            return new_price
            
        except Exception as e:
            logger.error(f"upsert_supplier_price 失败: {e}")
            if not use_session:
                session.rollback()
            raise
        finally:
            if not use_session:
                session.close()
