"""
操作日志服务模块 - 实现全流程操作日志记录

功能包括：
- 操作日志自动生成
- 按条件查询日志
- 操作类型分类
- 异常信息记录

确保每一次核心操作都有完整的审计追踪
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from app.models.log import OperationLog

# 配置日志
logger = logging.getLogger(__name__)

def create_operation_log(
    db: Session,
    operate_user: str,
    operate_type: str,
    operate_content: str,
    relate_id: str = "",
    operate_status: str = "成功",
    error_msg: str = ""
) -> bool:
    """
    创建操作日志记录
    
    Args:
        db (Session): 数据库会话
        operate_user (str): 操作人
        operate_type (str): 操作类型
            - 拿货上报
            - 库存扣减  
            - 账单生成
            - SKU更新
            - 异常处理
        operate_content (str): 详细操作内容
        relate_id (str): 关联ID（出货ID/账单ID/SKU ID）
        operate_status (str): 操作状态（成功/失败）
        error_msg (str): 异常原因（仅在失败时填写）
        
    Returns:
        bool: 日志创建是否成功
    """
    try:
        log_entry = OperationLog(
            operate_time=datetime.utcnow(),
            operate_user=operate_user,
            operate_type=operate_type,
            operate_content=operate_content,
            relate_id=relate_id,
            operate_status=operate_status,
            error_msg=error_msg
        )
        
        db.add(log_entry)
        db.commit()
        logger.info(f"操作日志记录成功: {operate_type} - {operate_user}")
        return True
        
    except Exception as e:
        logger.error(f"操作日志记录失败: {str(e)}")
        db.rollback()
        return False

def log_shipment_operation(
    db: Session,
    report_user: str,
    parsed_records: List[dict],
    shipment_result: dict
) -> None:
    """
    记录拿货上报和库存扣减操作日志
    
    Args:
        db (Session): 数据库会话
        report_user (str): 上报人
        parsed_records (List[dict]): 解析后的记录
        shipment_result (dict): 出货处理结果
    """
    if shipment_result['success']:
        # 记录成功的拿货上报
        content_parts = []
        for record in parsed_records:
            content_parts.append(f"{record['model']}/{record['color']}/{record['size']}/{record['quantity']}")
        
        operate_content = f"上报{'、'.join(content_parts)}，拆分{len(parsed_records)}条记录，扣减库存"
        
        create_operation_log(
            db=db,
            operate_user=report_user,
            operate_type="拿货上报",
            operate_content=operate_content,
            operate_status="成功"
        )
        
        # 记录库存扣减
        create_operation_log(
            db=db,
            operate_user=report_user, 
            operate_type="库存扣减",
            operate_content=f"完成{len(parsed_records)}条记录的库存扣减，总金额{shipment_result['total_price']:.2f}元",
            operate_status="成功"
        )
    else:
        # 记录失败的操作
        create_operation_log(
            db=db,
            operate_user=report_user,
            operate_type="拿货上报",
            operate_content="拿货上报处理失败",
            operate_status="失败",
            error_msg=shipment_result.get('error_msg', '未知错误')
        )

def log_bill_operation(
    db: Session,
    report_user: str,
    bill_code: str,
    total_amount: float,
    is_success: bool = True,
    error_msg: str = ""
) -> None:
    """
    记录账单生成操作日志
    
    Args:
        db (Session): 数据库会话
        report_user (str): 操作人
        bill_code (str): 账单编号
        total_amount (float): 总金额
        is_success (bool): 是否成功
        error_msg (str): 错误信息
    """
    if is_success:
        create_operation_log(
            db=db,
            operate_user=report_user,
            operate_type="账单生成",
            operate_content=f"生成账单 {bill_code}，总金额 {total_amount:.2f} 元",
            relate_id=bill_code,
            operate_status="成功"
        )
    else:
        create_operation_log(
            db=db,
            operate_user=report_user,
            operate_type="账单生成", 
            operate_content=f"账单生成失败: {bill_code}",
            relate_id=bill_code,
            operate_status="失败",
            error_msg=error_msg
        )

def log_sku_operation(
    db: Session,
    operate_user: str,
    sku_code: str,
    operation: str,
    is_success: bool = True,
    error_msg: str = ""
) -> None:
    """
    记录SKU相关操作日志
    
    Args:
        db (Session): 数据库会话
        operate_user (str): 操作人
        sku_code (str): SKU编码
        operation (str): 操作描述（如"新增SKU"、"更新库存"等）
        is_success (bool): 是否成功
        error_msg (str): 错误信息
    """
    if is_success:
        create_operation_log(
            db=db,
            operate_user=operate_user,
            operate_type="SKU更新",
            operate_content=f"{operation}: {sku_code}",
            operate_status="成功"
        )
    else:
        create_operation_log(
            db=db,
            operate_user=operate_user,
            operate_type="SKU更新",
            operate_content=f"{operation} 失败: {sku_code}",
            operate_status="失败",
            error_msg=error_msg
        )

def get_logs_by_type(
    db: Session,
    operate_type: str,
    limit: int = 100
) -> List[OperationLog]:
    """
    根据操作类型查询日志
    
    Args:
        db (Session): 数据库会话
        operate_type (str): 操作类型
        limit (int): 查询限制，默认100条
        
    Returns:
        List[OperationLog]: 日志记录列表
    """
    return db.query(OperationLog).filter(
        OperationLog.operate_type == operate_type
    ).order_by(OperationLog.operate_time.desc()).limit(limit).all()

def get_logs_by_user(
    db: Session,
    operate_user: str,
    limit: int = 100
) -> List[OperationLog]:
    """
    根据操作人查询日志
    
    Args:
        db (Session): 数据库会话
        operate_user (str): 操作人
        limit (int): 查询限制，默认100条
        
    Returns:
        List[OperationLog]: 日志记录列表
    """
    return db.query(OperationLog).filter(
        OperationLog.operate_user == operate_user
    ).order_by(OperationLog.operate_time.desc()).limit(limit).all()

def get_logs_by_date_range(
    db: Session,
    start_date: datetime,
    end_date: datetime,
    limit: int = 1000
) -> List[OperationLog]:
    """
    根据日期范围查询日志
    
    Args:
        db (Session): 数据库会话
        start_date (datetime): 开始日期
        end_date (datetime): 结束日期
        limit (int): 查询限制，默认1000条
        
    Returns:
        List[OperationLog]: 日志记录列表
    """
    return db.query(OperationLog).filter(
        OperationLog.operate_time >= start_date,
        OperationLog.operate_time <= end_date
    ).order_by(OperationLog.operate_time.desc()).limit(limit).all()

def search_logs(
    db: Session,
    keyword: str,
    limit: int = 100
) -> List[OperationLog]:
    """
    搜索操作日志内容
    
    Args:
        db (Session): 数据库会话
        keyword (str): 搜索关键词
        limit (int): 查询限制，默认100条
        
    Returns:
        List[OperationLog]: 匹配的日志记录列表
    """
    return db.query(OperationLog).filter(
        OperationLog.operate_content.contains(keyword)
    ).order_by(OperationLog.operate_time.desc()).limit(limit).all()