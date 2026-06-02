import asyncio
from sqlalchemy import delete
from app.db.session import SessionLocal as AsyncSessionLocal
from app.models.booking import Booking
from app.models.resource import Resource

async def clear_old_data():
    async with AsyncSessionLocal() as db:
        # Delete bookings first to avoid foreign key constraint errors
        await db.execute(delete(Booking))
        # Then delete resources
        await db.execute(delete(Resource))
        await db.commit()
        print("Cleared old resources and bookings.")

if __name__ == "__main__":
    asyncio.run(clear_old_data())
