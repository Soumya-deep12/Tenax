import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.future import select

from app.core.config import settings
from app.db.base import *  # This registers ALL models in SQLAlchemy
from app.models.company import Company
from app.models.role import Role, Permission

async def backfill_roles():
    engine = create_async_engine(settings.SQLALCHEMY_DATABASE_URI, echo=False)
    SessionLocal = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    
    async with SessionLocal() as db:
        # Get all companies
        result = await db.execute(select(Company))
        companies = result.scalars().all()
        
        # Ensure permissions exist
        perm_names = ["order_food", "book_games_table", "book_meeting_room"]
        perms = {}
        for pname in perm_names:
            result_p = await db.execute(select(Permission).where(Permission.name == pname))
            perm = result_p.scalar_one_or_none()
            if not perm:
                perm = Permission(name=pname)
                db.add(perm)
                await db.commit()
                await db.refresh(perm)
            perms[pname] = perm
            
        for company in companies:
            # Check if they have roles
            result_r = await db.execute(select(Role).where(Role.company_id == company.id))
            roles = result_r.scalars().all()
            if not roles:
                print(f"Adding roles for {company.name}")
                role_employee = Role(name="Employee", company_id=company.id)
                role_employee.permissions.extend([perms["order_food"], perms["book_games_table"]])
                
                role_manager = Role(name="Manager", company_id=company.id)
                role_manager.permissions.extend([perms["order_food"], perms["book_games_table"], perms["book_meeting_room"]])
                
                role_hr = Role(name="HR", company_id=company.id)
                role_hr.permissions.extend([perms["order_food"], perms["book_games_table"], perms["book_meeting_room"]])

                db.add_all([role_employee, role_manager, role_hr])
                await db.commit()
        
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(backfill_roles())
