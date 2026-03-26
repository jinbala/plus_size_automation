from sqlalchemy import Column, Integer, String, DateTime
from .base import Base, TimestampMixin

class OperationLog(Base, TimestampMixin):
    __tablename__ = "operation_logs"
    
    log_id = Column(Integer, primary_key=True, index=True)
    operate_time = Column(DateTime, nullable=False)
    operate_user = Column(String, nullable=False)
    operate_type = Column(String, nullable=False)  # 拿货上报、库存扣减、账单生成、SKU更新、异常处理
    operate_content = Column(String, nullable=False)
    relate_id = Column(String, default="")
    operate_status = Column(String, nullable=False)  # 成功/失败
    error_msg = Column(String, default="")