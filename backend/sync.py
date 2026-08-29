import asyncio
import logging
import httpx
from typing import List
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.sqlite import insert as sqlite_upsert
from pydantic import ValidationError

from schemas import KideResponseModel, EventResponse
from database import EventModel

KIDE_LIST_URL = "https://api.kide.app/api/products"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://kide.app/",
}

logger = logging.getLogger(__name__)


async def get_all_product_ids(client: httpx.AsyncClient) -> set[str]:
    """Get all unique product IDs from the Kide API."""

    response = await client.get(KIDE_LIST_URL, params={"productType": 1})
    if response.status_code != 200:
        logger.error(f"Failed to fetch product IDs: {response.status_code}")
        return set()

    raw_data = response.json()
    model_data = raw_data.get("model", [])
    product_ids = {item.get("id") for item in model_data}

    logger.info(f"Total unique product IDs fetched: {len(product_ids)}")
    return product_ids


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

async def fetch_all_product_details(client: httpx.AsyncClient, product_ids: set[str], max_concurrent: int = 10) -> List[KideResponseModel]:
    """Concurrently fetches details for a list of product IDs."""
    semaphore = asyncio.Semaphore(max_concurrent)
    tasks = [fetch_product_detail(client, pid, semaphore) for pid in product_ids]

    results = await asyncio.gather(*tasks, return_exceptions=True)
    valid_results =  [res for res in results if isinstance(res, KideResponseModel)]
    logger.info(f"Fetched details for {len(valid_results)} products.")
    return valid_results

async def bulk_upsert_event(db: AsyncSession, details: List[KideResponseModel]) -> int:
    """Upserts a single event into the database based on the validated KideResponseModel data."""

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
    existing_ids = {row[0] for row in existing_ids_result.fetchall()}

    ids_to_delete = existing_ids - new_product_ids

    if ids_to_delete:
        delete_stmt = delete(EventModel).where(EventModel.id.in_(ids_to_delete))
        await db.execute(delete_stmt)
        logger.info(f"Deleted {len(ids_to_delete)} events no longer present in Kide API.")
        await db.commit()

    else:
        logger.info("No events to delete; all existing events are still present in Kide API.")

    return len(ids_to_delete)

async def sync_kide_events(db: AsyncSession) -> None:
    """Main orchestrator function for syncing Kide API events into the database."""
    client_timeout = httpx.Timeout(10.0, connect=5.0)

    async with httpx.AsyncClient(headers=HEADERS, timeout=client_timeout) as client:
        product_ids = await get_all_product_ids(client)

        if not product_ids:
            logger.warning("No product IDs fetched; aborting sync.")
            return

        details = await fetch_all_product_details(client, product_ids)

        upserted_count = await bulk_upsert_event(db, details)
        deleted_count = await delete_removed_events(db, product_ids)

        await db.commit()
        logger.info(f"Sync completed: {upserted_count} events upserted, {deleted_count} events deleted.")