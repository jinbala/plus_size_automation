"""
飞书Webhook API端点 - 接收飞书群消息事件

提供FastAPI路由来处理飞书Webhook回调
"""

from fastapi import APIRouter, Request, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.feishu_service import handle_feishu_webhook_event

router = APIRouter(prefix="/api/feishu", tags=["飞书集成"])

@router.post("/webhook")
async def feishu_webhook(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    飞书Webhook回调接口
    
    接收飞书群@机器人的消息事件，并触发自动化处理流程
    
    Args:
        request (Request): FastAPI请求对象
        db (Session): 数据库会话
        
    Returns:
        dict: 处理结果
    """
    try:
        # 获取原始事件数据
        event_data = await request.json()
        
        # 处理事件
        result = handle_feishu_webhook_event(db, event_data)
        
        if result["success"]:
            return {"status": "success", "message": "事件处理成功"}
        else:
            # 返回成功状态给飞书，避免重复重试
            # 实际错误通过日志记录和群消息通知
            return {"status": "processed_with_error", "message": result["message"]}
            
    except Exception as e:
        # 记录错误但返回成功状态给飞书
        # 避免飞书因收到错误响应而重复发送事件
        print(f"Webhook处理异常: {str(e)}")
        return {"status": "error_handled", "message": "已记录错误"}

# 为了兼容性，也提供一个简单的验证接口
@router.get("/verify")
async def verify_webhook():
    """
    验证Webhook URL是否可达
    """
    return {"status": "ok", "message": "飞书Webhook服务正常运行"}