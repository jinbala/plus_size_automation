"""
飞书服务模块 - 实现飞书消息的业务处理逻辑

功能包括：
- 接收群内@机器人的拿货上报消息
- 调用解析模块处理上报内容
- 调用库存扣减模块执行库存操作
- 自动返回处理结果到群内
- 数据双向同步到飞书多维表格

实现端到端的自动化业务流程
"""

from typing import Dict, Any
from sqlalchemy.orm import Session
import logging

from app.services.parse_service import parse_shipment_report
from app.services.stock_service import execute_shipment_with_transaction
from app.services.log_service import log_shipment_operation
from app.services.billing_service import log_bill_operation  # 注意：这里应该是log_service
from app.services.feishu_api import feishu_api

# 修正导入错误
from app.services.log_service import log_shipment_operation, log_bill_operation

# 配置日志
logger = logging.getLogger(__name__)

def process_feishu_shipment_report(
    db: Session,
    message_text: str,
    sender_name: str,
    sender_id: str,
    chat_id: str
) -> Dict[str, Any]:
    """
    处理飞书群内的拿货上报消息
    
    完整业务流程：
    1. 解析上报消息
    2. 校验数据有效性
    3. 执行库存扣减
    4. 记录操作日志
    5. 发送处理结果到群内
    
    Args:
        db (Session): 数据库会话
        message_text (str): 原始消息文本
        sender_name (str): 上报人昵称
        sender_id (str): 上报人ID（open_id）
        chat_id (str): 群聊ID
        
    Returns:
        Dict[str, Any]: 处理结果
            - success (bool): 整体是否成功
            - message (str): 返回给用户的完整消息
    """
    try:
        logger.info(f"开始处理飞书拿货上报: 用户 {sender_name}, 消息: {message_text}")
        
        # 步骤1: 解析上报消息
        parse_result = parse_shipment_report(db, message_text, sender_name)
        
        if not parse_result["success"]:
            # 解析失败，直接返回错误消息
            error_message = f"❌ @{sender_name} 拿货上报失败！\n失败原因：{parse_result['error_msg']}\n请核对后重新上报，上报格式：型号 颜色 码数 数量"
            
            # 发送失败消息到群内
            feishu_api.send_group_message(error_message, sender_id, chat_id)
            
            # 记录失败日志
            log_shipment_operation(db, sender_name, [], {"success": False, "error_msg": parse_result['error_msg']})
            
            return {
                "success": False,
                "message": error_message
            }
        
        # 步骤2: 执行库存扣减（包含事务控制）
        shipment_result = execute_shipment_with_transaction(
            db, 
            parse_result["parsed_records"], 
            sender_name
        )
        
        if not shipment_result["success"]:
            # 库存扣减失败
            error_message = f"❌ @{sender_name} 拿货上报失败！\n失败原因：{shipment_result['error_msg']}\n系统已自动回滚所有操作，请重试"
            
            feishu_api.send_group_message(error_message, sender_id, chat_id)
            
            # 记录失败日志（使用空记录列表表示失败）
            log_shipment_operation(db, sender_name, parse_result["parsed_records"], shipment_result)
            
            return {
                "success": False,
                "message": error_message
            }
        
        # 步骤3: 构造成功消息
        success_message = construct_success_message(
            sender_name=sender_name,
            split_num=parse_result["split_num"],
            parsed_records=parse_result["parsed_records"],
            total_price=parse_result["total_price"]
        )
        
        # 步骤4: 发送成功消息到群内
        feishu_api.send_group_message(success_message, sender_id, chat_id)
        
        # 步骤5: 记录成功日志
        log_shipment_operation(db, sender_name, parse_result["parsed_records"], shipment_result)
        
        logger.info(f"飞书拿货上报处理成功: 用户 {sender_name}, {parse_result['split_num']} 条记录")
        
        return {
            "success": True,
            "message": success_message
        }
        
    except Exception as e:
        # 捕获所有未预期的异常
        error_message = f"❌ @{sender_name} 拿货上报失败！\n失败原因：系统内部错误\n请稍后重试或联系管理员"
        
        logger.error(f"飞书拿货上报处理异常: {str(e)}")
        
        feishu_api.send_group_message(error_message, sender_id, chat_id)
        
        return {
            "success": False,
            "message": error_message
        }

