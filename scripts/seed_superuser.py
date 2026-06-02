import asyncio
import logging
from sqlalchemy.future import select

from app.db.session import SessionLocal
from app.models.superuser import Superuser
from app.core.security import get_password_hash

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def seed_superuser():
    async with SessionLocal() as db:
        # Check if superuser already exists
        result = await db.execute(select(Superuser))
        existing_su = result.scalar_one_or_none()
        
        if existing_su:
            logger.info("Superuser already exists! Aborting creation to enforce singleton rule.")
            return

        logger.info("Creating the singleton platform superuser...")
        su = Superuser(
            email="admin@workctrl.com",
            hashed_password=get_password_hash("soumyadeep0849")
        )
        db.add(su)
        await db.commit()
        
        logger.info("Successfully created superuser admin@workctrl.com")

if __name__ == "__main__":
    asyncio.run(seed_superuser())
