from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from schemas import EventResponse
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


@app.get("/events", response_model=list[EventResponse])
async def get_events(db: AsyncSession = Depends(get_db_session)) -> list[EventResponse]:
    """Fetch all events from the database with valid coordinates."""
    result = await db.execute(
        select(EventModel).where(
            EventModel.longitude.isnot(None),
            EventModel.latitude.isnot(None)
        ))

    events = result.scalars().all()
    return [EventResponse.model_validate(event) for event in events]

@app.get("/events/bounding-box", response_model=list[EventResponse])
async def get_events_in_bbox(
    minLat: float,
    maxLat: float,
    minLng: float,
    maxLng: float,
    db: AsyncSession = Depends(get_db_session)
):
    result = await db.execute(
        select(EventModel).where(
            EventModel.latitude >= minLat,
            EventModel.latitude <= maxLat,
            EventModel.longitude >= minLng,
            EventModel.longitude <= maxLng
        )
    )
    events = result.scalars().all()
    return [EventResponse.model_validate(event) for event in events]

@app.get("/events/{event_id}", response_model=EventResponse)
async def get_event(event_id: str, db: AsyncSession = Depends(get_db_session)) -> EventResponse:
    """Fetch a single event by its ID."""
    result = await db.execute(select(EventModel).where(EventModel.id == event_id))
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    
    return EventResponse.model_validate(event)

@app.get("/events/{city}", response_model=list[EventResponse])
async def get_events_by_city(city: str, db: AsyncSession = Depends(get_db_session)) -> list[EventResponse]:
    """Fetch all events for a specific city."""
    result = await db.execute(select(EventModel).where(EventModel.city == city))
    events = result.scalars().all()
    return [EventResponse.model_validate(event) for event in events]


