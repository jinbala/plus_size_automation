from sqlalchemy import Column, Integer, String, Float, Boolean, UniqueConstraint
from .base import Base, TimestampMixin

class SKU(Base, TimestampMixin):
    __tablename__ = "skus"
    
    sku_id = Column(Integer, primary_key=True, index=True)
    sku_code = Column(String, unique=True, nullable=False, index=True)
    model = Column(String, nullable=False, index=True)
    color = Column(String, nullable=False, index=True)
    size = Column(String, nullable=False, index=True)
    unit_price = Column(Float, nullable=False)
    current_stock = Column(Integer, nullable=False, default=0)
    warn_stock = Column(Integer, nullable=False, default=30)
    is_valid = Column(Boolean, nullable=False, default=True)
    
    __table_args__ = (
        UniqueConstraint('model', 'color', 'size', name='uq_model_color_size'),
    )