import json
import asyncio
import logging
from typing import Iterable, List
import httpx
from pydantic import ValidationError
from sqlalchemy import delete, select, insert
from sqlalchemy.dialects.sqlite import insert as sqlite_upsert
from sqlalchemy.ext.asyncio import AsyncSession

from cleaner import normalize_localized_descriptions
from database import EventModel, CategoryModel, event_categories
from schemas import EventDate, EventResponse, KideResponseModel

KIDE_LIST_URL = "https://api.kide.app/api/products"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://kide.app/",
}

logger = logging.getLogger(__name__)


async def get_all_products(client: httpx.AsyncClient) -> list[EventDate]:
    response = await client.get(KIDE_LIST_URL, params={"productType": 1})
    if response.status_code != 200:
        logger.error(f"Failed to fetch product IDs: {response.status_code}")
        return []

    raw_data = response.json()
    model_data = raw_data.get("model", [])
    products = [EventDate(**item) for item in model_data]
    logger.info(f"Total unique product IDs fetched: {len(products)}")
    return products


async def fetch_product_detail(
    client: httpx.AsyncClient,
    product_id: str,
    semaphore: asyncio.Semaphore,
) -> KideResponseModel | None:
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


async def fetch_all_product_details(
    client: httpx.AsyncClient,
    product_ids: Iterable[str],
    max_concurrent: int = 10,
) -> List[KideResponseModel]:
    semaphore = asyncio.Semaphore(max_concurrent)
    ordered_ids = sorted(product_ids)
    tasks = [fetch_product_detail(client, pid, semaphore) for pid in ordered_ids]

    results = await asyncio.gather(*tasks, return_exceptions=True)
    valid_results = [res for res in results if isinstance(res, KideResponseModel)]
    logger.info(f"Fetched details for {len(valid_results)} products.")
    return valid_results


def _reconcile_prices(detail: KideResponseModel, min_price: int, max_price: int) -> tuple[int, int]:
    prices = [
        v.price_per_item
        for v in (detail.variants or [])
        if v.price_per_item is not None and v.price_per_item > 0
    ]
    if prices:
        variant_min = min(prices)
        variant_max = max(prices)
        if min_price == 0 and variant_min > 0:
            min_price = variant_min
        if max_price < variant_max:
            max_price = variant_max
    return min_price, max_price

def _parse_category_names(raw_name: str | dict | None) -> tuple[str | None, str | None]:
    if not raw_name:
        return None, None

    data: str | dict | None
    if isinstance(raw_name, str):
        stripped = raw_name.strip()
        if not stripped:
            return None, None
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            data = stripped
    else:
        data = raw_name

    name_fi: str | None = None
    name_en: str | None = None

    if isinstance(data, dict):
        if isinstance(data.get("fi"), str) and data["fi"].strip():
            name_fi = data["fi"].strip()
        if isinstance(data.get("en"), str) and data["en"].strip():
            name_en = data["en"].strip()

        if not name_fi and not name_en:
            for val in data.values():
                if isinstance(val, str) and val.strip():
                    cleaned = val.strip()
                    name_fi = cleaned
                    name_en = cleaned
                    break
    elif isinstance(data, str):
        cleaned = data.strip()
        if cleaned:
            name_fi = cleaned
            name_en = cleaned

    if name_fi and not name_en:
        name_en = name_fi
    elif name_en and not name_fi:
        name_fi = name_en

    return name_fi, name_en


