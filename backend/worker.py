import logging
import asyncio
import sys

from database import AsyncSessionLocal, init_db
from sync import sync_kide_events

logger = logging.getLogger(__name__)
SYNC_INTERVAL_SECONDS = 300 # 5 minutes

async def run_sync():
    """Runs the Kide events synchronization process."""
    try:
        async with AsyncSessionLocal() as db:
            await sync_kide_events(db)
        logger.info(f"Sync completed.")
    
    except Exception as e:
        logger.exception(f"Error during sync: {e}")

async def main():
    """Main entry point for the Kide events synchronization script."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler()]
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