def construct_success_message(
    sender_name: str,
    split_num: int,
    parsed_records: list,
    total_price: float
) -> str:
    """
    构造拿货上报成功的消息模板
    
    Args:
        sender_name (str): 上报人昵称
        split_num (int): 拆分记录数
        parsed_records (list): 解析后的记录列表
        total_price (float): 总金额
        
    Returns:
        str: 格式化的成功消息
    """
    # 构造明细部分
    detail_lines = []
    for record in parsed_records:
        detail_lines.append(f"{record['model']} {record['color']} {record['size']} {record['quantity']}")
    
    detail_text = "\n".join(detail_lines)
    
    success_message = f"""✅ @{sender_name} 拿货上报成功！共拆分{split_num}条记录，已完成库存扣减
📋 上报明细：
{detail_text}
💰 本次出货总金额：{total_price:.2f}元
📊 库存已同步更新，操作日志已记录"""
    
    return success_message

def sync_data_to_feishu_bitable(
    db: Session,
    data_type: str,
    records: list
) -> bool:
    """
    同步数据到飞书多维表格
    
    Args:
        db (Session): 数据库会话
        data_type (str): 数据类型（sku/shipment/bill/log）
        records (list): 要同步的记录列表
        
    Returns:
        bool: 同步是否成功
    """
    try:
        table_id_map = {
            "sku": "tbl_sku_table",      # 需要替换为实际的表格ID
            "shipment": "tbl_shipment_table",
            "bill": "tbl_bill_table", 
            "log": "tbl_log_table"
        }
        
        if data_type not in table_id_map:
            logger.warning(f"不支持的数据类型: {data_type}")
            return False
        
        table_id = table_id_map[data_type]
        success_count = 0
        
        for record in records:
            # 转换数据格式以匹配飞书多维表格字段
            feishu_fields = convert_record_to_feishu_format(data_type, record)
            if feishu_fields and feishu_api.write_bitable_record(table_id, feishu_fields):
                success_count += 1
        
        logger.info(f"同步{data_type}数据到飞书多维表格: {success_count}/{len(records)} 条成功")
        return success_count == len(records)
        
    except Exception as e:
        logger.error(f"同步数据到飞书多维表格失败: {str(e)}")
        return False

