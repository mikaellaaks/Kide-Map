import uvicorn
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

@app.get("/events", response_model=list[EventResponse])
async def get_events(db: AsyncSession = Depends(get_db_session)) -> list[EventResponse]:
    """Fetch all events from the database with valid coordinates."""
    result = await db.execute(
        select(EventModel).where(
            EventModel.longitude.isnot(None),
            EventModel.latitude.isnot(None)
        ))

    return result.scalars().all()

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
    return result.scalars().all()
    

@app.get("/events/{event_id}", response_model=EventResponse)
async def get_event(event_id: str, db: AsyncSession = Depends(get_db_session)) -> EventResponse:
    """Fetch a single event by its ID."""
    event = await db.get(EventModel, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    
    return event

@app.get("/events/city/{city}", response_model=list[EventResponse])
async def get_events_by_city(city: str, db: AsyncSession = Depends(get_db_session)) -> list[EventResponse]:
    """Fetch all events for a specific city."""
    result = await db.execute(select(EventModel).where(EventModel.city == city))
    return result.scalars().all()



if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
