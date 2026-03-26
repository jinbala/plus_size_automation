from fastapi import FastAPI
from app.core.config import settings
from app.models.base import Base
from app.core.database import engine
from app.api.feishu_webhook import router as feishu_router
from app.api.ai_images import router as ai_router

# 创建数据库表
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="大码女装电商全流程自动化效率系统",
    description="Temu平台大码女装（裤子为主）单人运营商家的全流程自动化系统",
    version="1.0.0"
)

# 注册API路由
app.include_router(feishu_router)
app.include_router(ai_router)

@app.get("/")
async def root():
    return {"message": "大码女装电商全流程自动化效率系统 API 正在运行"}