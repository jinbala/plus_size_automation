"""
拿货上报解析服务模块 - 实现飞书群消息的智能解析和数据校验

功能包括：
- 自然语言格式解析（支持多颜色拆分）
- JSON格式解析
- 数据校验（必传字段、SKU存在性、库存充足性）
- 返回明确的成功/失败结果

完全符合需求文档中的拆分规则和校验规则
"""

import json
import re
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
import logging

from app.models.sku import SKU
from app.services.sku_service import get_sku_by_code

# 配置日志
logger = logging.getLogger(__name__)

def parse_natural_language_report(report_text: str) -> List[Dict[str, Any]]:
    """
    解析自然语言格式的拿货上报消息
    
    支持的格式：
    - 237 黑蓝 1xl 1 → 拆分为2条：237 黑 1xl 1、237 蓝 1xl 1
    - 237 黑黑 2xl 1 → 拆分为2条：237 黑 2xl 1、237 黑 2xl 1  
    - 237 蓝 3xl 5 → 保留1条：237 蓝 3xl 5
    
    Args:
        report_text (str): 原始上报文本
        
    Returns:
        List[Dict[str, Any]]: 解析后的SKU明细列表
            - model (str): 商品型号
            - color (str): 单颜色
            - size (str): 码数
            - quantity (int): 数量
            
    Raises:
        ValueError: 解析失败时抛出具体错误信息
    """
    try:
        # 按空格分割文本
        parts = report_text.strip().split()
        
        if len(parts) < 4:
            raise ValueError("上报格式错误：至少需要4个字段（型号 颜色 码数 数量）")
        
        # 提取字段：第1段=型号，最后1段=数量，倒数第2段=码数，中间所有段=颜色字段
        model = parts[0]
        quantity_str = parts[-1]
        size = parts[-2].lower()  # 统一转为小写
        color_field = ''.join(parts[1:-2])  # 合并中间所有段作为颜色字段
        
        # 验证数量
        try:
            quantity = int(quantity_str)
            if quantity <= 0:
                raise ValueError("数量必须为正整数")
        except ValueError:
            raise ValueError("数量格式错误，必须为正整数")
        
        # 验证码数
        valid_sizes = ['1xl', '2xl', '3xl', '4xl']
        if size not in valid_sizes:
            raise ValueError(f"码数仅支持：{valid_sizes}")
        
        # 解析颜色字段（多颜色拆分）
        colors = parse_color_field(color_field)
        if not colors:
            raise ValueError(f"颜色格式错误：{color_field}，仅支持黑/蓝/红/灰的组合")
        
        # 生成拆分后的记录
        parsed_records = []
        for color in colors:
            parsed_records.append({
                'model': model,
                'color': color,
                'size': size,
                'quantity': quantity
            })
        
        logger.info(f"自然语言解析成功: {report_text} → {len(parsed_records)} 条记录")
        return parsed_records
        
    except ValueError as e:
        logger.error(f"自然语言解析错误: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"自然语言解析未知错误: {str(e)}")
        raise ValueError(f"解析失败: {str(e)}")

def parse_color_field(color_field: str) -> List[str]:
    """
    解析颜色字段，支持多颜色拆分
    
    拆分规则：
    - 颜色字段含连续重复/多色词汇（黑/蓝/红的组合，如黑蓝、黑黑、红红、蓝蓝）
    - 按单颜色逐字拆分
    
    Args:
        color_field (str): 颜色字段字符串
        
    Returns:
        List[str]: 拆分后的单颜色列表
    """
    # 支持的颜色字符
    valid_color_chars = {'黑', '蓝', '红', '灰'}
    
    # 检查是否只包含有效颜色字符
    if not all(char in valid_color_chars for char in color_field):
        return []
    
    # 按字符拆分（每个字符作为一个颜色）
    return list(color_field)

def parse_json_report(report_text: str) -> List[Dict[str, Any]]:
    """
    解析JSON格式的拿货上报消息
    
    支持的格式：
    {"型号":"237","数量":1,"码数":"1xl","颜色":"黑"}
    
    Args:
        report_text (str): JSON格式的上报文本
        
    Returns:
        List[Dict[str, Any]]: 解析后的SKU明细列表（单条记录）
    """
    try:
        # 尝试解析JSON
        data = json.loads(report_text.strip())
        
        # 提取必要字段
        model = str(data.get('型号', '')).strip()
        color = str(data.get('颜色', '')).strip()
        size = str(data.get('码数', '')).strip().lower()
        quantity = data.get('数量', 0)
        
        # 验证必填字段
        if not model or not color or not size:
            raise ValueError("JSON格式缺少必要字段：型号、颜色、码数")
            
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("数量必须为正整数")
            
        # 验证码数
        valid_sizes = ['1xl', '2xl', '3xl', '4xl']
        if size not in valid_sizes:
            raise ValueError(f"码数仅支持：{valid_sizes}")
            
        # 验证颜色（必须是单颜色）
        valid_colors = ['黑', '蓝', '红', '灰']
        if color not in valid_colors:
            raise ValueError(f"颜色仅支持：{valid_colors}")
        
        parsed_record = [{
            'model': model,
            'color': color,
            'size': size,
            'quantity': quantity
        }]
        
        logger.info(f"JSON解析成功: {report_text} → 1 条记录")
        return parsed_record
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON解析错误: {str(e)}")
        raise ValueError("JSON格式错误")
    except ValueError as e:
        logger.error(f"JSON字段验证错误: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"JSON解析未知错误: {str(e)}")
        raise ValueError(f"JSON解析失败: {str(e)}")

def validate_parsed_records(
    db: Session, 
    parsed_records: List[Dict[str, Any]], 
    report_user: str = "unknown"
) -> Dict[str, Any]:
    """
    校验解析后的记录
    
    校验规则：
    1. 必传字段校验：型号、颜色、码数、数量不能为空
    2. SKU存在校验：拆分后的「型号-颜色-码数」必须在SKU表中存在且为生效状态
    3. 库存充足校验：对应SKU的当前库存≥拿货数量
    
    Args:
        db (Session): 数据库会话
        parsed_records (List[Dict[str, Any]]): 解析后的记录列表
        report_user (str): 上报人，默认"unknown"
        
    Returns:
        Dict[str, Any]: 校验结果
            - success (bool): 是否通过校验
            - message (str): 校验结果消息
            - validated_records (List[Dict[str, Any]]): 校验通过的完整记录（包含SKU信息）
    """
    try:
        validated_records = []
        
        for record in parsed_records:
            # 必传字段再次验证（双重保险）
            required_fields = ['model', 'color', 'size', 'quantity']
            for field in required_fields:
                if field not in record or not record[field]:
                    raise ValueError(f"记录缺少必要字段: {field}")
            
            # 生成SKU编码
            sku_code = f"{record['model']}-{record['color']}-{record['size']}"
            
            # SKU存在性校验
            sku = get_sku_by_code(db, sku_code)
            if not sku:
                raise ValueError(f"SKU不存在或已失效: {sku_code}")
            
            # 库存充足校验
            if sku.current_stock < record['quantity']:
                raise ValueError(f"库存不足: {sku_code} 当前库存 {sku.current_stock}, 需要 {record['quantity']}")
            
            # 添加SKU详细信息到记录中
            record_with_sku = {
                **record,
                'sku_id': sku.sku_id,
                'sku_code': sku_code,
                'unit_price': sku.unit_price,
                'total_price': record['quantity'] * sku.unit_price
            }
            validated_records.append(record_with_sku)
        
        total_price = sum(record['total_price'] for record in validated_records)
        split_num = len(validated_records)
        
        logger.info(f"上报校验成功: 用户 {report_user}, {split_num} 条记录, 总金额 {total_price:.2f} 元")
        return {
            "success": True,
            "message": f"拿货上报校验成功！共拆分 {split_num} 条记录",
            "validated_records": validated_records,
            "total_price": total_price,
            "split_num": split_num
        }
        
    except ValueError as e:
        logger.error(f"上报校验失败: {str(e)}")
        return {
            "success": False,
            "message": f"校验失败: {str(e)}",
            "validated_records": [],
            "total_price": 0,
            "split_num": 0
        }
    except Exception as e:
        logger.error(f"上报校验未知错误: {str(e)}")
        return {
            "success": False,
            "message": f"系统错误: {str(e)}",
            "validated_records": [],
            "total_price": 0,
            "split_num": 0
        }

def parse_shipment_report(
    db: Session, 
    report_text: str, 
    report_user: str = "unknown"
) -> Dict[str, Any]:
    """
    主解析函数 - 处理完整的拿货上报消息
    
    自动识别格式（自然语言或JSON），执行解析和校验
    
    Args:
        db (Session): 数据库会话
        report_text (str): 原始上报消息
        report_user (str): 上报人昵称
        
    Returns:
        Dict[str, Any]: 完整的解析结果
            - success (bool): 整体是否成功
            - message (str): 结果消息
            - parsed_records (List): 解析后的记录（校验通过）
            - total_price (float): 总金额
            - split_num (int): 拆分记录数
            - error_msg (str, optional): 错误信息
    """
    try:
        # 尝试JSON解析（如果文本以{开头}
        if report_text.strip().startswith('{'):
            parsed_records = parse_json_report(report_text)
        else:
            # 默认使用自然语言解析
            parsed_records = parse_natural_language_report(report_text)
        
        # 执行校验
        validation_result = validate_parsed_records(db, parsed_records, report_user)
        
        if validation_result['success']:
            return {
                "success": True,
                "message": validation_result['message'],
                "parsed_records": validation_result['validated_records'],
                "total_price": validation_result['total_price'],
                "split_num": validation_result['split_num']
            }
        else:
            return {
                "success": False,
                "message": "拿货上报失败！",
                "error_msg": validation_result['message'],
                "parsed_records": [],
                "total_price": 0,
                "split_num": 0
            }
            
    except ValueError as e:
        logger.error(f"上报解析失败: {str(e)}")
        return {
            "success": False,
            "message": "拿货上报失败！",
            "error_msg": str(e),
            "parsed_records": [],
            "total_price": 0,
            "split_num": 0
        }
    except Exception as e:
        logger.error(f"上报解析未知错误: {str(e)}")
        return {
            "success": False,
            "message": "拿货上报失败！",
            "error_msg": f"系统错误: {str(e)}",
            "parsed_records": [],
            "total_price": 0,
            "split_num": 0
        }