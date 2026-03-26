"""
即梦AI服务模块 - 实现电商专用的模特图生成逻辑

功能包括：
- 内置电商专用提示词模板
- 批量换色功能
- 自动生成标准化文件名
- 批量下载管理

专为大码女装裤装电商场景优化
"""

import os
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from app.services.aimodel_api import jimeng_ai_api

# 配置日志
logger = logging.getLogger(__name__)

class AIModelService:
    """AI模特图生成服务类"""
    
    def __init__(self):
        """初始化AI模特图服务"""
        # 电商专用提示词模板
        self.prompt_templates = {
            "main_product": {
                "name": "主图白底",
                "description": "电商主图标准，白底高清展示",
                "template": "25岁亚洲大码女性，身高165cm，体重65kg，穿{{商品型号}}大码直筒裤子，正面站立，白底背景，光影均匀，服装褶皱自然，保留裤子面料纹理，高清写实，电商主图标准，细节清晰"
            },
            "scene_detail": {
                "name": "详情场景图", 
                "description": "生活场景展示，增强购买欲望",
                "template": "25岁亚洲大码女性，身高165cm，体重65kg，穿{{商品型号}}大码直筒裤子，{{姿势}}，{{背景}}，光影均匀，服装褶皱自然，保留裤子面料纹理，高清写实，电商详情页标准，细节清晰"
            },
            "multi_color": {
                "name": "多色SKU图",
                "description": "统一模特和场景，仅更换裤子颜色",
                "template": "25岁亚洲大码女性，身高165cm，体重65kg，穿{{商品型号}}大码直筒裤子，{{姿势}}，{{背景}}，光影均匀，服装褶皱自然，保留裤子面料纹理，高清写实，电商主图标准，细节清晰"
            }
        }
        
        # 支持的姿势选项
        self.pose_options = [
            "正面站立",
            "侧面站立", 
            "背面站立",
            "坐姿",
            "行走姿态"
        ]
        
        # 支持的背景选项
        self.background_options = [
            "白底背景",
            "室内家居",
            "户外街景", 
            "咖啡厅",
            "办公室"
        ]
    
    def get_prompt_templates(self) -> Dict[str, Dict[str, str]]:
        """
        获取所有提示词模板
        
        Returns:
            Dict[str, Dict[str, str]]: 模板字典
        """
        return self.prompt_templates
    
    def get_pose_options(self) -> List[str]:
        """
        获取支持的姿势选项
        
        Returns:
            List[str]: 姿势选项列表
        """
        return self.pose_options
    
    def get_background_options(self) -> List[str]:
        """
        获取支持的背景选项
        
        Returns:
            List[str]: 背景选项列表
        """
        return self.background_options
    
    def generate_prompt(
        self,
        template_type: str,
        product_model: str,
        color: Optional[str] = None,
        pose: Optional[str] = None,
        background: Optional[str] = None
    ) -> str:
        """
        根据模板生成完整的提示词
        
        Args:
            template_type (str): 模板类型 ("main_product", "scene_detail", "multi_color")
            product_model (str): 商品型号（如237、238）
            color (Optional[str]): 颜色（用于多色模板）
            pose (Optional[str]): 姿势（用于场景图和多色图）
            background (Optional[str]): 背景（用于场景图和多色图）
            
        Returns:
            str: 完整的提示词
        """
        if template_type not in self.prompt_templates:
            raise ValueError(f"不支持的模板类型: {template_type}")
        
        template = self.prompt_templates[template_type]["template"]
        
        # 替换商品型号
        prompt = template.replace("{{商品型号}}", product_model)
        
        # 处理多色模板
        if template_type == "multi_color":
            if not pose or not background:
                raise ValueError("多色模板需要指定姿势和背景")
            prompt = prompt.replace("{{姿势}}", pose).replace("{{背景}}", background)
        
        # 处理场景图模板
        elif template_type == "scene_detail":
            final_pose = pose or "正面站立"
            final_background = background or "白底背景"
            prompt = prompt.replace("{{姿势}}", final_pose).replace("{{背景}}", final_background)
        
        # 主图模板不需要额外参数
        elif template_type == "main_product":
            pass
        
        return prompt
    
    def generate_single_image(
        self,
        reference_image: str,
        template_type: str,
        product_model: str,
        color: Optional[str] = None,
        pose: Optional[str] = None,
        background: Optional[str] = None,
        output_dir: str = "./output/ai_images"
    ) -> Dict[str, Any]:
        """
        生成单张AI模特图片
        
        Args:
            reference_image (str): 参考商品图路径
            template_type (str): 模板类型
            product_model (str): 商品型号
            color (Optional[str]): 颜色
            pose (Optional[str]): 姿势
            background (Optional[str]): 背景
            output_dir (str): 输出目录
            
        Returns:
            Dict[str, Any]: 生成结果
        """
        try:
            # 生成提示词
            prompt = self.generate_prompt(template_type, product_model, color, pose, background)
            
            # 调用AI API生成图片
            result = jimeng_ai_api.generate_image(
                prompt=prompt,
                reference_image=reference_image,
                width=1024,
                height=1024,
                num_images=1,
                style="realistic"
            )
            
            if not result["success"]:
                return result
            
            # 下载生成的图片
            image_url = result["images"][0]
            filename = self.generate_filename(product_model, color, template_type)
            save_path = os.path.join(output_dir, filename)
            
            if jimeng_ai_api.download_image(image_url, save_path):
                return {
                    "success": True,
                    "image_path": save_path,
                    "message": f"图片生成成功: {save_path}"
                }
            else:
                return {
                    "success": False,
                    "image_path": "",
                    "message": "图片下载失败"
                }
                
        except Exception as e:
            logger.error(f"单张图片生成失败: {str(e)}")
            return {
                "success": False,
                "image_path": "",
                "message": f"图片生成失败: {str(e)}"
            }
    
    def generate_batch_images(
        self,
        reference_image: str,
        template_type: str,
        product_model: str,
        colors: List[str],
        pose: Optional[str] = None,
        background: Optional[str] = None,
        output_dir: str = "./output/ai_images"
    ) -> Dict[str, Any]:
        """
        批量生成AI模特图片（批量换色功能）
        
        Args:
            reference_image (str): 参考商品图路径
            template_type (str): 模板类型（通常使用multi_color）
            product_model (str): 商品型号
            colors (List[str]): 颜色列表
            pose (Optional[str]): 统一姿势
            background (Optional[str]): 统一背景
            output_dir (str): 输出目录
            
        Returns:
            Dict[str, Any]: 批量生成结果
        """
        try:
            if not colors:
                return {
                    "success": False,
                    "results": [],
                    "total_success": 0,
                    "total_failed": 0,
                    "message": "颜色列表不能为空"
                }
            
            # 准备批量配置
            image_configs = []
            for color in colors:
                prompt = self.generate_prompt(template_type, product_model, color, pose, background)
                config = {
                    "prompt": prompt,
                    "reference_image": reference_image,
                    "width": 1024,
                    "height": 1024,
                    "num_images": 1,
                    "style": "realistic"
                }
                image_configs.append(config)
            
            # 调用批量生成API
            batch_result = jimeng_ai_api.batch_generate_images(image_configs)
            
            # 下载生成的图片并重命名
            results = []
            total_success = 0
            total_failed = 0
            
            for i, result_item in enumerate(batch_result["results"]):
                color = colors[i]
                original_result = result_item["result"]
                
                if original_result["success"]:
                    # 下载图片
                    image_url = original_result["images"][0]
                    filename = self.generate_filename(product_model, color, template_type)
                    save_path = os.path.join(output_dir, filename)
                    
                    if jimeng_ai_api.download_image(image_url, save_path):
                        results.append({
                            "color": color,
                            "success": True,
                            "image_path": save_path,
                            "message": "成功"
                        })
                        total_success += 1
                    else:
                        results.append({
                            "color": color,
                            "success": False,
                            "image_path": "",
                            "message": "下载失败"
                        })
                        total_failed += 1
                else:
                    results.append({
                        "color": color,
                        "success": False,
                        "image_path": "",
                        "message": original_result["message"]
                    })
                    total_failed += 1
            
            success_rate = total_success / len(colors) if colors else 0
            logger.info(f"批量生成完成: 成功 {total_success}, 失败 {total_failed}, 成功率 {success_rate:.2%}")
            
            return {
                "success": total_success > 0,
                "results": results,
                "total_success": total_success,
                "total_failed": total_failed,
                "message": f"批量生成完成: 成功 {total_success} 张, 失败 {total_failed} 张"
            }
            
        except Exception as e:
            logger.error(f"批量图片生成失败: {str(e)}")
            return {
                "success": False,
                "results": [],
                "total_success": 0,
                "total_failed": len(colors) if colors else 0,
                "message": f"批量生成失败: {str(e)}"
            }
    
    def generate_filename(
        self,
        product_model: str,
        color: Optional[str],
        template_type: str
    ) -> str:
        """
        生成标准化的文件名
        
        格式：型号-颜色-模板类型-时间戳.jpg
        
        Args:
            product_model (str): 商品型号
            color (Optional[str]): 颜色
            template_type (str): 模板类型
            
        Returns:
            str: 标准化文件名
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        color_part = color if color else "unknown"
        template_part = template_type
        
        filename = f"{product_model}-{color_part}-{template_part}-{timestamp}.jpg"
        # 移除文件名中的非法字符
        filename = "".join(c for c in filename if c.isalnum() or c in ('-', '_', '.'))
        return filename
    
    def modify_existing_image(
        self,
        original_image: str,
        modification_type: str,
        prompt: str,
        mask_image: Optional[str] = None,
        output_dir: str = "./output/modified_images"
    ) -> Dict[str, Any]:
        """
        修改现有AI生成的图片
        
        Args:
            original_image (str): 原始图片路径
            modification_type (str): 修改类型 ("inpainting", "background", "color")
            prompt (str): 修改提示词
            mask_image (Optional[str]): 遮罩图片路径（局部修改时需要）
            output_dir (str): 输出目录
            
        Returns:
            Dict[str, Any]: 修改结果
        """
        try:
            # 调用AI API修改图片
            result = jimeng_ai_api.modify_image(
                original_image=original_image,
                modification_type=modification_type,
                prompt=prompt,
                mask_image=mask_image
            )
            
            if not result["success"]:
                return result
            
            # 下载修改后的图片
            modified_image_url = result["image"]
            original_filename = os.path.basename(original_image)
            name, ext = os.path.splitext(original_filename)
            new_filename = f"{name}_modified_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
            save_path = os.path.join(output_dir, new_filename)
            
            if jimeng_ai_api.download_image(modified_image_url, save_path):
                return {
                    "success": True,
                    "image_path": save_path,
                    "message": f"图片修改成功: {save_path}"
                }
            else:
                return {
                    "success": False,
                    "image_path": "",
                    "message": "修改后图片下载失败"
                }
                
        except Exception as e:
            logger.error(f"图片修改失败: {str(e)}")
            return {
                "success": False,
                "image_path": "",
                "message": f"图片修改失败: {str(e)}"
            }

# 全局AI模特图服务实例
ai_model_service = AIModelService()