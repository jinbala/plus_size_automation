from sqlalchemy import Column, Integer, String, Float, DateTime
from .base import Base, TimestampMixin

class Bill(Base, TimestampMixin):
    __tablename__ = "bills"
    
    bill_id = Column(Integer, primary_key=True, index=True)
    bill_code = Column(String, unique=True, nullable=False, index=True)
    bill_cycle = Column(String, nullable=False)  # YYYY-MM-DD (日) / YYYY-MM-DD 至 YYYY-MM-DD (周)
    report_user = Column(String, nullable=False, index=True)
    total_ship_num = Column(Integer, nullable=False)
    total_ship_price = Column(Float, nullable=False)
    bill_status = Column(String, nullable=False)  # 已生成/已归档
    detail_link = Column(String, default="")