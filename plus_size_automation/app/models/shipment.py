from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from .base import Base, TimestampMixin

class Shipment(Base, TimestampMixin):
    __tablename__ = "shipments"
    
    ship_id = Column(Integer, primary_key=True, index=True)
    ship_code = Column(String, unique=True, nullable=False, index=True)
    report_user = Column(String, nullable=False)
    model = Column(String, nullable=False, index=True)
    color = Column(String, nullable=False, index=True)
    size = Column(String, nullable=False, index=True)
    ship_num = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    total_price = Column(Float, nullable=False)
    stock_status = Column(String, nullable=False)  # 扣减成功/扣减失败
    bill_status = Column(String, nullable=False)   # 待生成账单/已生成账单
    ship_time = Column(DateTime, nullable=False)
    remark = Column(String, default="")