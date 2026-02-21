from sqlalchemy import Column, DateTime, Index, Numeric, String
from sqlalchemy.dialects.postgresql import UUID

from src.database import Base


class Activity(Base):
    __tablename__ = "activities"

    event_id = Column(UUID(as_uuid=True), primary_key=True)
    merchant_id = Column(String, nullable=False)
    event_timestamp = Column(DateTime, nullable=False)
    product = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    amount = Column(Numeric(18, 2), nullable=False, default=0)
    status = Column(String, nullable=False)
    channel = Column(String, nullable=False)
    region = Column(String, nullable=False)
    merchant_tier = Column(String, nullable=False)

    __table_args__ = (
        Index("ix_activities_status", "status"),
        Index("ix_activities_product", "product"),
        Index("ix_activities_merchant_id", "merchant_id"),
        Index("ix_activities_product_status", "product", "status"),
    )
