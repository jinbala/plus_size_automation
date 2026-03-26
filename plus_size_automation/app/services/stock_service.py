"""
库存服务模块 - 实现出货库存扣减和记录生成

功能包括：
- 事务性库存扣减（要么全部成功，要么全部回滚）
- 出货记录自动生成
- SKU库存自动更新
- 库存状态跟踪

确保数据一致性，防止部分扣减导致的数据错乱
"""

from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
import logging
from datetime import datetime

from app.models.shipment import Shipment
from app.models.sku import SKU

# 配置日志
logger = logging.getLogger(__name__)

def generate_shipment_code() -> str:
    """
    生成出货编号
    
    格式：SHIP-YYYYMMDD-0001
    
    Returns:
        str: 出货编号
    """
    today = datetime.utcnow().strftime('%Y%m%d')
    # 注意：在实际应用中，这里应该查询数据库获取当日最大序号
    # 为简化演示，使用固定格式，实际实现需要加锁或使用序列
    return f"SHIP-{today}-0001"

def process_shipment(
    db: Session,
    validated_records: List[Dict[str, Any]],
    report_user: str
) -> Dict[str, Any]:
    """
    处理出货请求 - 执行库存扣减和记录生成
    
    Args:
        db (Session): 数据库会话（必须在事务中调用）
        validated_records (List[Dict[str, Any]]): 校验通过的记录列表
        report_user (str): 上报人昵称
        
    Returns:
        Dict[str, Any]: 处理结果
            - success (bool): 是否成功
            - message (str): 结果消息
            - shipment_ids (List[int]): 生成的出货记录ID列表
            - total_price (float): 总金额
    """
    try:
        shipment_ids = []
        total_price = 0
        
        # 遍历所有校验通过的记录
        for record in validated_records:
            # 获取SKU对象（再次确认，防止并发问题）
            sku = db.query(SKU).filter(SKU.sku_id == record['sku_id']).first()
            if not sku or sku.current_stock < record['quantity']:
                raise ValueError(f"库存不足或SKU不存在: {record['sku_code']}")
            
            # 执行库存扣减
            sku.current_stock -= record['quantity']
            sku.update_time = datetime.utcnow()
            
            # 生成出货记录
            shipment_code = generate_shipment_code()
            shipment = Shipment(
                ship_code=shipment_code,
                report_user=report_user,
                model=record['model'],
                color=record['color'],
                size=record['size'],
                ship_num=record['quantity'],
                unit_price=record['unit_price'],
                total_price=record['total_price'],
                stock_status="扣减成功",
                bill_status="待生成账单",
                ship_time=datetime.utcnow(),
                remark=""
            )
            
            db.add(shipment)
            db.flush()  # 获取ship_id但不提交事务
            shipment_ids.append(shipment.ship_id)
            total_price += record['total_price']
        
        # 如果所有操作都成功，事务将在外部提交
        logger.info(f"出货处理成功: 用户 {report_user}, {len(validated_records)} 条记录, 总金额 {total_price:.2f} 元")
        return {
            "success": True,
            "message": f"库存扣减成功！共处理 {len(validated_records)} 条记录",
            "shipment_ids": shipment_ids,
            "total_price": total_price
        }
        
    except ValueError as e:
        logger.error(f"出货处理业务错误: {str(e)}")
        raise  # 重新抛出，让外部回滚事务
    except SQLAlchemyError as e:
        logger.error(f"出货处理数据库错误: {str(e)}")
        raise  # 重新抛出，让外部回滚事务
    except Exception as e:
        logger.error(f"出货处理未知错误: {str(e)}")
        raise  # 重新抛出，让外部回滚事务

def rollback_shipment_on_failure(
    db: Session,
    original_skus: Dict[int, int]
) -> None:
    """
    出货失败时回滚库存（备用方案）
    
    注意：由于我们使用数据库事务，正常情况下不需要手动回滚
    这个函数仅作为额外的安全保障
    
    Args:
        db (Session): 数据库会话
        original_skus (Dict[int, int]): 原始库存状态 {sku_id: original_stock}
    """
    try:
        for sku_id, original_stock in original_skus.items():
            sku = db.query(SKU).filter(SKU.sku_id == sku_id).first()
            if sku:
                sku.current_stock = original_stock
                sku.update_time = datetime.utcnow()
        db.commit()
        logger.info("出货失败库存回滚完成")
    except Exception as e:
        logger.error(f"库存回滚失败: {str(e)}")
        # 这里不应该再抛出异常，避免掩盖原始错误

def execute_shipment_with_transaction(
    db: Session,
    validated_records: List[Dict[str, Any]],
    report_user: str
) -> Dict[str, Any]:
    """
    执行出货操作（带完整事务控制）
    
    这是对外提供的主要接口，包含完整的事务管理
    
    Args:
        db (Session): 数据库会话
        validated_records (List[Dict[str, Any]]): 校验通过的记录列表
        report_user (str): 上报人昵称
        
    Returns:
        Dict[str, Any]: 最终处理结果
    """
    try:
        # 记录原始库存状态（用于可能的手动回滚）
        original_skus = {}
        for record in validated_records:
            sku = db.query(SKU).filter(SKU.sku_id == record['sku_id']).first()
            if sku:
                original_skus[sku.sku_id] = sku.current_stock
        
        # 执行出货处理
        result = process_shipment(db, validated_records, report_user)
        
        # 提交事务
        db.commit()
        
        return {
            "success": True,
            "message": result['message'],
            "shipment_ids": result['shipment_ids'],
            "total_price": result['total_price']
        }
        
    except Exception as e:
        # 回滚事务
        db.rollback()
        
        # 记录错误日志
        logger.error(f"出货操作完全失败，已回滚事务: {str(e)}")
        
        return {
            "success": False,
            "message": "库存扣减失败！系统已自动回滚所有操作",
            "error_msg": str(e),
            "shipment_ids": [],
            "total_price": 0
        }

def get_shipment_by_id(db: Session, ship_id: int) -> Shipment:
    """
    根据出货ID查询出货记录
    
    Args:
        db (Session): 数据库会话
        ship_id (int): 出货ID
        
    Returns:
        Shipment: 出货记录对象
    """
    return db.query(Shipment).filter(Shipment.ship_id == ship_id).first()

def get_shipments_by_user(db: Session, report_user: str, limit: int = 100) -> List[Shipment]:
    """
    根据上报人查询出货记录
    
    Args:
        db (Session): 数据库会话
        report_user (str): 上报人昵称
        limit (int): 查询限制，默认100条
        
    Returns:
        List[Shipment]: 出货记录列表
    """
    return db.query(Shipment).filter(Shipment.report_user == report_user).order_by(Shipment.ship_time.desc()).limit(limit).all()