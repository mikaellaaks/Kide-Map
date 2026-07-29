import asyncio
import logging

from backend.database.database import AsyncSessionLocal, init_db
from backend.database.sync import sync_kide_events

async def main():

    logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()]
    )

    # Create the database tables if they don't exist
    await init_db()

    # Run the sync function to fetch and upsert events
    async with AsyncSessionLocal() as db:
        await sync_kide_events(db)

if __name__ == "__main__":
    asyncio.run(main())