async def _sync_event_categories(db: AsyncSession, details: List[KideResponseModel]) -> int:
    category_map: dict[str, dict[str, object]] = {}
    links: set[tuple[str, str]] = set()
    event_ids_in_batch: set[str] = set()

    for detail in details:
        event_id = detail.product.id
        event_ids_in_batch.add(event_id)

        for cat in detail.categories or []:
            links.add((event_id, cat.id))
            name_fi, name_en = _parse_category_names(cat.name)
            category_map[cat.id] = {
                "id": cat.id,
                "name_fi": name_fi,
                "name_en": name_en,
                "ordering_number": cat.ordering_number,
            }

    if not category_map:
        return 0

    cat_values = list(category_map.values())
    cat_insert = sqlite_upsert(CategoryModel).values(cat_values)
    cat_update_cols = {
        col: cat_insert.excluded[col]
        for col in ("name_fi", "name_en", "ordering_number")
    }
    cat_stmt = cat_insert.on_conflict_do_update(
        index_elements=["id"],
        set_=cat_update_cols,
        where=(
            (CategoryModel.ordering_number != cat_insert.excluded.ordering_number)
            | (CategoryModel.name_fi.is_distinct_from(cat_insert.excluded.name_fi))
            | (CategoryModel.name_en.is_distinct_from(cat_insert.excluded.name_en))
        ),
    )
    await db.execute(cat_stmt)

    if event_ids_in_batch:
        await db.execute(
            delete(event_categories).where(event_categories.c.event_id.in_(event_ids_in_batch))
        )
    if links:
        link_values = [{"event_id": eid, "category_id": cid} for eid, cid in links]
        await db.execute(insert(event_categories).values(link_values))

    return len(cat_values)

async def bulk_upsert_event(db: AsyncSession, details: List[KideResponseModel]) -> int:
    if not details:
        return 0

    validated_events: list[EventResponse] = []
    for detail in details:
        product_data = detail.product.model_dump()
        fi_desc, en_desc = normalize_localized_descriptions(product_data.pop("description", None))
        min_p, max_p = _reconcile_prices(
            detail,
            product_data.get("min_price", 0),
            product_data.get("max_price", 0),
        )
        product_data["min_price"] = min_p
        product_data["max_price"] = max_p

        event_dto = EventResponse(
            **product_data,
            description_fi=fi_desc,
            description_en=en_desc,
            company_name=detail.company.name,
            link=f"https://kide.app/events/{detail.product.id}",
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
        set_=update_cols,
    )
    await db.execute(stmt)
    logger.info(f"Upserted {len(values_to_upsert)} events into the database.")

    await _sync_event_categories(db, details)

    return len(values_to_upsert)


async def delete_removed_events(db: AsyncSession, new_product_ids: set[str]) -> int:
    existing_ids_result = await db.execute(select(EventModel.id))
    existing_ids = set(existing_ids_result.scalars().all())
    ids_to_delete = existing_ids - new_product_ids

    if ids_to_delete:
        delete_stmt = delete(EventModel).where(EventModel.id.in_(ids_to_delete))
        await db.execute(delete_stmt)

    return len(ids_to_delete)


def filter_events_by_modified_date(
    new_events: list[EventDate],
    current_events: list[EventDate],
) -> list[EventDate]:
    current_event_dict = {event.id: event.date_modified for event in current_events}
    filtered_events: list[EventDate] = []

    for new_event in new_events:
        current_modified_date = current_event_dict.get(new_event.id)
        if current_modified_date is None or (
            new_event.date_modified and new_event.date_modified > current_modified_date
        ):
            filtered_events.append(new_event)

    logger.info(f"Filtered events: {len(filtered_events)} out of {len(new_events)} are new or updated.")
    return filtered_events


async def sync_kide_events(db: AsyncSession) -> None:
    client_timeout = httpx.Timeout(10.0, connect=5.0)

    async with httpx.AsyncClient(headers=HEADERS, timeout=client_timeout) as client:
        new_events = await get_all_products(client)
        if not new_events:
            logger.warning("No product IDs fetched; aborting sync.")
            return

        all_new_product_ids = {event.id for event in new_events}

        current_events_result = await db.execute(select(EventModel.id, EventModel.date_modified))
        current_events = [EventDate(id=row[0], date_modified=row[1]) for row in current_events_result.fetchall()]

        filtered_products = filter_events_by_modified_date(new_events, current_events)
        products_to_update = {event.id for event in filtered_products}
        details = await fetch_all_product_details(client, products_to_update)

        upserted_count = await bulk_upsert_event(db, details)
        deleted_count = await delete_removed_events(db, all_new_product_ids)

        await db.commit()
        logger.info(f"Sync completed: {upserted_count} events upserted, {deleted_count} events deleted.")