import asyncio
import logging
import httpx
from typing import List
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.sqlite import insert as sqlite_upsert
from pydantic import ValidationError

from schemas import KideResponseModel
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

async def upsert_event(db: AsyncSession, data: KideResponseModel) -> bool:
    """Upserts a single event into the database based on the validated KideResponseModel data."""
    prod, comp = data.product, data.company

    values = {
        "id": prod.id,
        "name": prod.name,
        "description": prod.description,
        "company_name": comp.name,
        "media_filename": prod.media_filename,
        "link": f"https://kide.app/events/{prod.id}",
        "place": prod.place,
        "street_address": prod.street_address,
        "city": prod.city,
        "latitude": prod.latitude,
        "longitude": prod.longitude,
        "date_actual_from": prod.date_actual_from,
        "date_actual_until": prod.date_actual_until,
        "date_sales_from": prod.date_sales_from,
        "date_sales_until": prod.date_sales_until,
        "min_price_eur": prod.min_price,
        "max_price_eur": prod.max_price,
        "sales_started": prod.sales_started,
        "sales_ended": prod.sales_ended,
        "sales_ongoing": prod.sales_ongoing,
        "sales_paused": prod.sales_paused,
        "has_free_inventory_items": prod.has_free_inventory_items,
        "has_inventory_items": prod.has_inventory_items,
        "availability": prod.availability
    }

    insert_stmt = sqlite_upsert(EventModel).values(**values)

    # Automatically update all non-primary key fields on conflict
    stmt = insert_stmt.on_conflict_do_update(
        index_elements=['id'],
        set_={
            col.name: insert_stmt.excluded[col.name] for col in EventModel.__table__.columns if not col.primary_key
        }
    )

    await db.execute(stmt)
    logger.info(f"Event upserted: {prod.id}")
    return True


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
        details = await fetch_all_product_details(client, product_ids)

        total_synced = 0
        for detail in details:
            if await upsert_event(db, detail):
                total_synced += 1


        delete_count = await delete_removed_events(db, product_ids)

        total_synced -= delete_count

        await db.commit()
        logger.info(f"Kide sync completed: {total_synced} events updated.")