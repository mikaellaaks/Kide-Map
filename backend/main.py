from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import uvicorn

from database import EventModel, CategoryModel, get_db_session, init_db
from schemas import EventResponse, CategoryResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Kide Events API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/events", response_model=list[EventResponse])
async def get_events(db: AsyncSession = Depends(get_db_session)) -> list[EventResponse]:
    result = await db.execute(
        select(EventModel).where(
            EventModel.longitude.isnot(None),
            EventModel.latitude.isnot(None),
        )
    )
    return [EventResponse.model_validate(row) for row in result.scalars().all()]


@app.get("/events/bounding-box", response_model=list[EventResponse])
async def get_events_in_bbox(
    minLat: float,
    maxLat: float,
    minLng: float,
    maxLng: float,
    db: AsyncSession = Depends(get_db_session),
) -> list[EventResponse]:
    result = await db.execute(
        select(EventModel).where(
            EventModel.latitude >= minLat,
            EventModel.latitude <= maxLat,
            EventModel.longitude >= minLng,
            EventModel.longitude <= maxLng,
        )
    )
    return [EventResponse.model_validate(row) for row in result.scalars().all()]


@app.get("/events/city/{city}", response_model=list[EventResponse])
async def get_events_by_city(
    city: str,
    db: AsyncSession = Depends(get_db_session),
) -> list[EventResponse]:
    result = await db.execute(select(EventModel).where(EventModel.city == city))
    return [EventResponse.model_validate(row) for row in result.scalars().all()]


@app.get("/events/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: str,
    db: AsyncSession = Depends(get_db_session),
) -> EventResponse:
    event = await db.get(EventModel, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return EventResponse.model_validate(event)

@app.get("/categories", response_model=list[CategoryResponse])
async def get_categories(db: AsyncSession = Depends(get_db_session)) -> list[CategoryResponse]:
    result = await db.execute(
        select(CategoryModel).order_by(
            CategoryModel.ordering_number.asc(),
            CategoryModel.name_fi.asc(),
        )
    )
    return [CategoryResponse.model_validate(row) for row in result.scalars().all()]

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)