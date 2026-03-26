"""
SKU服务模块 - 实现商品SKU的全生命周期管理

功能包括：
- SKU新增、编辑、查询
- Excel批量导入导出
- 库存预警检查
- 唯一编码自动生成

所有方法都包含完整的异常处理和中文注释，确保小白开发者能够理解逻辑
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import pandas as pd
from datetime import datetime
import logging

from app.models.sku import SKU
from app.core.database import get_db

# 配置日志
logger = logging.getLogger(__name__)

def generate_sku_code(model: str, color: str, size: str) -> str:
    """
    生成SKU唯一编码
    
    Args:
        model (str): 商品型号
        color (str): 颜色
        size (str): 码数
        
    Returns:
        str: SKU编码，格式：型号-颜色-码数（如237-黑-1xl）
    """
    return f"{model}-{color}-{size.lower()}"

def create_sku(
    db: Session, 
    model: str, 
    color: str, 
    size: str, 
    unit_price: float, 
    current_stock: int = 0,
    warn_stock: int = 30,
    is_valid: bool = True
) -> Dict[str, Any]:
    """
    创建新的SKU记录
    
    Args:
        db (Session): 数据库会话
        model (str): 商品型号（如237、238）
        color (str): 单颜色（黑/蓝/红/灰）
        size (str): 码数（1xl、2xl、3xl、4xl）
        unit_price (float): 拿货单价
        current_stock (int): 当前库存数量，默认0
        warn_stock (int): 库存预警值，默认30
        is_valid (bool): 生效状态，默认True
        
    Returns:
        Dict[str, Any]: 包含操作结果的字典
            - success (bool): 操作是否成功
            - message (str): 操作结果消息
            - sku_id (int, optional): 新创建的SKU ID
            
    Raises:
        ValueError: 参数验证失败
        IntegrityError: SKU编码重复
    """
    try:
        # 参数验证
        if not model or not color or not size:
            raise ValueError("型号、颜色、码数不能为空")
        
        if unit_price < 0:
            raise ValueError("拿货单价不能为负数")
            
        if current_stock < 0:
            raise ValueError("当前库存不能为负数")
            
        if warn_stock < 0:
            raise ValueError("库存预警值不能为负数")
        
        # 统一码数格式为小写
        size = size.lower()
        if size not in ['1xl', '2xl', '3xl', '4xl']:
            raise ValueError("码数仅支持：1xl、2xl、3xl、4xl")
            
        # 验证颜色格式（仅支持单颜色）
        valid_colors = ['黑', '蓝', '红', '灰']
        if color not in valid_colors:
            raise ValueError(f"颜色仅支持：{valid_colors}")
        
        # 生成SKU编码
        sku_code = generate_sku_code(model, color, size)
        
        # 检查SKU是否已存在
        existing_sku = db.query(SKU).filter(SKU.sku_code == sku_code).first()
        if existing_sku:
            if existing_sku.is_valid:
                raise ValueError(f"SKU编码 {sku_code} 已存在且生效中")
            else:
                # 如果存在但失效，可以更新为生效状态
                existing_sku.is_valid = True
                existing_sku.unit_price = unit_price
                existing_sku.current_stock = current_stock
                existing_sku.warn_stock = warn_stock
                existing_sku.update_time = datetime.utcnow()
                db.commit()
                logger.info(f"重新激活失效SKU: {sku_code}")
                return {
                    "success": True,
                    "message": f"SKU {sku_code} 已重新激活",
                    "sku_id": existing_sku.sku_id
                }
        
        # 创建新SKU
        new_sku = SKU(
            sku_code=sku_code,
            model=model,
            color=color,
            size=size,
            unit_price=unit_price,
            current_stock=current_stock,
            warn_stock=warn_stock,
            is_valid=is_valid
        )
        
        db.add(new_sku)
        db.commit()
        db.refresh(new_sku)
        
        logger.info(f"成功创建SKU: {sku_code} (ID: {new_sku.sku_id})")
        return {
            "success": True,
            "message": f"SKU {sku_code} 创建成功",
            "sku_id": new_sku.sku_id
        }
        
    except ValueError as e:
        logger.error(f"SKU创建参数错误: {str(e)}")
        return {
            "success": False,
            "message": f"参数错误: {str(e)}",
            "sku_id": None
        }
    except IntegrityError as e:
        db.rollback()
        logger.error(f"SKU创建数据库错误: {str(e)}")
        return {
            "success": False,
            "message": "SKU编码重复，请检查型号、颜色、码数组合",
            "sku_id": None
        }
    except Exception as e:
        db.rollback()
        logger.error(f"SKU创建未知错误: {str(e)}")
        return {
            "success": False,
            "message": f"系统错误: {str(e)}",
            "sku_id": None
        }

def update_sku(
    db: Session,
    sku_id: int,
    **kwargs
) -> Dict[str, Any]:
    """
    更新SKU信息
    
    Args:
        db (Session): 数据库会话
        sku_id (int): SKU ID
        **kwargs: 可更新的字段（unit_price, current_stock, warn_stock, is_valid）
        
    Returns:
        Dict[str, Any]: 包含操作结果的字典
            - success (bool): 操作是否成功
            - message (str): 操作结果消息
    """
    try:
        # 查找SKU
        sku = db.query(SKU).filter(SKU.sku_id == sku_id).first()
        if not sku:
            return {
                "success": False,
                "message": f"SKU ID {sku_id} 不存在"
            }
        
        # 验证可更新字段
        allowed_fields = ['unit_price', 'current_stock', 'warn_stock', 'is_valid']
        for field, value in kwargs.items():
            if field not in allowed_fields:
                continue
                
            if field == 'unit_price' and value < 0:
                raise ValueError("拿货单价不能为负数")
            elif field in ['current_stock', 'warn_stock'] and value < 0:
                raise ValueError(f"{field} 不能为负数")
                
            setattr(sku, field, value)
        
        sku.update_time = datetime.utcnow()
        db.commit()
        
        logger.info(f"成功更新SKU: {sku.sku_code} (ID: {sku_id})")
        return {
            "success": True,
            "message": f"SKU {sku.sku_code} 更新成功"
        }
        
    except ValueError as e:
        logger.error(f"SKU更新参数错误: {str(e)}")
        return {
            "success": False,
            "message": f"参数错误: {str(e)}"
        }
    except Exception as e:
        db.rollback()
        logger.error(f"SKU更新未知错误: {str(e)}")
        return {
            "success": False,
            "message": f"系统错误: {str(e)}"
        }

def get_sku_by_code(db: Session, sku_code: str) -> Optional[SKU]:
    """
    根据SKU编码查询SKU
    
    Args:
        db (Session): 数据库会话
        sku_code (str): SKU编码
        
    Returns:
        Optional[SKU]: SKU对象或None
    """
    return db.query(SKU).filter(SKU.sku_code == sku_code, SKU.is_valid == True).first()

def get_all_skus(db: Session, include_invalid: bool = False) -> List[SKU]:
    """
    获取所有SKU列表
    
    Args:
        db (Session): 数据库会话
        include_invalid (bool): 是否包含失效SKU，默认False
        
    Returns:
        List[SKU]: SKU列表
    """
    query = db.query(SKU)
    if not include_invalid:
        query = query.filter(SKU.is_valid == True)
    return query.all()

def check_stock_warnings(db: Session) -> List[SKU]:
    """
    检查库存预警SKU
    
    Args:
        db (Session): 数据库会话
        
    Returns:
        List[SKU]: 库存低于预警值的SKU列表
    """
    return db.query(SKU).filter(
        SKU.current_stock < SKU.warn_stock,
        SKU.is_valid == True,
        SKU.current_stock >= 0
    ).all()

def import_skus_from_excel(db: Session, file_path: str) -> Dict[str, Any]:
    """
    从Excel文件批量导入SKU
    
    Args:
        db (Session): 数据库会话
        file_path (str): Excel文件路径
        
    Returns:
        Dict[str, Any]: 导入结果统计
            - success (bool): 是否成功
            - total (int): 总记录数
            - imported (int): 成功导入数
            - failed (int): 失败数
            - errors (List[str]): 错误信息列表
    """
    try:
        # 读取Excel文件
        df = pd.read_excel(file_path)
        
        total = len(df)
        imported = 0
        failed = 0
        errors = []
        
        for index, row in df.iterrows():
            try:
                # 提取必要字段
                model = str(row.get('型号', '')).strip()
                color = str(row.get('颜色', '')).strip()
                size = str(row.get('码数', '')).strip()
                unit_price = float(row.get('单价', 0))
                current_stock = int(row.get('库存', 0))
                warn_stock = int(row.get('预警值', 30))
                
                result = create_sku(
                    db=db,
                    model=model,
                    color=color,
                    size=size,
                    unit_price=unit_price,
                    current_stock=current_stock,
                    warn_stock=warn_stock
                )
                
                if result['success']:
                    imported += 1
                else:
                    failed += 1
                    errors.append(f"第{index+2}行: {result['message']}")
                    
            except Exception as e:
                failed += 1
                errors.append(f"第{index+2}行: 数据格式错误 - {str(e)}")
        
        return {
            "success": True,
            "total": total,
            "imported": imported,
            "failed": failed,
            "errors": errors
        }
        
    except Exception as e:
        logger.error(f"Excel导入错误: {str(e)}")
        return {
            "success": False,
            "total": 0,
            "imported": 0,
            "failed": 0,
            "errors": [f"文件读取错误: {str(e)}"]
        }

def export_skus_to_excel(db: Session, file_path: str) -> Dict[str, Any]:
    """
    导出SKU到Excel文件
    
    Args:
        db (Session): 数据库会话
        file_path (str): 输出文件路径
        
    Returns:
        Dict[str, Any]: 导出结果
            - success (bool): 是否成功
            - message (str): 结果消息
            - count (int): 导出记录数
    """
    try:
        skus = get_all_skus(db)
        
        # 转换为DataFrame
        data = []
        for sku in skus:
            data.append({
                'SKU_ID': sku.sku_id,
                'SKU编码': sku.sku_code,
                '型号': sku.model,
                '颜色': sku.color,
                '码数': sku.size,
                '单价': sku.unit_price,
                '当前库存': sku.current_stock,
                '预警值': sku.warn_stock,
                '生效状态': '是' if sku.is_valid else '否',
                '创建时间': sku.create_time,
                '更新时间': sku.update_time
            })
        
        df = pd.DataFrame(data)
        df.to_excel(file_path, index=False)
        
        return {
            "success": True,
            "message": f"成功导出 {len(data)} 条SKU记录到 {file_path}",
            "count": len(data)
        }
        
    except Exception as e:
        logger.error(f"Excel导出错误: {str(e)}")
        return {
            "success": False,
            "message": f"导出失败: {str(e)}",
            "count": 0
        }