"""
AI模特图生成API端点 - 提供RESTful接口

提供FastAPI路由来处理AI图片生成请求
"""

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import os
import tempfile

from app.core.database import get_db
from app.services.aimodel_service import ai_model_service

router = APIRouter(prefix="/api/ai", tags=["AI模特图生成"])

@router.post("/generate/single")
async def generate_single_ai_image(
    reference_image: UploadFile = File(...),
    template_type: str = Form(...),
    product_model: str = Form(...),
    color: str = Form(None),
    pose: str = Form(None),
    background: str = Form(None),
    output_dir: str = Form("./output/ai_images")
):
    """
    生成单张AI模特图片
    
    Args:
        reference_image (UploadFile): 参考商品图文件
        template_type (str): 模板类型 (main_product/scene_detail/multi_color)
        product_model (str): 商品型号
        color (str, optional): 颜色
        pose (str, optional): 姿势
        background (str, optional): 背景
        output_dir (str): 输出目录
        
    Returns:
        JSONResponse: 生成结果
    """
    try:
        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
            content = await reference_image.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        # 调用AI服务生成图片
        result = ai_model_service.generate_single_image(
            reference_image=temp_file_path,
            template_type=template_type,
            product_model=product_model,
            color=color,
            pose=pose,
            background=background,
            output_dir=output_dir
        )
        
        # 清理临时文件
        os.unlink(temp_file_path)
        
        return JSONResponse(content=result)
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": f"图片生成失败: {str(e)}"}
        )

@router.post("/generate/batch")
async def generate_batch_ai_images(
    reference_image: UploadFile = File(...),
    template_type: str = Form("multi_color"),
    product_model: str = Form(...),
    colors: str = Form(...),  # JSON数组字符串
    pose: str = Form("正面站立"),
    background: str = Form("白底背景"),
    output_dir: str = Form("./output/ai_images")
):
    """
    批量生成AI模特图片（批量换色）
    
    Args:
        reference_image (UploadFile): 参考商品图文件
        template_type (str): 模板类型 (默认multi_color)
        product_model (str): 商品型号
        colors (str): 颜色列表JSON字符串，如 ["黑", "蓝", "红"]
        pose (str): 统一姿势
        background (str): 统一背景
        output_dir (str): 输出目录
        
    Returns:
        JSONResponse: 批量生成结果
    """
    try:
        import json
        colors_list = json.loads(colors)
        
        if not isinstance(colors_list, list) or len(colors_list) == 0:
            raise ValueError("colors必须是包含至少一个颜色的JSON数组")
        
        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
            content = await reference_image.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        # 调用AI服务批量生成图片
        result = ai_model_service.generate_batch_images(
            reference_image=temp_file_path,
            template_type=template_type,
            product_model=product_model,
            colors=colors_list,
            pose=pose,
            background=background,
            output_dir=output_dir
        )
        
        # 清理临时文件
        os.unlink(temp_file_path)
        
        return JSONResponse(content=result)
        
    except json.JSONDecodeError:
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": "colors参数格式错误，必须是有效的JSON数组"}
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": f"批量生成失败: {str(e)}"}
        )

@router.get("/templates")
async def get_prompt_templates():
    """
    获取所有提示词模板
    
    Returns:
        JSONResponse: 模板列表
    """
    templates = ai_model_service.get_prompt_templates()
    return JSONResponse(content=templates)

@router.get("/poses")
async def get_pose_options():
    """
    获取支持的姿势选项
    
    Returns:
        JSONResponse: 姿势选项列表
    """
    poses = ai_model_service.get_pose_options()
    return JSONResponse(content={"poses": poses})

@router.get("/backgrounds")
async def get_background_options():
    """
    获取支持的背景选项
    
    Returns:
        JSONResponse: 背景选项列表
    """
    backgrounds = ai_model_service.get_background_options()
    return JSONResponse(content={"backgrounds": backgrounds})