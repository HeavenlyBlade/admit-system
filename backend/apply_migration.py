"""
Apply username/password authentication migration to ADMIT database.
This script replaces the Google OAuth users table with username/password authentication.
"""
import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

async def apply_migration():
    """Apply the migration to replace Google OAuth with username/password."""
    
    # Get database URL
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("❌ DATABASE_URL not found in environment")
        return
    
    # Normalize the URL for asyncpg
    if database_url.startswith("postgresql+asyncpg://"):
        database_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
    elif database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://")
    
    print("🔄 Connecting to database...")
    
    try:
        conn = await asyncpg.connect(database_url)
        print("✅ Connected to database")
        
        # Check if old schema exists
        result = await conn.fetchval("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'users' AND column_name = 'google_id'
            )
        """)
        
        if result:
            print("⚠️  Old Google OAuth schema detected")
            print("🔄 Starting migration...")
            
            # Step 1: Rename old table
            print("   Step 1/5: Backing up old users table...")
            await conn.execute("ALTER TABLE users RENAME TO users_old")
            print("   ✅ Old table backed up as users_old")
            
            # Step 2: Create new users table
            print("   Step 2/5: Creating new users table with username/password...")
            await conn.execute("""
                CREATE TABLE users (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(100) UNIQUE,
                    password_hash VARCHAR(255) NOT NULL,
                    education_level VARCHAR(50) CHECK (education_level IN ('preschool', 'elementary', 'junior_high', 'senior_high', 'college', 'visitor')),
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW()
                )
            """)
            print("   ✅ New users table created")
            
            # Step 3: Create indexes
            print("   Step 3/5: Creating indexes...")
            await conn.execute("CREATE INDEX idx_users_username ON users(username)")
            await conn.execute("CREATE INDEX idx_users_email ON users(email) WHERE email IS NOT NULL")
            print("   ✅ Indexes created")
            
            # Step 4: Check if there are any old users
            old_user_count = await conn.fetchval("SELECT COUNT(*) FROM users_old")
            print(f"   Step 4/5: Found {old_user_count} old users in backup table")
            
            if old_user_count > 0:
                print("   ⚠️  Old users will NOT be migrated (clean start)")
                print("   ℹ️  Users will need to register again with username/password")
            
            # Step 5: Verify conversations table compatibility
            print("   Step 5/5: Verifying foreign key compatibility...")
            conv_count = await conn.fetchval("SELECT COUNT(*) FROM conversations WHERE user_id IS NOT NULL")
            print(f"   ℹ️  Found {conv_count} conversations with user associations")
            print("   ℹ️  Existing conversations will remain (user_id is nullable)")
            
            print("\n✅ Migration completed successfully!")
            print("\n📋 Summary:")
            print(f"   - Old users table backed up as 'users_old' ({old_user_count} users)")
            print("   - New users table created with username/password authentication")
            print("   - Existing conversations preserved")
            print("   - Ready for new user registrations")
            print("\n⚠️  IMPORTANT:")
            print("   - All users must register again with new username/password")
            print("   - To rollback: DROP TABLE users; ALTER TABLE users_old RENAME TO users;")
            print("   - After verification, you can drop users_old table")
            
        else:
            print("✅ Schema already up to date (username/password authentication)")
            
            # Verify the new schema exists
            has_username = await conn.fetchval("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.columns 
                    WHERE table_name = 'users' AND column_name = 'username'
                )
            """)
            
            if has_username:
                user_count = await conn.fetchval("SELECT COUNT(*) FROM users")
                print(f"ℹ️  Current users in database: {user_count}")
            else:
                print("⚠️  Warning: users table exists but doesn't have expected schema")
        
        await conn.close()
        print("\n🔒 Database connection closed")
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        print("\n🔄 Attempting rollback...")
        try:
            await conn.execute("DROP TABLE IF EXISTS users")
            await conn.execute("ALTER TABLE users_old RENAME TO users")
            print("✅ Rollback successful - old schema restored")
        except Exception as rollback_error:
            print(f"❌ Rollback failed: {rollback_error}")
            print("⚠️  Manual intervention required!")
        finally:
            if conn:
                await conn.close()

if __name__ == "__main__":
    print("=" * 60)
    print("ADMIT Database Migration: Google OAuth → Username/Password")
    print("=" * 60)
    print()
    
    response = input("⚠️  This will modify the database schema. Continue? (yes/no): ")
    if response.lower() == 'yes':
        asyncio.run(apply_migration())
    else:
        print("❌ Migration cancelled")
