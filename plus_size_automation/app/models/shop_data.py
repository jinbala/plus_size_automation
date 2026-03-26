from sqlalchemy import Column, Integer, Float, Date, UniqueConstraint
from .base import Base, TimestampMixin

class ShopData(Base, TimestampMixin):
    __tablename__ = "shop_data"
    
    data_id = Column(Integer, primary_key=True, index=True)
    data_date = Column(Date, unique=True, nullable=False, index=True)
    total_view = Column(Integer, nullable=False)
    total_visitor = Column(Integer, nullable=False)
    pay_buyer_num = Column(Integer, nullable=False)
    pay_rate = Column(Float, nullable=False)
    pay_order_num = Column(Integer, nullable=False)
    goods_view = Column(Integer, nullable=False)
    goods_visitor = Column(Integer, nullable=False)
    goods_pay_rate = Column(Float, nullable=False)
    shop_view = Column(Integer, nullable=False)