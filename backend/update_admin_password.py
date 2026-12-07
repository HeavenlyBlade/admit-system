"""
Update admin password in database to meet new security requirements.
Run with: python update_admin_password.py
"""
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from db.database import get_db
from models.schemas import AdminUser
from auth.jwt_handler import hash_password

async def update_admin_password():
    """Update admin password from admin123 to Admin123."""
    # Get database session
    async for db in get_db():
        try:
            # Find admin user
            result = await db.execute(
                select(AdminUser).where(AdminUser.username == "admin")
            )
            admin = result.scalars().first()
            
            if not admin:
                print("❌ Admin user not found in database")
                return
            
            # Hash new password
            new_password = "Admin123"
            new_hash = hash_password(new_password)
            
            # Update password
            admin.password_hash = new_hash
            await db.commit()
            
            print("✅ Admin password updated successfully!")
            print(f"   Username: admin")
            print(f"   New password: {new_password}")
            print("   (8+ chars, uppercase, number - meets security requirements)")
            
        except Exception as e:
            await db.rollback()
            print(f"❌ Error updating password: {e}")
        finally:
            await db.close()
            break

if __name__ == "__main__":
    print("=" * 60)
    print("Updating Admin Password")
    print("=" * 60)
    asyncio.run(update_admin_password())
    print("=" * 60)
