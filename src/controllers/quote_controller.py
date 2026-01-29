"""
报价控制器
处理智能报价生成的业务逻辑
"""
from typing import List, Dict, Optional, Tuple
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc

from src.models import Part, SupplierPrice, PartRelation
from src.utils.db_manager import get_db_manager
from src.utils.logger import get_logger

logger = get_logger()


class QuoteController:
    """报价控制器"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
    
    def match_part(self, part_number: str, session: Session = None) -> Tuple[Optional[Part], str, Optional[str]]:
        """
        匹配零件
        优先级：精确匹配 -> 替代号匹配
        
        Args:
            part_number: 零件编号（已清洗）
            session: 数据库会话
            
        Returns:
            Tuple[Optional[Part], str, Optional[str]]: (零件对象, 匹配类型, 供应商名称)
            匹配类型: 'exact', 'replacement', 'not_found'
        """
        try:
            if session is None:
                with self.db_manager.get_session_context() as session:
                    return self._match_part_internal(part_number, session)
            else:
                return self._match_part_internal(part_number, session)
        except Exception as e:
            logger.error(f"匹配零件失败: {e}")
            return None, 'not_found', None
    
    def _match_part_internal(self, part_number: str, session: Session) -> Tuple[Optional[Part], str, Optional[str]]:
        """内部匹配逻辑"""
        # A. 精确匹配
        part = session.query(Part).filter(Part.part_number == part_number).first()
        
        if part:
            # 获取最新价格的供应商
            supplier_name = self._get_latest_supplier(part.id, session)
            logger.debug(f"精确匹配成功 - 编号: {part_number}, 零件ID: {part.id}")
            return part, 'exact', supplier_name
        
        # B. 替代号匹配
        # 查找作为替代零件的关联
        replacement_relation = session.query(PartRelation).join(
            Part, PartRelation.replacement_part_id == Part.id
        ).filter(
            Part.part_number == part_number
        ).first()
        
        if replacement_relation:
            # 找到原始零件
            original_part = session.query(Part).filter(
                Part.id == replacement_relation.original_part_id
            ).first()
            
            if original_part:
                supplier_name = self._get_latest_supplier(original_part.id, session)
                return original_part, 'replacement', supplier_name
        
        # 未找到
        return None, 'not_found', None
    
    def _get_latest_supplier(self, part_id: int, session: Session) -> Optional[str]:
        """
        获取最新日期的供应商名称
        
        Args:
            part_id: 零件ID
            session: 数据库会话
            
        Returns:
            Optional[str]: 供应商名称
        """
        supplier_price = session.query(SupplierPrice).filter(
            SupplierPrice.part_id == part_id
        ).order_by(desc(SupplierPrice.update_date)).first()
        
        return supplier_price.supplier_name if supplier_price else None
    
    def get_supplier_prices(self, part_id: int, session: Session = None) -> List[Dict]:
        """
        获取零件的所有供应商价格
        
        Args:
            part_id: 零件ID
            session: 数据库会话
            
        Returns:
            List[Dict]: 供应商价格列表
        """
        try:
            if session is None:
                with self.db_manager.get_session_context() as session:
                    return self._get_supplier_prices_internal(part_id, session)
            else:
                return self._get_supplier_prices_internal(part_id, session)
        except Exception as e:
            logger.error(f"获取供应商价格失败: {e}")
            return []
    
    def _get_supplier_prices_internal(self, part_id: int, session: Session) -> List[Dict]:
        """内部获取供应商价格逻辑"""
        supplier_prices = session.query(SupplierPrice).filter(
            SupplierPrice.part_id == part_id
        ).order_by(desc(SupplierPrice.update_date)).all()
        
        result = []
        for sp in supplier_prices:
            result.append({
                'supplier_name': sp.supplier_name,
                'original_price': float(sp.original_price) if sp.original_price else None,
                'aftermarket_price': float(sp.aftermarket_price) if sp.aftermarket_price else None,
                'update_date': sp.update_date.strftime('%Y-%m-%d') if sp.update_date else '',
            })
        
        return result
    
    def get_price_by_supplier(self, part_id: int, supplier_name: str, session: Session = None) -> Optional[float]:
        """
        根据供应商名称获取价格（优先配套价，其次副厂价）
        
        Args:
            part_id: 零件ID
            supplier_name: 供应商名称
            session: 数据库会话
            
        Returns:
            Optional[float]: 价格
        """
        try:
            if session is None:
                with self.db_manager.get_session_context() as session:
                    return self._get_price_by_supplier_internal(part_id, supplier_name, session)
            else:
                return self._get_price_by_supplier_internal(part_id, supplier_name, session)
        except Exception as e:
            logger.error(f"获取供应商价格失败: {e}")
            return None
    
    def _get_price_by_supplier_internal(self, part_id: int, supplier_name: str, session: Session) -> Optional[float]:
        """内部获取价格逻辑"""
        supplier_price = session.query(SupplierPrice).filter(
            and_(
                SupplierPrice.part_id == part_id,
                SupplierPrice.supplier_name == supplier_name
            )
        ).first()
        
        if supplier_price:
            # 优先使用配套价，如果没有则使用副厂价
            if supplier_price.original_price:
                return float(supplier_price.original_price)
            elif supplier_price.aftermarket_price:
                return float(supplier_price.aftermarket_price)
        
        return None
    
    def search_parts(self, keyword: str, limit: int = 50) -> List[Dict]:
        """
        搜索零件（用于手动补全）
        
        Args:
            keyword: 搜索关键词
            limit: 返回数量限制
            
        Returns:
            List[Dict]: 零件列表
        """
        try:
            with self.db_manager.get_session_context() as session:
                keyword_pattern = f"%{keyword}%"
                parts = session.query(Part).filter(
                    or_(
                        Part.part_number.like(keyword_pattern),
                        Part.name.like(keyword_pattern)
                    )
                ).limit(limit).all()
                
                result = []
                for part in parts:
                    result.append({
                        'id': part.id,
                        'part_number': part.part_number,
                        'name': part.name,
                        'brand': part.brand or '',
                        'category': part.category or '',
                    })
                
                return result
        except Exception as e:
            logger.error(f"搜索零件失败: {e}")
            return []
    
    def calculate_summary(self, data: List[Dict]) -> Dict[str, float]:
        """
        计算汇总信息
        
        Args:
            data: 数据列表（每行包含 quantity, total 等字段）
            
        Returns:
            Dict[str, float]: 汇总信息
        """
        total_items = len(data)
        total_quantity = sum(float(row.get('quantity', 0)) for row in data)
        total_amount = sum(float(row.get('total', 0)) for row in data)
        
        logger.info(f"计算总价汇总 - 总项数: {total_items}, 商品总数: {total_quantity:.2f}, 总金额: ¥{total_amount:.2f}")
        
        return {
            'total_items': total_items,
            'total_quantity': total_quantity,
            'total_amount': total_amount
        }