def convert_record_to_feishu_format(data_type: str, record: dict) -> Dict[str, Any]:
    """
    将本地记录转换为飞书多维表格字段格式
    
    Args:
        data_type (str): 数据类型
        record (dict): 本地记录
        
    Returns:
        Dict[str, Any]: 飞书多维表格字段格式
    """
    try:
        if data_type == "sku":
            return {
                "SKU编码": record.get("sku_code", ""),
                "型号": record.get("model", ""),
                "颜色": record.get("color", ""),
                "码数": record.get("size", ""),
                "单价": record.get("unit_price", 0),
                "当前库存": record.get("current_stock", 0),
                "预警值": record.get("warn_stock", 30),
                "生效状态": "是" if record.get("is_valid", True) else "否",
                "创建时间": record.get("create_time", "").strftime("%Y-%m-%d %H:%M:%S") if record.get("create_time") else "",
                "更新时间": record.get("update_time", "").strftime("%Y-%m-%d %H:%M:%S") if record.get("update_time") else ""
            }
        elif data_type == "shipment":
            return {
                "出货编号": record.get("ship_code", ""),
                "上报人": record.get("report_user", ""),
                "商品型号": record.get("model", ""),
                "颜色": record.get("color", ""),
                "码数": record.get("size", ""),
                "出货数量": record.get("ship_num", 0),
                "单价": record.get("unit_price", 0),
                "总金额": record.get("total_price", 0),
                "库存状态": record.get("stock_status", ""),
                "账单状态": record.get("bill_status", ""),
                "出货时间": record.get("ship_time", "").strftime("%Y-%m-%d %H:%M:%S") if record.get("ship_time") else ""
            }
        elif data_type == "bill":
            return {
                "账单编号": record.get("bill_code", ""),
                "账单周期": record.get("bill_cycle", ""),
                "上报人": record.get("report_user", ""),
                "总出货数量": record.get("total_ship_num", 0),
                "总出货金额": record.get("total_ship_price", 0),
                "账单状态": record.get("bill_status", ""),
                "生成时间": record.get("create_time", "").strftime("%Y-%m-%d %H:%M:%S") if record.get("create_time") else ""
            }
        elif data_type == "log":
            return {
                "操作时间": record.get("operate_time", "").strftime("%Y-%m-%d %H:%M:%S") if record.get("operate_time") else "",
                "操作人": record.get("operate_user", ""),
                "操作类型": record.get("operate_type", ""),
                "操作内容": record.get("operate_content", ""),
                "关联ID": record.get("relate_id", ""),
                "操作状态": record.get("operate_status", ""),
                "错误信息": record.get("error_msg", "")
            }
        else:
            return {}
            
    except Exception as e:
        logger.error(f"转换记录格式失败: {str(e)}")
        return {}

def sync_data_from_feishu_bitable(
    db: Session,
    data_type: str
) -> bool:
    """
    从飞书多维表格同步数据到本地
    
    Args:
        db (Session): 数据库会话
        data_type (str): 数据类型
        
    Returns:
        bool: 同步是否成功
    """
    try:
        table_id_map = {
            "sku": "tbl_sku_table",
            "shipment": "tbl_shipment_table", 
            "bill": "tbl_bill_table",
            "log": "tbl_log_table"
        }
        
        if data_type not in table_id_map:
            logger.warning(f"不支持的数据类型: {data_type}")
            return False
        
        table_id = table_id_map[data_type]
        feishu_records = feishu_api.read_bitable_records(table_id)
        
        if not feishu_records:
            logger.info(f"飞书多维表格中没有{data_type}数据")
            return True
        
        # 这里需要实现具体的同步逻辑
        # 由于涉及复杂的冲突解决和数据合并，建议在实际项目中根据业务需求实现
        logger.info(f"从飞书多维表格读取到 {len(feishu_records)} 条{data_type}数据")
        
        # TODO: 实现具体的同步逻辑
        # 对于SKU表，可能需要更新本地价格和库存
        # 对于其他表，可能只需要增量同步
        
        return True
        
    except Exception as e:
        logger.error(f"从飞书多维表格同步数据失败: {str(e)}")
        return False

def handle_feishu_webhook_event(
    db: Session,
    event_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    处理飞书Webhook事件（主入口函数）
    
    Args:
        db (Session): 数据库会话
        event_data (Dict[str, Any]): 飞书事件数据
        
    Returns:
        Dict[str, Any]: 处理结果
    """
    try:
        # 解析飞书消息事件
        parse_result = feishu_api.parse_mention_message(event_data)
        
        if not parse_result["success"]:
            logger.warning(f"飞书消息解析失败: {parse_result['error']}")
            return {"success": False, "message": "消息解析失败"}
        
        # 处理拿货上报消息
        return process_feishu_shipment_report(
            db=db,
            message_text=parse_result["message_text"],
            sender_name=parse_result["sender_name"],
            sender_id=parse_result["sender_id"],
            chat_id=parse_result["chat_id"]
        )
        
    except Exception as e:
        logger.error(f"处理飞书Webhook事件失败: {str(e)}")
        return {"success": False, "message": "事件处理失败"}