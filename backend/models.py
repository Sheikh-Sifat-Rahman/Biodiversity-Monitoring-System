from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class WildlifeLog(Base):
    __tablename__ = "wildlife_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    generic_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    specific_species: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    image_path: Mapped[str] = mapped_column(String(512), nullable=False)
