import asyncio
from app.db.session import SessionLocal as AsyncSessionLocal
from sqlalchemy import select
from app.models.booking import Booking

async def list_bookings():
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Booking))
        for b in result.scalars().all():
            print(f"Booking ID: {b.id}, Resource ID: {b.resource_id}")

if __name__ == "__main__":
    asyncio.run(list_bookings())
