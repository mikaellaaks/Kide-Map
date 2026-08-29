import asyncio
import datetime
import logging
import httpx
from typing import List
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.sqlite import insert as sqlite_upsert
from pydantic import ValidationError

from schemas import KideResponseModel, EventResponse, EventDate
from database import EventModel

KIDE_LIST_URL = "https://api.kide.app/api/products"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://kide.app/",
}

logger = logging.getLogger(__name__)



async def get_all_products(client: httpx.AsyncClient) -> list[EventDate]:
    """Get all unique product IDs from the Kide API."""

    response = await client.get(KIDE_LIST_URL, params={"productType": 1})
    if response.status_code != 200:
        logger.error(f"Failed to fetch product IDs: {response.status_code}")
        return []

    raw_data = response.json()
    model_data = raw_data.get("model", [])
    products = [EventDate(**item) for item in model_data]

    logger.info(f"Total unique product IDs fetched: {len(products)}")
    return products


async def fetch_product_detail(client: httpx.AsyncClient, product_id: str, semaphore: asyncio.Semaphore) -> KideResponseModel | None:
    """Fetches details for a single product ID."""
    async with semaphore:
        url = f"{KIDE_LIST_URL}/{product_id}"
        response = await client.get(url)
        logger.info(f"Fetching details for product {product_id}")

        if response.status_code != 200:
            logger.error(f"Failed to fetch details for product {product_id}: {response.status_code}")
            return None

        raw_data = response.json()
        try:
            return KideResponseModel.model_validate(raw_data.get("model", {}))

        except ValidationError:
            logger.exception(f"Validation failed for product {product_id}")
            return None

async def fetch_all_product_details(client: httpx.AsyncClient, product_ids: list[str], max_concurrent: int = 10) -> List[KideResponseModel]:
    """Concurrently fetches details for a list of product IDs."""

    semaphore = asyncio.Semaphore(max_concurrent)
    tasks = [fetch_product_detail(client, pid, semaphore) for pid in product_ids]

    results = await asyncio.gather(*tasks, return_exceptions=True)
    valid_results =  [res for res in results if isinstance(res, KideResponseModel)]
    logger.info(f"Fetched details for {len(valid_results)} products.")
    return valid_results

async def bulk_upsert_event(db: AsyncSession, details: List[KideResponseModel]) -> int:
    """Upserts events into the database based on the validated KideResponseModel data."""

    if not details:
        return 0

    validated_events: list[EventResponse] = []

    for detail in details:
        product, company = detail.product, detail.company

        event_dto = EventResponse(
            **product.model_dump(),
            company_name=company.name,
            link=f"https://kide.app/events/{product.id}",
        )
        validated_events.append(event_dto)

    values_to_upsert = [event.model_dump(by_alias=False) for event in validated_events]
    
    insert_stmt = sqlite_upsert(EventModel).values(values_to_upsert)
    update_cols = {
        col: insert_stmt.excluded[col]
        for col in values_to_upsert[0].keys()
        if col != "id"
    }

    stmt = insert_stmt.on_conflict_do_update(
        index_elements=["id"],
        set_=update_cols
    )

    await db.execute(stmt)
    logger.info(f"Upserted {len(values_to_upsert)} events into the database.")
    return len(values_to_upsert)

async def delete_removed_events(db: AsyncSession, new_product_ids: set[str]) -> int:
    """Deletes events from the database that are no longer present in the Kide API."""

    existing_ids_result = await db.execute(select(EventModel.id))
    existing_ids = set(existing_ids_result.scalars().all())

    ids_to_delete = existing_ids - new_product_ids

    if ids_to_delete:
        delete_stmt = delete(EventModel).where(EventModel.id.in_(ids_to_delete))
        await db.execute(delete_stmt)

    return len(ids_to_delete)

async def sync_kide_events(db: AsyncSession) -> None:
    """Main orchestrator function for syncing Kide API events into the database."""
    client_timeout = httpx.Timeout(10.0, connect=5.0)

    async with httpx.AsyncClient(headers=HEADERS, timeout=client_timeout) as client:
        new_events = await get_all_products(client)

        if not new_events:
            logger.warning("No product IDs fetched; aborting sync.")
            return

        all_new_product_ids = {event.id for event in new_events}

        current_events_result = await db.execute(select(EventModel.id, EventModel.date_modified))
        current_events = [EventDate(id=row[0], date_modified=row[1]) for row in current_events_result.fetchall()]

        # Filter new events to only include those that are either new or have a more recent modification date than existing events
        filtered_products = filter_events_by_modified_date(new_events, current_events)
        
        products_to_update = {event.id for event in filtered_products}
        details = await fetch_all_product_details(client, products_to_update)

        upserted_count = await bulk_upsert_event(db, details)
        deleted_count = await delete_removed_events(db, all_new_product_ids)

        await db.commit()
        logger.info(f"Sync completed: {upserted_count} events upserted, {deleted_count} events deleted.")


def filter_events_by_modified_date(new_events: list[EventDate], current_events: list[EventDate]) -> list[EventDate]:
    """Filters new events to only include those that are either new or have a more recent modification date than existing events."""

    current_event_dict = {event.id: event.date_modified for event in current_events}
    filtered_events = []

    for new_event in new_events:
        current_modified_date = current_event_dict.get(new_event.id)

        if current_modified_date is None or (new_event.date_modified and new_event.date_modified > current_modified_date):
            filtered_events.append(new_event)

    logger.info(f"Filtered events: {len(filtered_events)} out of {len(new_events)} are new or updated.")
    return filtered_events