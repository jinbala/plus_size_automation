"""
飞书开放平台API封装模块

功能包括：
- access_token自动获取和刷新
- 群机器人消息接收与发送
- 多维表格数据同步
- 完整的异常处理和重试机制

所有配置参数从环境变量读取，不硬编码敏感信息
"""

import requests
import json
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging

from app.core.config import settings

# 配置日志
logger = logging.getLogger(__name__)

class FeishuAPI:
    """飞书API客户端封装类"""
    
    def __init__(self):
        """初始化飞书API客户端"""
        self.app_id = settings.FEISHU_APP_ID
        self.app_secret = settings.FEISHU_APP_SECRET
        self.webhook_url = settings.FEISHU_WEBHOOK_URL
        self.bitable_app_token = settings.FEISHU_BITABLE_APP_TOKEN
        
        # token缓存和过期时间
        self.access_token = None
        self.token_expire_time = None
        
        # 验证必要配置
        if not self.app_id or not self.app_secret:
            logger.warning("飞书APP_ID或APP_SECRET未配置，部分功能可能无法使用")
    
    def _get_access_token(self) -> str:
        """
        获取飞书access_token（带缓存和自动刷新）
        
        Returns:
            str: 有效的access_token
            
        Raises:
            Exception: 获取token失败时抛出异常
        """
        # 检查缓存token是否有效（提前5分钟过期以确保安全）
        if (self.access_token and 
            self.token_expire_time and 
            datetime.utcnow() < self.token_expire_time - timedelta(minutes=5)):
            return self.access_token
        
        # 构造获取token的请求
        url = "https://open.feishu.cn/open-apis/auth/v3/app_access_token/internal"
        headers = {"Content-Type": "application/json; charset=utf-8"}
        payload = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if data.get("code") != 0:
                raise Exception(f"获取access_token失败: {data.get('msg', '未知错误')}")
            
            self.access_token = data["app_access_token"]
            # 设置过期时间为当前时间 + 有效期（秒） - 缓冲时间
            expire_in = data.get("expire", 7200)  # 默认2小时
            self.token_expire_time = datetime.utcnow() + timedelta(seconds=expire_in - 300)
            
            logger.info("成功获取新的飞书access_token")
            return self.access_token
            
        except requests.exceptions.RequestException as e:
            logger.error(f"网络请求错误获取access_token: {str(e)}")
            raise Exception(f"网络错误: {str(e)}")
        except Exception as e:
            logger.error(f"获取access_token失败: {str(e)}")
            raise
    
    def _make_api_request(
        self, 
        method: str, 
        url: str, 
        **kwargs
    ) -> Dict[str, Any]:
        """
        执行飞书API请求（带token自动刷新和重试机制）
        
        Args:
            method (str): HTTP方法（GET/POST/PUT等）
            url (str): API端点URL
            **kwargs: 其他requests参数
            
        Returns:
            Dict[str, Any]: API响应数据
            
        Raises:
            Exception: API调用失败时抛出异常
        """
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                # 获取有效的access_token
                access_token = self._get_access_token()
                
                # 设置默认headers
                headers = kwargs.get("headers", {})
                headers.update({
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json; charset=utf-8"
                })
                kwargs["headers"] = headers
                
                # 执行请求
                response = requests.request(method, url, **kwargs)
                
                # 检查HTTP状态码
                if response.status_code == 401:
                    # token过期，清除缓存并重试
                    self.access_token = None
                    self.token_expire_time = None
                    retry_count += 1
                    logger.warning(f"access_token过期，第{retry_count}次重试")
                    continue
                elif response.status_code >= 400:
                    response.raise_for_status()
                
                # 解析JSON响应
                data = response.json()
                
                # 检查飞书API业务错误码
                if data.get("code") != 0:
                    error_msg = data.get("msg", "未知错误")
                    logger.error(f"飞书API业务错误: {error_msg} (code: {data.get('code')})")
                    raise Exception(f"飞书API错误: {error_msg}")
                
                return data
                
            except requests.exceptions.RequestException as e:
                retry_count += 1
                if retry_count >= max_retries:
                    logger.error(f"飞书API请求失败（已重试{max_retries}次）: {str(e)}")
                    raise Exception(f"网络错误: {str(e)}")
                else:
                    logger.warning(f"飞书API请求失败，第{retry_count}次重试: {str(e)}")
                    time.sleep(1)  # 等待1秒后重试
                    
            except Exception as e:
                # 非网络错误直接抛出
                logger.error(f"飞书API调用失败: {str(e)}")
                raise
    
    def send_group_message(
        self, 
        message: str, 
        at_user_id: Optional[str] = None,
        chat_id: Optional[str] = None
    ) -> bool:
        """
        发送飞书群消息（支持@用户）
        
        Args:
            message (str): 消息内容
            at_user_id (Optional[str]): 要@的用户ID（open_id）
            chat_id (Optional[str]): 群聊ID，如果使用webhook则不需要
            
        Returns:
            bool: 发送是否成功
        """
        try:
            # 如果配置了webhook_url，优先使用webhook发送
            if self.webhook_url:
                webhook_data = {"msg_type": "text", "content": {"text": message}}
                response = requests.post(
                    self.webhook_url, 
                    json=webhook_data, 
                    timeout=10
                )
                response.raise_for_status()
                logger.info("通过webhook发送群消息成功")
                return True
            
            # 如果没有webhook，使用群消息API（需要chat_id）
            if not chat_id:
                logger.error("缺少chat_id，无法发送群消息")
                return False
            
            url = "https://open.feishu.cn/open-apis/im/v1/messages"
            content = {"text": message}
            
            # 如果需要@用户，添加at字段
            if at_user_id:
                content["mentions"] = [{"type": "user", "key": at_user_id}]
            
            payload = {
                "receive_id": chat_id,
                "msg_type": "text",
                "content": json.dumps(content, ensure_ascii=False)
            }
            
            params = {"receive_id_type": "chat_id"}
            self._make_api_request("POST", url, json=payload, params=params)
            logger.info("通过API发送群消息成功")
            return True
            
        except Exception as e:
            logger.error(f"发送群消息失败: {str(e)}")
            return False
    
    def parse_mention_message(self, message_event: Dict[str, Any]) -> Dict[str, Any]:
        """
        解析飞书群@机器人的消息事件
        
        Args:
            message_event (Dict[str, Any]): 飞书消息事件对象
            
        Returns:
            Dict[str, Any]: 解析结果
                - success (bool): 是否为有效的@机器人消息
                - message_text (str): 消息文本内容
                - sender_id (str): 发送者ID（open_id）
                - sender_name (str): 发送者昵称
                - chat_id (str): 群聊ID
        """
        try:
            # 验证事件类型
            if message_event.get("header", {}).get("event_type") != "im.message.receive_v1":
                return {"success": False, "error": "非消息事件"}
            
            event = message_event.get("event", {})
            message = event.get("message", {})
            
            # 验证消息类型为文本
            if message.get("message_type") != "text":
                return {"success": False, "error": "非文本消息"}
            
            # 获取消息内容
            content_str = message.get("content", "{}")
            content = json.loads(content_str)
            message_text = content.get("text", "").strip()
            
            # 检查是否@了机器人（简单检查，实际应检查mentions字段）
            # 在实际部署中，应该验证mentions字段包含机器人ID
            if not message_text:
                return {"success": False, "error": "消息内容为空"}
            
            # 获取发送者信息
            sender_id = event.get("sender", {}).get("sender_id", {}).get("open_id", "")
            sender_name = event.get("sender", {}).get("sender_name", "未知用户")
            chat_id = event.get("message", {}).get("chat_id", "")
            
            if not sender_id or not chat_id:
                return {"success": False, "error": "缺少发送者或群聊信息"}
            
            return {
                "success": True,
                "message_text": message_text,
                "sender_id": sender_id,
                "sender_name": sender_name,
                "chat_id": chat_id
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"解析消息内容JSON失败: {str(e)}")
            return {"success": False, "error": "消息格式错误"}
        except Exception as e:
            logger.error(f"解析飞书消息事件失败: {str(e)}")
            return {"success": False, "error": f"解析失败: {str(e)}"}
    
    def write_bitable_record(
        self, 
        table_id: str, 
        fields: Dict[str, Any]
    ) -> bool:
        """
        向飞书多维表格写入记录
        
        Args:
            table_id (str): 表格ID
            fields (Dict[str, Any]): 字段数据
            
        Returns:
            bool: 写入是否成功
        """
        if not self.bitable_app_token:
            logger.warning("未配置飞书多维表格APP_TOKEN，跳过数据同步")
            return False
        
        try:
            url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{self.bitable_app_token}/tables/{table_id}/records"
            payload = {"fields": fields}
            self._make_api_request("POST", url, json=payload)
            logger.info(f"成功向多维表格写入记录: {table_id}")
            return True
            
        except Exception as e:
            logger.error(f"写入多维表格失败: {str(e)}")
            return False
    
    def read_bitable_records(
        self, 
        table_id: str, 
        page_size: int = 100
    ) -> List[Dict[str, Any]]:
        """
        从飞书多维表格读取记录
        
        Args:
            table_id (str): 表格ID
            page_size (int): 每页记录数，默认100
            
        Returns:
            List[Dict[str, Any]]: 记录列表
        """
        if not self.bitable_app_token:
            logger.warning("未配置飞书多维表格APP_TOKEN，无法读取数据")
            return []
        
        try:
            url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{self.bitable_app_token}/tables/{table_id}/records"
            params = {"page_size": page_size}
            response = self._make_api_request("GET", url, params=params)
            
            records = response.get("data", {}).get("items", [])
            logger.info(f"成功从多维表格读取 {len(records)} 条记录: {table_id}")
            return records
            
        except Exception as e:
            logger.error(f"读取多维表格失败: {str(e)}")
            return []
    
    def update_bitable_record(
        self, 
        table_id: str, 
        record_id: str, 
        fields: Dict[str, Any]
    ) -> bool:
        """
        更新飞书多维表格记录
        
        Args:
            table_id (str): 表格ID
            record_id (str): 记录ID
            fields (Dict[str, Any]): 要更新的字段
            
        Returns:
            bool: 更新是否成功
        """
        if not self.bitable_app_token:
            logger.warning("未配置飞书多维表格APP_TOKEN，跳过数据同步")
            return False
        
        try:
            url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{self.bitable_app_token}/tables/{table_id}/records/{record_id}"
            payload = {"fields": fields}
            self._make_api_request("PUT", url, json=payload)
            logger.info(f"成功更新多维表格记录: {record_id}")
            return True
            
        except Exception as e:
            logger.error(f"更新多维表格失败: {str(e)}")
            return False

# 全局飞书API实例
feishu_api = FeishuAPI()