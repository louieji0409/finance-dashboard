from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Date,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


# ---------------------------------------------------------------------------
# Upload batches -- one per file upload
# ---------------------------------------------------------------------------
class UploadBatch(Base):
    __tablename__ = "upload_batches"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(500), nullable=False)
    upload_date = Column(DateTime, default=datetime.utcnow)
    period_year = Column(Integer, nullable=False)
    period_month = Column(Integer, nullable=False)
    row_count = Column(Integer, default=0)
    status = Column(String(50), default="uploaded")

    transactions = relationship("Transaction", back_populates="batch")


# ---------------------------------------------------------------------------
# Individual transactions
# ---------------------------------------------------------------------------
class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("upload_batches.id"), nullable=False)
    date = Column(Date, nullable=False)
    description = Column(Text, nullable=False)
    amount = Column(Float, nullable=False)
    category = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    batch = relationship("UploadBatch", back_populates="transactions")
