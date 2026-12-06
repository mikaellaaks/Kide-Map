from sqlalchemy import Column, ForeignKey, String, Float, Integer, DateTime, Index, Boolean, Table
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from pathlib import Path
from typing import AsyncGenerator

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_FILE = DATA_DIR / "events.db"
DATABASE_URL = f"sqlite+aiosqlite:///{DB_FILE.as_posix()}"

engine = create_async_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class EventModel(Base):
    __tablename__ = "events"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description_fi = Column(String, nullable=True)
    description_en = Column(String, nullable=True)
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
    date_sales_from = Column(DateTime(timezone=True), nullable=True)
    date_sales_until = Column(DateTime(timezone=True), nullable=True)
    date_modified = Column(DateTime(timezone=True), nullable=True, index=True)
    
    # Pricing (Extracted in cents/EUR)
    min_price = Column(Integer, default=0)
    max_price = Column(Integer, default=0)

    # Sales Status
    sales_started = Column(Boolean, default=False)
    sales_ended = Column(Boolean, default=False)
    sales_ongoing = Column(Boolean, default=False)
    sales_paused = Column(Boolean, default=False)

    # Ticket status
    has_free_inventory_items = Column(Boolean, default=False)
    has_inventory_items = Column(Boolean, default=False)
    availability = Column(Integer, default=0)

    # Composite Index for Bounding-Box Map Queries
    __table_args__ = (
        Index("idx_coordinates", "latitude", "longitude"),
    )

# Many-to-Many relationship with categories
event_categories = Table(
    "event_categories",
    Base.metadata,
    Column("event_id", String, ForeignKey("events.id", ondelete="CASCADE"), primary_key=True),
    Column("category_id", String, ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True),
)

class CategoryModel(Base):
    __tablename__ = "categories"

    id = Column(String, primary_key=True, index=True)
    name_fi = Column(String, nullable=False)
    name_en = Column(String, nullable=False)
    ordering_number = Column(Integer, default=0)

async def init_db():
    """Initializes the database by creating all tables defined in the models."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency function to provide a database session for FastAPI routes."""
    async with AsyncSessionLocal() as session:
        yield session

