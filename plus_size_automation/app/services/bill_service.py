"""
账单服务模块 - 实现财务账单的自动生成和管理

功能包括：
- 日/周账单自动生成
- 账单状态更新
- Excel导出功能
- 账单归档管理

支持按上报人汇总出货记录，生成完整的对账单
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
import pandas as pd
import logging
import os

from app.models.bill import Bill
from app.models.shipment import Shipment

# 配置日志
logger = logging.getLogger(__name__)

def generate_bill_code(bill_type: str = "daily") -> str:
    """
    生成账单编号
    
    格式：
    - 日账单：BILL-YYYYMMDD-0001
    - 周账单：BILL-YYYYWW-0001
    
    Args:
        bill_type (str): 账单类型 ("daily" 或 "weekly")
        
    Returns:
        str: 账单编号
    """
    now = datetime.utcnow()
    if bill_type == "daily":
        date_part = now.strftime('%Y%m%d')
    else:  # weekly
        year, week, _ = now.isocalendar()
        date_part = f"{year}{week:02d}"
    
    # 注意：实际应用中需要查询数据库获取当日/当周最大序号
    return f"BILL-{date_part}-0001"

def get_shipments_for_billing(
    db: Session,
    start_date: datetime,
    end_date: datetime,
    report_user: Optional[str] = None
) -> List[Shipment]:
    """
    获取指定时间范围内待生成账单的出货记录
    
    Args:
        db (Session): 数据库会话
        start_date (datetime): 开始日期
        end_date (datetime): 结束日期
        report_user (Optional[str]): 指定上报人，None表示所有用户
        
    Returns:
        List[Shipment]: 待生成账单的出货记录列表
    """
    query = db.query(Shipment).filter(
        Shipment.ship_time >= start_date,
        Shipment.ship_time < end_date,
        Shipment.bill_status == "待生成账单"
    )
    
    if report_user:
        query = query.filter(Shipment.report_user == report_user)
    
    return query.order_by(Shipment.ship_time).all()

def aggregate_shipments_by_user(
    shipments: List[Shipment]
) -> Dict[str, Dict[str, Any]]:
    """
    按上报人汇总出货记录
    
    Args:
        shipments (List[Shipment]): 出货记录列表
        
    Returns:
        Dict[str, Dict[str, Any]]: 按上报人分组的汇总数据
            {
                "用户名": {
                    "total_ship_num": 总数量,
                    "total_ship_price": 总金额,
                    "details": 详细记录列表
                }
            }
    """
    user_aggregates = {}
    
    for shipment in shipments:
        user = shipment.report_user
        if user not in user_aggregates:
            user_aggregates[user] = {
                "total_ship_num": 0,
                "total_ship_price": 0.0,
                "details": []
            }
        
        user_aggregates[user]["total_ship_num"] += shipment.ship_num
        user_aggregates[user]["total_ship_price"] += shipment.total_price
        user_aggregates[user]["details"].append(shipment)
    
    return user_aggregates

def create_bill_record(
    db: Session,
    bill_code: str,
    bill_cycle: str,
    report_user: str,
    total_ship_num: int,
    total_ship_price: float
) -> Optional[int]:
    """
    创建账单记录
    
    Args:
        db (Session): 数据库会话
        bill_code (str): 账单编号
        bill_cycle (str): 账单周期
        report_user (str): 上报人
        total_ship_num (int): 总出货数量
        total_ship_price (float): 总出货金额
        
    Returns:
        Optional[int]: 账单ID，失败返回None
    """
    try:
        bill = Bill(
            bill_code=bill_code,
            bill_cycle=bill_cycle,
            report_user=report_user,
            total_ship_num=total_ship_num,
            total_ship_price=total_ship_price,
            bill_status="已生成"
        )
        
        db.add(bill)
        db.flush()  # 获取bill_id但不提交
        return bill.bill_id
        
    except Exception as e:
        logger.error(f"创建账单记录失败: {str(e)}")
        return None

def update_shipment_bill_status(
    db: Session,
    shipment_ids: List[int],
    new_status: str = "已生成账单"
) -> bool:
    """
    更新出货记录的账单状态
    
    Args:
        db (Session): 数据库会话
        shipment_ids (List[int]): 出货记录ID列表
        new_status (str): 新的账单状态
        
    Returns:
        bool: 更新是否成功
    """
    try:
        db.query(Shipment).filter(
            Shipment.ship_id.in_(shipment_ids)
        ).update(
            {Shipment.bill_status: new_status},
            synchronize_session=False
        )
        return True
    except Exception as e:
        logger.error(f"更新出货记录账单状态失败: {str(e)}")
        return False

def generate_daily_bill(
    db: Session,
    target_date: Optional[datetime] = None,
    report_user: Optional[str] = None
) -> Dict[str, Any]:
    """
    生成日账单
    
    Args:
        db (Session): 数据库会话
        target_date (Optional[datetime]): 目标日期，默认为昨天
        report_user (Optional[str]): 指定上报人，None表示所有用户
        
    Returns:
        Dict[str, Any]: 生成结果
            - success (bool): 是否成功
            - message (str): 结果消息
            - bills_created (int): 创建的账单数量
            - total_amount (float): 总金额
    """
    try:
        if target_date is None:
            # 默认生成昨天的账单
            target_date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
        
        start_date = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=1)
        
        # 获取待生成账单的出货记录
        shipments = get_shipments_for_billing(db, start_date, end_date, report_user)
        if not shipments:
            return {
                "success": True,
                "message": f"{start_date.strftime('%Y-%m-%d')} 无待生成账单的出货记录",
                "bills_created": 0,
                "total_amount": 0.0
            }
        
        # 按上报人汇总
        user_aggregates = aggregate_shipments_by_user(shipments)
        
        bills_created = 0
        total_amount = 0.0
        all_shipment_ids = []
        
        # 为每个上报人创建账单
        for user, aggregate in user_aggregates.items():
            bill_code = generate_bill_code("daily")
            bill_cycle = start_date.strftime('%Y-%m-%d')
            
            bill_id = create_bill_record(
                db=db,
                bill_code=bill_code,
                bill_cycle=bill_cycle,
                report_user=user,
                total_ship_num=aggregate["total_ship_num"],
                total_ship_price=aggregate["total_ship_price"]
            )
            
            if bill_id:
                bills_created += 1
                total_amount += aggregate["total_ship_price"]
                # 收集所有相关的出货记录ID
                shipment_ids = [s.ship_id for s in aggregate["details"]]
                all_shipment_ids.extend(shipment_ids)
            else:
                logger.error(f"为用户 {user} 创建日账单失败")
        
        # 更新出货记录的账单状态
        if all_shipment_ids:
            if update_shipment_bill_status(db, all_shipment_ids):
                db.commit()
                logger.info(f"日账单生成成功: {bills_created} 张账单, 总金额 {total_amount:.2f} 元")
                return {
                    "success": True,
                    "message": f"成功生成 {bills_created} 张日账单，总金额 {total_amount:.2f} 元",
                    "bills_created": bills_created,
                    "total_amount": total_amount
                }
            else:
                db.rollback()
                return {
                    "success": False,
                    "message": "账单创建成功，但更新出货记录状态失败",
                    "bills_created": 0,
                    "total_amount": 0.0
                }
        else:
            db.rollback()
            return {
                "success": False,
                "message": "账单创建失败",
                "bills_created": 0,
                "total_amount": 0.0
            }
            
    except Exception as e:
        db.rollback()
        logger.error(f"生成日账单失败: {str(e)}")
        return {
            "success": False,
            "message": f"系统错误: {str(e)}",
            "bills_created": 0,
            "total_amount": 0.0
        }

def generate_weekly_bill(
    db: Session,
    target_week_start: Optional[datetime] = None,
    report_user: Optional[str] = None
) -> Dict[str, Any]:
    """
    生成周账单（上周一到周日）
    
    Args:
        db (Session): 数据库会话
        target_week_start (Optional[datetime]): 目标周开始日期，默认为上周一
        report_user (Optional[str]): 指定上报人，None表示所有用户
        
    Returns:
        Dict[str, Any]: 生成结果
    """
    try:
        if target_week_start is None:
            # 计算上周一的日期
            today = datetime.utcnow()
            days_since_monday = today.weekday()
            last_monday = today - timedelta(days=days_since_monday + 7)
            target_week_start = last_monday.replace(hour=0, minute=0, second=0, microsecond=0)
        
        start_date = target_week_start
        end_date = start_date + timedelta(days=7)
        
        # 获取待生成账单的出货记录
        shipments = get_shipments_for_billing(db, start_date, end_date, report_user)
        if not shipments:
            week_str = f"{start_date.strftime('%Y-%m-%d')} 至 {(end_date - timedelta(days=1)).strftime('%Y-%m-%d')}"
            return {
                "success": True,
                "message": f"{week_str} 无待生成账单的出货记录",
                "bills_created": 0,
                "total_amount": 0.0
            }
        
        # 按上报人汇总
        user_aggregates = aggregate_shipments_by_user(shipments)
        
        bills_created = 0
        total_amount = 0.0
        all_shipment_ids = []
        
        # 为每个上报人创建账单
        for user, aggregate in user_aggregates.items():
            bill_code = generate_bill_code("weekly")
            bill_cycle = f"{start_date.strftime('%Y-%m-%d')} 至 {(end_date - timedelta(days=1)).strftime('%Y-%m-%d')}"
            
            bill_id = create_bill_record(
                db=db,
                bill_code=bill_code,
                bill_cycle=bill_cycle,
                report_user=user,
                total_ship_num=aggregate["total_ship_num"],
                total_ship_price=aggregate["total_ship_price"]
            )
            
            if bill_id:
                bills_created += 1
                total_amount += aggregate["total_ship_price"]
                shipment_ids = [s.ship_id for s in aggregate["details"]]
                all_shipment_ids.extend(shipment_ids)
            else:
                logger.error(f"为用户 {user} 创建周账单失败")
        
        # 更新出货记录的账单状态
        if all_shipment_ids:
            if update_shipment_bill_status(db, all_shipment_ids):
                db.commit()
                logger.info(f"周账单生成成功: {bills_created} 张账单, 总金额 {total_amount:.2f} 元")
                return {
                    "success": True,
                    "message": f"成功生成 {bills_created} 张周账单，总金额 {total_amount:.2f} 元",
                    "bills_created": bills_created,
                    "total_amount": total_amount
                }
            else:
                db.rollback()
                return {
                    "success": False,
                    "message": "账单创建成功，但更新出货记录状态失败",
                    "bills_created": 0,
                    "total_amount": 0.0
                }
        else:
            db.rollback()
            return {
                "success": False,
                "message": "账单创建失败",
                "bills_created": 0,
                "total_amount": 0.0
            }
            
    except Exception as e:
        db.rollback()
        logger.error(f"生成周账单失败: {str(e)}")
        return {
            "success": False,
            "message": f"系统错误: {str(e)}",
            "bills_created": 0,
            "total_amount": 0.0
        }

def export_bill_to_excel(
    db: Session,
    bill_id: int,
    output_path: str
) -> Dict[str, Any]:
    """
    导出账单详情到Excel文件
    
    Args:
        db (Session): 数据库会话
        bill_id (int): 账单ID
        output_path (str): 输出文件路径
        
    Returns:
        Dict[str, Any]: 导出结果
    """
    try:
        # 获取账单信息
        bill = db.query(Bill).filter(Bill.bill_id == bill_id).first()
        if not bill:
            return {
                "success": False,
                "message": "账单不存在"
            }
        
        # 获取关联的出货记录
        shipments = db.query(Shipment).filter(
            Shipment.report_user == bill.report_user,
            Shipment.bill_status == "已生成账单"
        ).order_by(Shipment.ship_time).all()
        
        # 创建账单汇总数据
        summary_data = [{
            '账单编号': bill.bill_code,
            '账单周期': bill.bill_cycle,
            '上报人': bill.report_user,
            '总出货数量': bill.total_ship_num,
            '总出货金额': f"{bill.total_ship_price:.2f}",
            '账单状态': bill.bill_status,
            '生成时间': bill.create_time.strftime('%Y-%m-%d %H:%M:%S')
        }]
        
        # 创建出货明细数据
        detail_data = []
        for shipment in shipments:
            detail_data.append({
                '出货编号': shipment.ship_code,
                '商品型号': shipment.model,
                '颜色': shipment.color,
                '码数': shipment.size,
                '出货数量': shipment.ship_num,
                '单价': f"{shipment.unit_price:.2f}",
                '总金额': f"{shipment.total_price:.2f}",
                '出货时间': shipment.ship_time.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        # 写入Excel文件
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='账单汇总', index=False)
            pd.DataFrame(detail_data).to_excel(writer, sheet_name='出货明细', index=False)
        
        # 更新账单的detail_link字段
        bill.detail_link = output_path
        db.commit()
        
        return {
            "success": True,
            "message": f"账单导出成功: {output_path}",
            "file_path": output_path
        }
        
    except Exception as e:
        logger.error(f"账单导出失败: {str(e)}")
        return {
            "success": False,
            "message": f"导出失败: {str(e)}"
        }

def archive_bill(
    db: Session,
    bill_id: int
) -> Dict[str, Any]:
    """
    归档账单（标记为已归档，不可修改）
    
    Args:
        db (Session): 数据库会话
        bill_id (int): 账单ID
        
    Returns:
        Dict[str, Any]: 归档结果
    """
    try:
        bill = db.query(Bill).filter(Bill.bill_id == bill_id).first()
        if not bill:
            return {
                "success": False,
                "message": "账单不存在"
            }
        
        if bill.bill_status == "已归档":
            return {
                "success": True,
                "message": "账单已归档"
            }
        
        bill.bill_status = "已归档"
        db.commit()
        
        logger.info(f"账单归档成功: {bill.bill_code}")
        return {
            "success": True,
            "message": f"账单 {bill.bill_code} 归档成功"
        }
        
    except Exception as e:
        db.rollback()
        logger.error(f"账单归档失败: {str(e)}")
        return {
            "success": False,
            "message": f"归档失败: {str(e)}"
        }

def get_bills_by_user(
    db: Session,
    report_user: str,
    limit: int = 100
) -> List[Bill]:
    """
    根据上报人查询账单
    
    Args:
        db (Session): 数据库会话
        report_user (str): 上报人
        limit (int): 查询限制
        
    Returns:
        List[Bill]: 账单列表
    """
    return db.query(Bill).filter(
        Bill.report_user == report_user
    ).order_by(Bill.create_time.desc()).limit(limit).all()

def get_bills_by_date_range(
    db: Session,
    start_date: datetime,
    end_date: datetime,
    limit: int = 1000
) -> List[Bill]:
    """
    根据日期范围查询账单
    
    Args:
        db (Session): 数据库会话
        start_date (datetime): 开始日期
        end_date (datetime): 结束日期
        limit (int): 查询限制
        
    Returns:
        List[Bill]: 账单列表
    """
    return db.query(Bill).filter(
        Bill.create_time >= start_date,
        Bill.create_time <= end_date
    ).order_by(Bill.create_time.desc()).limit(limit).all()