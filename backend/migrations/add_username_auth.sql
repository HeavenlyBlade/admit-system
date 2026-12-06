-- Database migration: Replace Google OAuth with username/password authentication
-- ADMIT System - December 2026
-- IMPORTANT: Review and test on a backup before applying to production

-- Step 1: Backup existing users table
ALTER TABLE users RENAME TO users_old;

-- Step 2: Create new users table with username/password
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    education_level VARCHAR(50) CHECK (education_level IN ('preschool', 'elementary', 'junior_high', 'senior_high', 'college', 'visitor')),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Step 3: Create index on username for faster lookups
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email) WHERE email IS NOT NULL;

-- Step 4: Migrate existing Google OAuth users (if any) with placeholder passwords
-- Note: These users will need to register again or be manually migrated
-- Uncomment the following if you want to preserve old user IDs (not recommended for clean start):

-- INSERT INTO users (id, username, email, password_hash, created_at, updated_at)
-- SELECT 
--     id, 
--     COALESCE(email, 'user' || id::text),  -- Use email as username, or generate one
--     email,
--     '$2b$12$placeholder_hash_needs_reset',  -- Placeholder - user must reset/register
--     created_at,
--     last_login
-- FROM users_old;

-- Step 5: Update sequence if data was migrated
-- SELECT setval('users_id_seq', (SELECT MAX(id) FROM users));

-- Step 6: Verify conversations foreign key still works
-- The conversations table has user_id as nullable, so existing conversations
-- without users will remain intact. New conversations will link to new user IDs.

-- Step 7: Drop old table after verification (DO NOT run until you've verified everything works)
-- DROP TABLE users_old;

-- ROLLBACK INSTRUCTIONS:
-- If something goes wrong before dropping users_old:
-- 1. DROP TABLE users;
-- 2. ALTER TABLE users_old RENAME TO users;
-- 3. All conversations will still reference the old user IDs correctly
