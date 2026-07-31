from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from database import get_db_session, EventModel


app = FastAPI(title="Kide Events API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "Welcome to the Kide Events API!"}


@app.get("/events")
async def get_events(db: AsyncSession = Depends(get_db_session)):
    """Fetch all events from the database with valid coordinates."""
    result = await db.execute(
        select(EventModel).where(
            EventModel.longitude.isnot(None),
            EventModel.latitude.isnot(None)
        ))

    events = result.scalars().all()
    return events


@app.get("/events/{event_id}")
async def get_event(event_id: str, db: AsyncSession = Depends(get_db_session)):
    """Fetch a single event by its ID."""
    result = await db.execute(select(EventModel).where(EventModel.id == event_id))
    event = result.scalar_one_or_none()
    if event is None:
        return {"error": "Event not found"}
    return event


@app.get("/events/{city}")
async def get_events_by_city(city: str, db: AsyncSession = Depends(get_db_session)):
    """Fetch all events for a specific city."""
    result = await db.execute(select(EventModel).where(EventModel.city == city))
    events = result.scalars().all()
    return events


@app.get("/events/bounding-box")
async def get_events_by_bounding_box(
    min_lat: float,
    max_lat: float,
    min_lon: float,
    max_lon: float,
    db: AsyncSession = Depends(get_db_session)
):
    """Fetch events within a specified bounding box."""
    result = await db.execute(
        select(EventModel).where(
            EventModel.latitude.between(min_lat, max_lat),
            EventModel.longitude.between(min_lon, max_lon)
        )
    )
    events = result.scalars().all()
    return events