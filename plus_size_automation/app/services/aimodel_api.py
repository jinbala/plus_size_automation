"""
即梦AI开放API封装模块

功能包括：
- 单张图片生成
- 批量图片生成  
- 图片修改（局部修改、换背景、换色）
- 完整的异常处理和重试机制

所有配置参数从环境变量读取，不硬编码敏感信息
"""

import requests
import json
import time
import base64
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import logging
import os

from app.core.config import settings

# 配置日志
logger = logging.getLogger(__name__)

class JimengAIAPI:
    """即梦AI API客户端封装类"""
    
    def __init__(self):
        """初始化即梦AI API客户端"""
        self.api_key = settings.JIMENG_API_KEY
        self.api_secret = settings.JIMENG_API_SECRET
        
        # 即梦AI API基础URL
        self.base_url = "https://api.jimeng.ai/v1"
        
        # 验证必要配置
        if not self.api_key or not self.api_secret:
            logger.warning("即梦AI API_KEY或API_SECRET未配置，AI功能将无法使用")
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """
        获取认证请求头
        
        Returns:
            Dict[str, str]: 包含认证信息的请求头
        """
        return {
            "Authorization": f"Bearer {self.api_key}:{self.api_secret}",
            "Content-Type": "application/json"
        }
    
    def _make_api_request(
        self, 
        method: str, 
        endpoint: str, 
        **kwargs
    ) -> Dict[str, Any]:
        """
        执行即梦AI API请求（带重试机制）
        
        Args:
            method (str): HTTP方法（GET/POST/PUT等）
            endpoint (str): API端点（如"/image/generate"）
            **kwargs: 其他requests参数
            
        Returns:
            Dict[str, Any]: API响应数据
            
        Raises:
            Exception: API调用失败时抛出异常
        """
        max_retries = 3
        retry_count = 0
        url = self.base_url + endpoint
        
        while retry_count < max_retries:
            try:
                # 设置认证headers
                headers = kwargs.get("headers", {})
                headers.update(self._get_auth_headers())
                kwargs["headers"] = headers
                
                # 执行请求
                response = requests.request(method, url, **kwargs)
                
                # 检查HTTP状态码
                if response.status_code >= 400:
                    response.raise_for_status()
                
                # 解析JSON响应
                data = response.json()
                
                # 检查API业务错误
                if data.get("code") != 0 and data.get("code") is not None:
                    error_msg = data.get("message", "未知错误")
                    logger.error(f"即梦AI API业务错误: {error_msg} (code: {data.get('code')})")
                    raise Exception(f"即梦AI API错误: {error_msg}")
                
                return data
                
            except requests.exceptions.RequestException as e:
                retry_count += 1
                if retry_count >= max_retries:
                    logger.error(f"即梦AI API请求失败（已重试{max_retries}次）: {str(e)}")
                    raise Exception(f"网络错误: {str(e)}")
                else:
                    logger.warning(f"即梦AI API请求失败，第{retry_count}次重试: {str(e)}")
                    time.sleep(2 ** retry_count)  # 指数退避
                    
            except Exception as e:
                # 非网络错误直接抛出
                logger.error(f"即梦AI API调用失败: {str(e)}")
                raise
    
    def _encode_image_to_base64(self, image_path: str) -> str:
        """
        将本地图片文件编码为base64字符串
        
        Args:
            image_path (str): 图片文件路径
            
        Returns:
            str: base64编码的图片字符串
            
        Raises:
            FileNotFoundError: 图片文件不存在
            Exception: 编码失败
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")
        
        try:
            with open(image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                return encoded_string
        except Exception as e:
            logger.error(f"图片编码失败: {str(e)}")
            raise Exception(f"图片编码失败: {str(e)}")
    
    def generate_image(
        self,
        prompt: str,
        reference_image: Optional[str] = None,
        width: int = 1024,
        height: int = 1024,
        num_images: int = 1,
        style: str = "realistic"
    ) -> Dict[str, Any]:
        """
        生成AI模特图片
        
        Args:
            prompt (str): 提示词
            reference_image (Optional[str]): 参考图片路径（商品图）
            width (int): 图片宽度，默认1024
            height (int): 图片高度，默认1024  
            num_images (int): 生成图片数量，默认1
            style (str): 风格，"realistic"（写实）或"artistic"（艺术）
            
        Returns:
            Dict[str, Any]: 生成结果
                - success (bool): 是否成功
                - images (List[str]): 生成的图片URL列表
                - message (str): 结果消息
        """
        try:
            # 准备请求参数
            payload = {
                "prompt": prompt,
                "width": width,
                "height": height,
                "num_images": num_images,
                "style": style
            }
            
            # 如果提供了参考图片，添加到请求中
            if reference_image:
                encoded_image = self._encode_image_to_base64(reference_image)
                payload["reference_image"] = encoded_image
            
            # 调用API
            response = self._make_api_request("POST", "/image/generate", json=payload)
            
            # 提取生成的图片URL
            images = response.get("data", {}).get("images", [])
            
            if not images:
                return {
                    "success": False,
                    "images": [],
                    "message": "图片生成失败：未返回有效图片"
                }
            
            logger.info(f"成功生成 {len(images)} 张图片")
            return {
                "success": True,
                "images": images,
                "message": f"成功生成 {len(images)} 张图片"
            }
            
        except Exception as e:
            logger.error(f"图片生成失败: {str(e)}")
            return {
                "success": False,
                "images": [],
                "message": f"图片生成失败: {str(e)}"
            }
    
    def batch_generate_images(
        self,
        image_configs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        批量生成AI模特图片
        
        Args:
            image_configs (List[Dict[str, Any]]): 图片配置列表
                每个配置包含：prompt, reference_image, width, height, style等参数
                
        Returns:
            Dict[str, Any]: 批量生成结果
                - success (bool): 整体是否成功
                - results (List[Dict]): 每张图片的生成结果
                - total_success (int): 成功生成的数量
                - total_failed (int): 失败的数量
        """
        try:
            results = []
            total_success = 0
            total_failed = 0
            
            for i, config in enumerate(image_configs):
                logger.info(f"批量生成第 {i+1}/{len(image_configs)} 张图片")
                
                result = self.generate_image(**config)
                results.append({
                    "config": config,
                    "result": result
                })
                
                if result["success"]:
                    total_success += 1
                else:
                    total_failed += 1
            
            success_rate = total_success / len(image_configs) if image_configs else 0
            logger.info(f"批量生成完成: 成功 {total_success}, 失败 {total_failed}, 成功率 {success_rate:.2%}")
            
            return {
                "success": total_success > 0,  # 只要有成功的就算整体成功
                "results": results,
                "total_success": total_success,
                "total_failed": total_failed
            }
            
        except Exception as e:
            logger.error(f"批量生成失败: {str(e)}")
            return {
                "success": False,
                "results": [],
                "total_success": 0,
                "total_failed": len(image_configs)
            }
    
    def modify_image(
        self,
        original_image: str,
        modification_type: str,
        prompt: str,
        mask_image: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        修改现有图片（局部修改、换背景、换色等）
        
        Args:
            original_image (str): 原始图片路径
            modification_type (str): 修改类型
                - "inpainting": 局部修改（需要mask_image）
                - "background": 换背景
                - "color": 换色
            prompt (str): 修改提示词
            mask_image (Optional[str]): 遮罩图片路径（仅用于局部修改）
            
        Returns:
            Dict[str, Any]: 修改结果
        """
        try:
            # 准备请求参数
            payload = {
                "original_image": self._encode_image_to_base64(original_image),
                "modification_type": modification_type,
                "prompt": prompt
            }
            
            # 如果是局部修改，需要提供遮罩图片
            if modification_type == "inpainting" and mask_image:
                payload["mask_image"] = self._encode_image_to_base64(mask_image)
            
            # 调用API
            response = self._make_api_request("POST", "/image/modify", json=payload)
            
            modified_image = response.get("data", {}).get("image", "")
            
            if not modified_image:
                return {
                    "success": False,
                    "image": "",
                    "message": "图片修改失败：未返回有效图片"
                }
            
            logger.info(f"图片修改成功: {modification_type}")
            return {
                "success": True,
                "image": modified_image,
                "message": "图片修改成功"
            }
            
        except Exception as e:
            logger.error(f"图片修改失败: {str(e)}")
            return {
                "success": False,
                "image": "",
                "message": f"图片修改失败: {str(e)}"
            }
    
    def download_image(self, image_url: str, save_path: str) -> bool:
        """
        下载图片到本地
        
        Args:
            image_url (str): 图片URL
            save_path (str): 保存路径
            
        Returns:
            bool: 下载是否成功
        """
        try:
            # 确保保存目录存在
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            
            response = requests.get(image_url, timeout=30)
            response.raise_for_status()
            
            with open(save_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"图片下载成功: {save_path}")
            return True
            
        except Exception as e:
            logger.error(f"图片下载失败: {str(e)}")
            return False

# 全局即梦AI API实例
jimeng_ai_api = JimengAIAPI()