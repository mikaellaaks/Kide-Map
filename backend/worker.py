import logging
import asyncio

from backend.database import AsyncSessionLocal, init_db
from backend.sync import sync_kide_events

logger = logging.getLogger(__name__)
SYNC_INTERVAL_SECONDS = 20

async def main():

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler()]
    )

    logger.info("Starting Kide events sync...")
    await init_db()

    while True:
        try:
            async with AsyncSessionLocal() as db:
                await sync_kide_events(db)
            logger.info(f"Sync completed.")

        except Exception as e:
            logger.exception(f"Error during sync: {e}")

        logger.info(f"Waiting for {SYNC_INTERVAL_SECONDS} seconds before next sync")
        await asyncio.sleep(SYNC_INTERVAL_SECONDS)

if __name__ == "__main__":
    asyncio.run(main())