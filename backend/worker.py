import asyncio
import logging
import sys

from database import AsyncSessionLocal, init_db
from sync import sync_kide_events

logger = logging.getLogger(__name__)
SYNC_INTERVAL_SECONDS = 300


async def run_sync() -> None:
    try:
        async with AsyncSessionLocal() as db:
            await sync_kide_events(db)
        logger.info("Sync completed.")
    except Exception as e:
        logger.exception(f"Error during sync: {e}")


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler()],
    )

    logger.info("Starting Kide events sync...")
    await init_db()

    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        logger.info("Running sync once.")
        await run_sync()
        logger.info("Sync completed. Exiting.")
        return

    while True:
        await run_sync()
        logger.info(f"Waiting for {SYNC_INTERVAL_SECONDS} seconds before next sync")
        await asyncio.sleep(SYNC_INTERVAL_SECONDS)


if __name__ == "__main__":
    asyncio.run(main())