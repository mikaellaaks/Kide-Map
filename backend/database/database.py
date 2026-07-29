from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, DateTime, Index
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
PATH = "backend/data"
DATABASE_URL = f"sqlite+aiosqlite:///{PATH}/events.db"

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class EventModel(Base):
    __tablename__ = "events"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    company_name = Column(String, nullable=True)
    media_filename = Column(String, nullable=True)
    link = Column(String, nullable=True)

    # Location
    place = Column(String, nullable=True)
    street_address = Column(String, nullable=True)
    city = Column(String, nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    # Timing
    date_actual_from = Column(DateTime(timezone=True), nullable=False, index=True)
    date_actual_until = Column(DateTime(timezone=True), nullable=False)
    
    # Pricing (Extracted in cents/EUR)
    min_price_eur = Column(Integer, default=0)
    max_price_eur = Column(Integer, default=0)

    # Composite Index for Bounding-Box Map Queries
    __table_args__ = (
        Index("idx_coordinates", "latitude", "longitude"),
    )


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)