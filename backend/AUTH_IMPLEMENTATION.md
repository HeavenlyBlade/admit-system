# ADMIT Authentication System Implementation

## Overview

The ADMIT backend has been successfully migrated from Google OAuth to username/password authentication. This document describes the implementation, API endpoints, and usage instructions.

---

## Changes Summary

### Database Schema Changes

**Old Schema (Google OAuth):**
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    google_id VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    avatar_url VARCHAR(512),
    created_at TIMESTAMP DEFAULT NOW(),
    last_login TIMESTAMP DEFAULT NOW()
);
```

**New Schema (Username/Password):**
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    education_level VARCHAR(50) CHECK (education_level IN 
        ('preschool', 'elementary', 'junior_high', 'senior_high', 'college', 'visitor')),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email) WHERE email IS NOT NULL;
```

**Migration:**
- Old `users` table backed up as `users_old` (5 users preserved)
- Existing conversations remain intact (user_id is nullable)
- 6 conversations with user associations preserved

---

## API Endpoints

### 1. POST /api/auth/register

Register a new user account.

**Request:**
```json
{
  "username": "studentname",
  "password": "securepassword",
  "email": "student@sacli.edu.ph"  // optional
}
```

**Response (201 Created):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "studentname",
    "email": "student@sacli.edu.ph",
    "education_level": null,
    "created_at": "2026-12-19T10:00:00Z"
  }
}
```

**Validation:**
- Username: 3-50 characters, alphanumeric + underscore only
- Password: Minimum 6 characters
- Email: Optional, must be unique if provided

**Errors:**
- `400 Bad Request`: Username/email already registered
- `422 Unprocessable Entity`: Validation errors

---

### 2. POST /api/auth/login

Authenticate with username and password.

**Request:**
```json
{
  "username": "studentname",
  "password": "securepassword"
}
```

**Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "studentname",
    "email": "student@sacli.edu.ph",
    "education_level": "college",
    "created_at": "2026-12-19T10:00:00Z"
  }
}
```

**Errors:**
- `401 Unauthorized`: Invalid username or password

---

### 3. GET /api/auth/me

Get current authenticated user information.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response (200 OK):**
```json
{
  "id": 1,
  "username": "studentname",
  "email": "student@sacli.edu.ph",
  "education_level": "college",
  "created_at": "2026-12-19T10:00:00Z"
}
```

**Errors:**
- `401 Unauthorized`: Missing or invalid token

---

### 4. PUT /api/auth/profile

Update user profile (education level).

**Headers:**
```
Authorization: Bearer <access_token>
```

**Request:**
```json
{
  "education_level": "college"
}
```

**Response (200 OK):**
```json
{
  "id": 1,
  "username": "studentname",
  "email": "student@sacli.edu.ph",
  "education_level": "college",
  "created_at": "2026-12-19T10:00:00Z"
}
```

**Valid Education Levels:**
- `preschool`
- `elementary`
- `junior_high`
- `senior_high`
- `college`
- `visitor`

**Errors:**
- `401 Unauthorized`: Missing or invalid token
- `422 Unprocessable Entity`: Invalid education level

---

## JWT Token Details

**Token Configuration:**
- **Algorithm:** HS256
- **Expiration:** 7 days
- **Secret:** Loaded from `JWT_SECRET` environment variable
- **Payload:**
  ```json
  {
    "sub": "1",           // User ID
    "exp": 1735000000     // Unix timestamp expiration
  }
  ```

**Usage in Headers:**
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

## Password Security

**Hashing Algorithm:** bcrypt with cost factor 12

**Implementation:**
```python
from auth.jwt_handler import hash_password, verify_password

# Hash password on registration
hashed = hash_password("user_password")

# Verify password on login
is_valid = verify_password("user_password", hashed)
```

**Security Features:**
- Salted hashing (unique salt per password)
- Cost factor 12 (4096 rounds)
- Maximum 72 bytes password length (bcrypt limit)
- Timing-safe comparison

---

## Updated Endpoints with Authentication

### Chat Endpoints

**POST /api/chat** and **POST /api/chat/stream**
- Accept optional `Authorization` header
- If token provided: conversation linked to user
- If no token: anonymous conversation (user_id = NULL)

**Usage:**
```bash
# Authenticated chat
curl -X POST http://localhost:8000/api/chat \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"message": "What programs does SACLI offer?"}'

# Anonymous chat (still works)
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What programs does SACLI offer?"}'
```

---

### Session Endpoints

**GET /api/sessions** (Requires Authentication)
- Lists all conversation sessions for the authenticated user
- Returns 401 if not authenticated

**GET /api/sessions/{session_id}** (Requires Authentication)
- Returns full message history for a session
- Verifies user owns the session (403 if not)

**Usage:**
```bash
curl -X GET http://localhost:8000/api/sessions \
  -H "Authorization: Bearer <token>"
```

---

## Migration Instructions

### Applied Migration

The migration has already been applied to the database:

```bash
python apply_migration.py
# User confirmed with "yes"
# Result: users_old backup created, new users table active
```

### Rollback (if needed)

If you need to revert to Google OAuth:

```sql
-- Step 1: Drop new users table
DROP TABLE users;

-- Step 2: Restore old table
ALTER TABLE users_old RENAME TO users;

-- Step 3: Revert code changes
git revert <commit-hash>
```

### Clean Up (after verification)

Once you've verified the new system works:

```sql
-- Drop the backup table
DROP TABLE users_old;
```

---

## Testing

