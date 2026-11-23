import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.base import Base


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    scan_id: Mapped[str] = mapped_column(String(36), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False)
    rule_id: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # security, reliability, etc.
    severity: Mapped[str] = mapped_column(String(20), nullable=False)  # critical, high, medium, low
    location: Mapped[str] = mapped_column(String(1024), nullable=False)  # URL or file:line
    evidence: Mapped[str] = mapped_column(Text, nullable=False)  # Redacted snippet
    fix_template_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    why_it_matters: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    suggested_fix: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    disputed: Mapped[bool] = mapped_column(default=False, nullable=False)
    dispute_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    scan: Mapped["Scan"] = relationship("Scan", back_populates="findings")
