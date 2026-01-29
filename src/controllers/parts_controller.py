"""
零件管理控制器
处理零件相关的业务逻辑
"""
from typing import List, Optional, Dict, Tuple
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_, func

from src.models import Part, SupplierPrice
from src.utils.db_manager import get_db_manager
from src.utils.logger import get_logger

logger = get_logger()


class PartsController:
    """零件控制器"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
    
    def search_parts(
        self,
        keyword: str = "",
        limit: int = 1000,
        offset: int = 0
    ) -> Tuple[List[Dict], int]:
        """
        搜索零件
        
        Args:
            keyword: 搜索关键词（编号或名称）
            limit: 返回数量限制
            offset: 偏移量
            
        Returns:
            Tuple[List[Dict], int]: (零件列表, 总数)
        """
        try:
            logger.info(f"开始搜索零件 - 关键词: '{keyword}', 限制: {limit}, 偏移: {offset}")
            
            with self.db_manager.get_session_context() as session:
                query = session.query(Part)
                
                # 模糊搜索
                if keyword:
                    keyword_pattern = f"%{keyword}%"
                    query = query.filter(
                        or_(
                            Part.part_number.like(keyword_pattern),
                            Part.name.like(keyword_pattern)
                        )
                    )
                
                # 获取总数
                total = query.count()
                logger.info(f"找到 {total} 条匹配记录")
                
                # 分页查询：按商品编号排序，相同编号按单位排序（相同编号的不同单位显示在一起）
                parts = query.order_by(Part.part_number, Part.unit).offset(offset).limit(limit).all()
                
                # 转换为字典列表（包含价格信息）
                result = []
                for part in parts:
                    # 获取最新价格（配套单价和副厂单价）
                    latest_price = session.query(SupplierPrice).filter(
                        SupplierPrice.part_id == part.id
                    ).order_by(SupplierPrice.update_date.desc()).first()
                    
                    original_price = 0
                    aftermarket_price = 0
                    
                    if latest_price:
                        original_price = float(latest_price.original_price) if latest_price.original_price else 0
                        aftermarket_price = float(latest_price.aftermarket_price) if latest_price.aftermarket_price else 0
                    
                    result.append({
                        'id': part.id,
                        'part_number': part.part_number,
                        'name': part.name,
                        'brand': part.brand or '',
                        'unit': part.unit or '',
                        'category': part.category or '',
                        'description': part.description or '',
                        'original_price': original_price,
                        'aftermarket_price': aftermarket_price,
                        'created_at': part.created_at.strftime('%Y-%m-%d %H:%M:%S') if part.created_at else '',
                        'updated_at': part.updated_at.strftime('%Y-%m-%d %H:%M:%S') if part.updated_at else '',
                    })
                
                logger.info(f"✓ 搜索完成 - 返回 {len(result)} 条记录")
                return result, total
                
        except Exception as e:
            logger.error(f"✗ 搜索零件失败: {e}")
            logger.error("详细堆栈:", exc_info=True)
            raise
    
    def get_part_by_number(self, part_number: str, session: Session = None) -> Optional[Part]:
        """
        根据编号获取零件（兼容旧方法，只按编号查找）
        
        Args:
            part_number: 零件编号
            session: 数据库会话（如果提供则使用，否则创建新会话）
            
        Returns:
            Optional[Part]: 零件对象或None
        """
        try:
            if session:
                part = session.query(Part).filter(Part.part_number == part_number).first()
                return part
            else:
                with self.db_manager.get_session_context() as session:
                    part = session.query(Part).filter(Part.part_number == part_number).first()
                    return part
                    
        except Exception as e:
            logger.error(f"获取零件失败: {e}")
            return None
    
    def get_part_by_number_and_unit(self, part_number: str, unit: str, session: Session = None) -> Optional[Part]:
        """
        根据编号和单位获取零件（SKU 唯一性是 part_number + unit）
        
        Args:
            part_number: 零件编号
            unit: 单位
            session: 数据库会话（如果提供则使用，否则创建新会话）
            
        Returns:
            Optional[Part]: 零件对象或None
        """
        try:
            if session:
                part = session.query(Part).filter(
                    Part.part_number == part_number,
                    Part.unit == unit
                ).first()
                return part
            else:
                with self.db_manager.get_session_context() as session:
                    part = session.query(Part).filter(
                        Part.part_number == part_number,
                        Part.unit == unit
                    ).first()
                    return part
                    
        except Exception as e:
            logger.error(f"根据编号获取零件失败: {e}")
            raise
    
    def create_part(
        self,
        part_number: str,
        name: str,
        brand: Optional[str] = None,
        unit: Optional[str] = None,
        category: Optional[str] = None,
        description: Optional[str] = None,
        session: Session = None
    ) -> Part:
        """
        创建零件
        
        Args:
            part_number: 零件编号
            name: 名称
            brand: 品牌
            unit: 单位
            category: 分类
            description: 描述
            session: 数据库会话（如果提供则使用，否则创建新会话）
            
        Returns:
            Part: 创建的零件对象
        """
        try:
            if session:
                part = Part(
                    part_number=part_number,
                    name=name,
                    brand=brand,
                    unit=unit,
                    category=category,
                    description=description
                )
                session.add(part)
                session.flush()
                return part
            else:
                with self.db_manager.get_session_context() as session:
                    part = Part(
                        part_number=part_number,
                        name=name,
                        brand=brand,
                        unit=unit,
                        category=category,
                        description=description
                    )
                    session.add(part)
                    session.flush()
                    return part
                    
        except Exception as e:
            logger.error(f"创建零件失败: {e}")
            raise
    
    def update_part(
        self,
        part: Part,
        name: Optional[str] = None,
        brand: Optional[str] = None,
        unit: Optional[str] = None,
        category: Optional[str] = None,
        description: Optional[str] = None,
        session: Session = None
    ) -> Part:
        """
        更新零件信息
        
        Args:
            part: 零件对象
            name: 名称
            brand: 品牌
            unit: 单位
            category: 分类
            description: 描述
            session: 数据库会话（如果提供则使用，否则创建新会话）
            
        Returns:
            Part: 更新后的零件对象
        """
        try:
            if name is not None:
                part.name = name
            if brand is not None:
                part.brand = brand
            if unit is not None:
                part.unit = unit
            if category is not None:
                part.category = category
            if description is not None:
                part.description = description
            
            if session:
                session.flush()
            else:
                with self.db_manager.get_session_context() as session:
                    session.merge(part)
                    session.flush()
            
            return part
                    
        except Exception as e:
            logger.error(f"更新零件失败: {e}")
            raise
    
    def add_supplier_price(
        self,
        part_id: int,
        supplier_name: str,
        original_price: Optional[float] = None,
        aftermarket_price: Optional[float] = None,
        update_date: Optional[date] = None,
        notes: Optional[str] = None,
        session: Session = None
    ) -> SupplierPrice:
        """
        添加供应商价格
        
        Args:
            part_id: 零件ID
            supplier_name: 供应商名称
            original_price: 配套价
            aftermarket_price: 副厂价
            update_date: 更新日期
            notes: 备注
            session: 数据库会话（如果提供则使用，否则创建新会话）
            
        Returns:
            SupplierPrice: 创建的供应商价格对象
        """
        try:
            if update_date is None:
                update_date = date.today()
            
            if session:
                supplier_price = SupplierPrice(
                    part_id=part_id,
                    supplier_name=supplier_name,
                    original_price=original_price,
                    aftermarket_price=aftermarket_price,
                    update_date=update_date,
                    notes=notes
                )
                session.add(supplier_price)
                session.flush()
                return supplier_price
            else:
                with self.db_manager.get_session_context() as session:
                    supplier_price = SupplierPrice(
                        part_id=part_id,
                        supplier_name=supplier_name,
                        original_price=original_price,
                        aftermarket_price=aftermarket_price,
                        update_date=update_date,
                        notes=notes
                    )
                    session.add(supplier_price)
                    session.flush()
                    return supplier_price
                    
        except Exception as e:
            logger.error(f"添加供应商价格失败: {e}")
            raise
    
    def update_supplier_price(
        self,
        part_id: int,
        supplier_name: str,
        original_price: Optional[float] = None,
        aftermarket_price: Optional[float] = None,
        update_date: Optional[date] = None,
        notes: Optional[str] = None,
        session: Session = None
    ) -> SupplierPrice:
        """
        更新供应商价格（如果不存在则创建）
        
        Args:
            part_id: 零件ID
            supplier_name: 供应商名称
            original_price: 配套价
            aftermarket_price: 副厂价
            update_date: 更新日期
            notes: 备注
            session: 数据库会话（如果提供则使用，否则创建新会话）
            
        Returns:
            SupplierPrice: 更新或创建的供应商价格对象
        """
        try:
            if update_date is None:
                update_date = date.today()
            
            if session:
                # 查找是否已存在
                existing_price = session.query(SupplierPrice).filter(
                    SupplierPrice.part_id == part_id,
                    SupplierPrice.supplier_name == supplier_name
                ).first()
                
                if existing_price:
                    # 更新
                    if original_price is not None:
                        existing_price.original_price = original_price
                    if aftermarket_price is not None:
                        existing_price.aftermarket_price = aftermarket_price
                    existing_price.update_date = update_date
                    if notes is not None:
                        existing_price.notes = notes
                    session.flush()
                    return existing_price
                else:
                    # 创建
                    return self.add_supplier_price(
                        part_id, supplier_name, original_price,
                        aftermarket_price, update_date, notes, session
                    )
            else:
                with self.db_manager.get_session_context() as session:
                    return self.update_supplier_price(
                        part_id, supplier_name, original_price,
                        aftermarket_price, update_date, notes, session
                    )
                    
        except Exception as e:
            logger.error(f"更新供应商价格失败: {e}")
            raise
    
    def export_parts(self, file_path: str) -> bool:
        """
        导出零件数据到 Excel
        
        Args:
            file_path: 输出文件路径
            
        Returns:
            bool: 是否成功
        """
        try:
            parts, _ = self.search_parts(limit=100000)  # 导出所有数据
            
            # 准备导出数据
            export_data = []
            for part in parts:
                export_data.append({
                    '商品编号': part['part_number'],
                    '名称': part['name'],
                    '品牌': part['brand'],
                    '单位': part['unit'],
                    '分类': part['category'],
                    '描述': part['description'],
                })
            
            from src.utils.excel_handler import ExcelHandler
            ExcelHandler.write_excel(export_data, file_path)
            
            logger.info(f"成功导出 {len(export_data)} 条零件数据到 {file_path}")
            return True
                    
        except Exception as e:
            logger.error(f"导出零件数据失败: {e}")
            return False