### Manual Testing with cURL

**1. Register:**
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "test1234",
    "email": "test@sacli.edu.ph"
  }'
```

**2. Login:**
```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "test1234"
  }'
```

**3. Get Current User:**
```bash
curl -X GET http://localhost:8000/api/auth/me \
  -H "Authorization: Bearer <your_token>"
```

**4. Update Profile:**
```bash
curl -X PUT http://localhost:8000/api/auth/profile \
  -H "Authorization: Bearer <your_token>" \
  -H "Content-Type: application/json" \
  -d '{"education_level": "college"}'
```

### Automated Testing

A comprehensive test script is provided:

```bash
cd backend
.\venv\Scripts\Activate.ps1
python test_auth_complete.py
```

This tests:
1. Health endpoint
2. User registration
3. Getting current user
4. Profile updates
5. Login
6. Invalid credentials

---

## Code Structure

### New Files

**auth/dependencies.py**
- `get_current_user()` - Required authentication dependency
- `get_optional_user()` - Optional authentication (returns None if not authenticated)

**migrations/add_username_auth.sql**
- SQL migration script for database schema changes

**test_auth_complete.py**
- Comprehensive authentication system test suite

**apply_migration.py**
- Python script to apply database migration safely

### Modified Files

**models/schemas.py**
- Updated `User` model (removed google_id, added username, password_hash, education_level)

**models/pydantic_schemas.py**
- Added `UserCreate`, `UserLogin`, `UserResponse`, `Token`, `ProfileUpdate` schemas

**auth/jwt_handler.py**
- Updated `create_access_token()` to support 7-day expiration

**routers/auth.py**
- Complete rewrite for username/password authentication
- Removed all Google OAuth code

**routers/sessions.py**
- Updated to use `get_current_user` from auth.dependencies

**routers/chat.py**
- Updated to use `get_optional_user` from auth.dependencies

**requirements.txt**
- Added `passlib[bcrypt]==1.7.4`

---

## Environment Variables

Required in `.env`:

```env
# JWT Authentication
JWT_SECRET=your_jwt_secret_here_use_openssl_rand_hex_32
JWT_EXPIRATION_HOURS=24  # For admin tokens (users get 7 days hardcoded)

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/admit_db
```

---

## Deployment Notes

### Render Deployment

The backend is deployed at: `https://admit-system-backend.onrender.com`

**Post-Deployment Steps:**

1. **Apply Migration on Production:**
   - Connect to production database via Supabase dashboard
   - Run migration SQL manually or via Python script
   - Verify backup table created

2. **Verify Environment Variables:**
   - Ensure `JWT_SECRET` is set in Render dashboard
   - Should be a strong random string (32+ characters)

3. **Test Endpoints:**
   ```bash
   curl https://admit-system-backend.onrender.com/health
   curl -X POST https://admit-system-backend.onrender.com/api/auth/register \
     -H "Content-Type: application/json" \
     -d '{"username":"testuser","password":"test123"}'
   ```

4. **Monitor Logs:**
   - Check Render logs for any authentication errors
   - Verify bcrypt hashing works correctly

---

## Security Considerations

### Implemented

✅ Password hashing with bcrypt (cost factor 12)
✅ JWT token expiration (7 days)
✅ Username validation (alphanumeric + underscore)
✅ Email uniqueness validation
✅ Secure password verification (timing-safe)
✅ Database indexes for performance
✅ Proper HTTP status codes
✅ Error messages don't leak sensitive info

### Recommended Enhancements

⚠️ **Rate Limiting:**
- Already implemented via slowapi (20 requests/minute on /api/chat)
- Consider adding to auth endpoints

⚠️ **Password Complexity:**
- Current: Minimum 6 characters
- Recommended: Enforce complexity rules (uppercase, numbers, symbols)

⚠️ **Account Lockout:**
- Implement after N failed login attempts
- Temporary lockout (e.g., 15 minutes)

⚠️ **Email Verification:**
- Send verification email on registration
- Require verification before allowing chat

⚠️ **Password Reset:**
- Implement forgot password flow
- Send reset token via email

⚠️ **Refresh Tokens:**
- Issue short-lived access tokens (1 hour)
- Use refresh tokens for renewal (30 days)

⚠️ **HTTPS Only:**
- Ensure production uses HTTPS
- Set secure cookie flags if using cookies

---

## Troubleshooting

### "Column users.username does not exist"

**Cause:** Migration not applied

**Solution:**
```bash
cd backend
.\venv\Scripts\Activate.ps1
python apply_migration.py
```

### "JWT_SECRET environment variable is not set"

**Cause:** Missing .env file

**Solution:**
```bash
# Generate a strong secret
openssl rand -hex 32

# Add to .env
echo JWT_SECRET=<generated_secret> >> .env
```

### "Invalid token"

**Cause:** Token expired or invalid

**Solution:**
- Login again to get new token
- Tokens expire after 7 days

### Database connection errors

**Cause:** Supabase paused (free tier)

**Solution:**
- Visit Supabase dashboard
- Wake up the database
- Retry request

---

## Contact

For issues or questions about this implementation:
- Check commit: `b992d1f - feat: implement username/password authentication backend`
- Review code in: `backend/routers/auth.py`, `backend/auth/dependencies.py`
- Test with: `backend/test_auth_complete.py`

---

**Implementation Date:** December 19, 2026
**Status:** ✅ Complete and deployed
**Migration Status:** ✅ Applied successfully (5 old users backed up)
