# ADMIT Authentication System Documentation

## Overview

The ADMIT system uses username/password authentication with JWT tokens, replacing the previous Google OAuth implementation. This document describes the complete authentication architecture, API endpoints, user flows, and testing procedures.

---

## Architecture

### Technology Stack

**Backend (FastAPI)**
- **Authentication**: Username/password with bcrypt password hashing
- **Tokens**: JWT (JSON Web Tokens) with HS256 algorithm
- **Token Storage**: Client-side (localStorage for "Remember me", sessionStorage otherwise)
- **Token Expiration**: 7 days (168 hours)
- **Database**: PostgreSQL with SQLAlchemy ORM

**Frontend (React + Vite)**
- **State Management**: React Context API (`AuthContext`)
- **HTTP Client**: Native Fetch API
- **Routing**: React Router v6 with protected routes
- **Storage**: localStorage / sessionStorage for tokens and user data

---

## Database Schema

### Users Table

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    education_level VARCHAR(50) CHECK (education_level IN ('preschool', 'elementary', 'junior_high', 'senior_high', 'college', 'visitor')),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email) WHERE email IS NOT NULL;
```

### Relationships

- **One-to-Many**: `users` ← `conversations`
  - Each user can have multiple conversation sessions
  - Conversations have nullable `user_id` (supports anonymous chats)
  - When a user logs in, their session is associated with their `user_id`

---

## API Endpoints

### Authentication Endpoints

#### 1. Register User

```http
POST /api/auth/register
Content-Type: application/json

{
  "username": "john_doe",
  "password": "securepass123",
  "email": "john@example.com"  // optional
}
```

**Response (201 Created):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "education_level": null,
    "created_at": "2024-12-07T10:30:00Z"
  }
}
```

**Error Responses:**
- `400 Bad Request`: Username/email already exists, invalid input
- `500 Internal Server Error`: Registration failed

---

#### 2. Login

```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "john_doe",
  "password": "securepass123"
}
```

**Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "education_level": "college",
    "created_at": "2024-12-07T10:30:00Z"
  }
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid username or password
- `500 Internal Server Error`: Login failed

---

#### 3. Get Current User

```http
GET /api/auth/me
Authorization: Bearer {access_token}
```

**Response (200 OK):**
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com",
  "education_level": "college",
  "created_at": "2024-12-07T10:30:00Z"
}
```

**Error Responses:**
- `401 Unauthorized`: Missing or invalid token

---

#### 4. Update Profile

```http
PUT /api/auth/profile
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "education_level": "senior_high"
}
```

**Response (200 OK):**
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com",
  "education_level": "senior_high",
  "created_at": "2024-12-07T10:30:00Z"
}
```

**Error Responses:**
- `401 Unauthorized`: Missing or invalid token
- `400 Bad Request`: Invalid education level
- `500 Internal Server Error`: Update failed

---

### Session Endpoints (User-specific)

#### 5. List User Sessions

```http
GET /api/sessions
Authorization: Bearer {access_token}
```

**Response (200 OK):**
```json
[
  {
    "session_id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "What programs does SACLI offer?",
    "started_at": "2024-12-07T14:20:00Z",
    "message_count": 8
  },
  {
    "session_id": "660e8400-e29b-41d4-a716-446655440001",
    "title": "How do I apply for admission?",
    "started_at": "2024-12-07T09:15:00Z",
    "message_count": 12
  }
]
```

---

#### 6. Get Session Messages

```http
GET /api/sessions/{session_id}
Authorization: Bearer {access_token}
```

**Response (200 OK):**
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "started_at": "2024-12-07T14:20:00Z",
  "messages": [
    {
      "id": 1,
      "sender": "user",
      "content": "What programs does SACLI offer?",
      "timestamp": "2024-12-07T14:20:00Z",
      "was_fallback": false
    },
    {
      "id": 2,
      "sender": "bot",
      "content": "SACLI offers programs in...",
      "timestamp": "2024-12-07T14:20:03Z",
      "was_fallback": false
    }
  ]
}
```

**Error Responses:**
- `401 Unauthorized`: Missing or invalid token
- `403 Forbidden`: Session belongs to another user
- `404 Not Found`: Session does not exist

---

## Frontend Architecture

### File Structure

```
frontend/src/
├── context/
│   └── AuthContext.jsx          # Global auth state management
├── services/
│   └── authService.js           # API calls for auth endpoints
├── pages/
│   ├── UserLoginPage.jsx        # Login page (frosted glass design)
│   ├── RegisterPage.jsx         # Registration page
│   ├── OnboardingPage.jsx       # Education level selection
│   └── ChatPage.jsx             # Protected chat interface
├── components/
│   ├── AuthInput.jsx            # Reusable input with show/hide password
│   └── ProtectedRoute.jsx       # Route wrapper requiring authentication
└── App.jsx                      # Main app with routing
```

---

### AuthContext API

The `AuthContext` provides the following methods and state:

```javascript
const {
  user,              // User object or null
  token,             // JWT token string or null
  isAuthenticated,   // Boolean
  loading,           // Boolean (true during initial auth check)
  login,             // (username, password, rememberMe) => Promise
  logout,            // () => void
  updateProfile,     // (education_level) => Promise
  refreshUser        // () => Promise (re-fetch user from backend)
} = useAuth();
```

**Usage Example:**

```javascript
import { useAuth } from '../context/AuthContext';

function MyComponent() {
  const { user, logout } = useAuth();
  
  return (
    <div>
      <p>Welcome, {user.username}!</p>
      <button onClick={logout}>Logout</button>
    </div>
  );
}
```

---

### AuthService API

The `authService` provides direct API calls:

```javascript
// Register new user
await authService.register(username, password, email);

// Login
await authService.login(username, password, rememberMe);

// Logout (clears local storage)
authService.logout();

// Get current user from backend
const user = await authService.getCurrentUser();

// Update profile
await authService.updateProfile(education_level);

// Get stored token
const token = authService.getToken();

// Check if authenticated
const isAuth = authService.isAuthenticated();
```

---

## User Flows

### 1. New User Registration Flow

```
┌─────────────┐
│   Browser   │
│  /register  │
└──────┬──────┘
       │
       │ User fills form:
       │ - Username
       │ - Email (optional)
       │ - Password
       │ - Confirm Password
       │
       │ [Submit]
       ▼
┌─────────────────┐      POST /api/auth/register      ┌──────────┐
│  RegisterPage   ├──────────────────────────────────►│  Backend │
└────────┬────────┘                                    └────┬─────┘
         │                                                  │
         │                                                  │ 1. Validate username/email unique
         │                                                  │ 2. Hash password with bcrypt
         │                                                  │ 3. Create user in database
         │                                                  │ 4. Generate JWT (7-day expiry)
         │                                                  │
         │◄─────────────────────────────────────────────────┘
         │  { access_token, user }
         │
         │ authService.register() stores:
         │ - Token in localStorage
         │ - User in localStorage
         │
         │ navigate('/onboarding')
         ▼
┌─────────────────┐
│ OnboardingPage  │  User selects education level:
│                 │  - Preschool 👶
│                 │  - Elementary 🧒
│                 │  - Junior High 👦
│                 │  - Senior High 👨‍🎓
│                 │  - College 🎓
│                 │  or [Skip for now]
└────────┬────────┘
         │
         │ PUT /api/auth/profile
         ▼
┌─────────────────┐
│    ChatPage     │  User can start chatting
│   (Protected)   │
└─────────────────┘
```

---

### 2. Existing User Login Flow

```
┌─────────────┐
│   Browser   │
│   /login    │
└──────┬──────┘
       │
       │ User enters:
       │ - Username
       │ - Password
       │ - [x] Remember me
       │
       │ [Login]
       ▼
┌─────────────────┐      POST /api/auth/login      ┌──────────┐
│  UserLoginPage  ├─────────────────────────────────►│  Backend │
└────────┬────────┘                                  └────┬─────┘
         │                                                │
         │                                                │ 1. Find user by username
         │                                                │ 2. Verify password with bcrypt
         │                                                │ 3. Generate JWT (7-day expiry)
         │                                                │ 4. Update last_login timestamp
         │                                                │
         │◄───────────────────────────────────────────────┘
         │  { access_token, user }
         │
         │ authService.login() stores:
         │ - Token in localStorage (if remember=true)
         │   OR sessionStorage (if remember=false)
         │ - User in same storage
         │
         │ Check user.education_level:
         │   - null → navigate('/onboarding')
         │   - set  → navigate('/chat')
         ▼
┌─────────────────┐
│ ChatPage/       │
│ OnboardingPage  │
└─────────────────┘
```

---

### 3. Protected Route Access

```
User navigates to /chat
       │
       ▼
┌─────────────────┐
│ ProtectedRoute  │
│   component     │
└────────┬────────┘
         │
         │ authService.isAuthenticated()?
         │
    ┌────┴────┐
    │  YES    │  NO
    │         │   └──► Navigate to /login
    │         │        (save original URL in state)
    │         │
    │ authService.getUser()
    │ Has education_level?
    │
 ┌──┴──┐
 │ YES │  NO
 │     │   └──► Navigate to /onboarding
 │     │
 │ Render children
 │ (ChatPage)
 ▼
```

---

### 4. Session Persistence Flow

```
App loads (useEffect in AuthContext)
       │
       ▼
Check localStorage/sessionStorage for token
       │
    ┌──┴──┐
    │ NO  │  YES
    │     │   │
    │     │   │ Decode JWT payload
    │     │   │ Check expiry (payload.exp)
    │     │   │
    │     │   ├──► Expired: logout(), setUser(null)
    │     │   │
    │     │   └──► Valid: GET /api/auth/me
    │     │              │
    │     │              ├──► Success: setUser(userData)
    │     │              │
    │     │              └──► Error 401: logout(), setUser(null)
    │     │
    │ setUser(null)
    │ setLoading(false)
    ▼
App renders with current auth state
```

---

## UI/UX Design

### Design Requirements (Client Mockups)

1. **Frosted Glass Effect**
   - White background with 85% opacity
   - Backdrop blur for glass effect
   - Rounded corners (xl: 1rem)
   - Subtle border with white/40 opacity

2. **Color Palette**
   - Primary Green: `#1a5f1a` (SACLI brand)
   - Yellow Accent: `#fbbf24` (links, borders)
   - Background: Gradient from green-900 → green-700 → green-500
   - Text: Gray-800 for headings, Gray-600 for subtext

3. **Logo & Branding**
   - SACLI 40th Anniversary logo prominently displayed
   - "ST. ANNE COLLEGE LUCENA, INC." heading
   - Tagline: "Class Beyond Quezon" in italic

4. **Onboarding Buttons**
   - 5 illustrated education level buttons
   - Each with emoji, title badge (green bg), and subtitle
   - Yellow border (3px)
   - Hover effect: scale 1.02 + shadow-xl
   - Right arrow indicator

### Responsive Design

- **Mobile**: Stack inputs vertically, full-width buttons
- **Tablet**: Same as mobile
- **Desktop**: Centered card (max-w-md), background image visible

---

## Security Features

### Password Security

- **Hashing**: bcrypt with 12 rounds (configurable salt)
- **Length**: Minimum 6 characters (frontend + backend validation)
- **Storage**: Only hashed passwords stored in database
- **Truncation**: bcrypt max 72 bytes enforced

### JWT Security

- **Algorithm**: HS256 (HMAC with SHA-256)
- **Secret**: 256-bit random key (stored in .env, never committed)
- **Expiration**: 7 days (168 hours)
- **Claims**: `sub` (user ID), `exp` (expiration timestamp)
- **Validation**: Signature verified on every protected endpoint

### CORS Configuration

- **Allowed Origins**: Configured in backend .env
  - Development: `http://localhost:5173`, `http://localhost:3000`
  - Production: Vercel/Render frontend URL
- **Credentials**: Enabled for cookies (not used currently, JWT in headers)
- **Methods**: GET, POST, PUT, DELETE, OPTIONS
- **Headers**: Content-Type, Authorization

### Input Validation

**Backend (Pydantic)**
- Username: 3-50 chars, alphanumeric + underscore
- Password: Min 6 chars
- Email: Valid email format (optional)
- Education level: Enum validation

**Frontend**
- Username: 3-50 chars
- Password: Min 6 chars
- Confirm password: Must match
- Real-time validation with error messages

### PII Protection

- **R.A. 10173 Compliance** (Philippine Data Privacy Act)
  - User messages redacted before storage (PII detection)
  - Passwords never logged or exposed
  - User consent required (privacy notice on first chat)
  - Data retention policy needed (future enhancement)

---

## Testing Checklist

### Backend API Testing

#### Registration
- [ ] New user can register with valid username/password
- [ ] Duplicate username returns 400 error
- [ ] Duplicate email returns 400 error
- [ ] Password is hashed (not stored plaintext)
- [ ] JWT token is returned and valid
- [ ] User created in database with correct schema

#### Login
- [ ] User can login with correct credentials
- [ ] Wrong password returns 401 error
- [ ] Non-existent username returns 401 error
- [ ] JWT token is returned and valid
- [ ] `updated_at` timestamp updated

#### Protected Endpoints
- [ ] `/api/auth/me` returns user data with valid token
- [ ] `/api/auth/me` returns 401 without token
- [ ] `/api/auth/me` returns 401 with invalid/expired token
- [ ] `/api/auth/profile` updates education level
- [ ] `/api/sessions` returns only current user's sessions
- [ ] `/api/sessions/{id}` returns 403 for other users' sessions

#### JWT Token
- [ ] Token expires after 7 days
- [ ] Token signature can be verified
- [ ] Token contains correct user ID in `sub` claim
- [ ] Expired token is rejected

---

### Frontend Testing

#### Registration Flow
- [ ] Visit `/register` shows registration form
- [ ] Form validates username length (3-50 chars)
- [ ] Form validates password length (min 6 chars)
- [ ] Password mismatch shows error
- [ ] Successful registration stores token in localStorage
- [ ] After registration, redirects to `/onboarding`
- [ ] Duplicate username shows user-friendly error

#### Login Flow
- [ ] Visit `/login` shows login form
- [ ] "Remember me" unchecked uses sessionStorage
- [ ] "Remember me" checked uses localStorage
- [ ] Wrong credentials show error message
- [ ] Successful login redirects to `/onboarding` (if no education_level)
- [ ] Successful login redirects to `/chat` (if education_level set)
- [ ] Token persists after page reload (if Remember me)
- [ ] Token clears after browser close (if not Remember me)

#### Onboarding Flow
- [ ] After registration, user lands on `/onboarding`
- [ ] 5 education level buttons displayed with correct UI
- [ ] Clicking a level button updates profile
- [ ] After selection, redirects to `/chat`
- [ ] "Skip for now" goes to `/chat` without updating
- [ ] Cannot access onboarding without authentication

#### Protected Routes
- [ ] `/chat` redirects to `/login` if not authenticated
- [ ] `/chat` redirects to `/onboarding` if no education_level
- [ ] After login, user can access `/chat`
- [ ] Logout clears token and redirects to `/login`

#### Chat Integration
- [ ] User info displayed in chat header
- [ ] Messages are stored with correct `user_id`
- [ ] Previous chat history loads after re-login
- [ ] Sessions sidebar shows only current user's sessions
- [ ] Cannot access other users' session by URL manipulation

#### UI/UX Verification
- [ ] Login page matches frosted glass mockup
- [ ] Register page matches frosted glass mockup
- [ ] Onboarding buttons have emoji illustrations
- [ ] SACLI logo and branding displayed correctly
- [ ] Mobile responsive (tested on 375px, 768px, 1024px)
- [ ] Loading states on buttons during API calls
- [ ] Error messages are user-friendly
- [ ] Success feedback on registration
- [ ] Password show/hide toggle works

---

### Security Testing

#### Password Security
- [ ] Passwords are bcrypt hashed in database
- [ ] Plain passwords never logged or exposed
- [ ] Password field masked by default
- [ ] Show/hide password toggle works

#### Token Security
- [ ] Token not exposed in URL
- [ ] Token sent in `Authorization: Bearer` header
- [ ] Expired tokens rejected with 401
- [ ] Invalid tokens rejected with 401
- [ ] Token secret never exposed to frontend

#### Authorization
- [ ] User can only view their own sessions
- [ ] User cannot access admin endpoints
- [ ] Protected routes require valid authentication
- [ ] CORS prevents unauthorized origins

#### Input Validation
- [ ] SQL injection prevented (SQLAlchemy parameterized queries)
- [ ] XSS prevented (React escapes by default)
- [ ] Long inputs rejected (max lengths enforced)
- [ ] Invalid education levels rejected

---

## Environment Configuration

### Backend (.env)

```env
# Database Configuration
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/admit_db

# Groq API Configuration
GROQ_API_KEY=gsk_your_groq_api_key_here

# JWT Authentication
JWT_SECRET=your_256_bit_secret_key_here
JWT_EXPIRATION_HOURS=168

# RAG Pipeline Configuration
CONFIDENCE_THRESHOLD=0.35

# CORS Configuration
ALLOWED_ORIGINS=http://localhost:5173,https://admit-frontend.vercel.app

# Server Configuration
HOST=0.0.0.0
PORT=8000
ENVIRONMENT=production

# Admin Credentials (for initial setup)
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
```

**Generate JWT Secret:**
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

### Frontend (.env)

```env
# Backend API URL
VITE_API_URL=http://localhost:8000
VITE_API_BASE_URL=http://localhost:8000
```

**Production (.env.production):**
```env
VITE_API_URL=https://admit-system-backend.onrender.com
VITE_API_BASE_URL=https://admit-system-backend.onrender.com
```

---

## Database Migration

### Migration Script

Located at: `backend/migrations/add_username_auth.sql`

**Migration Steps:**

1. **Backup Production Database**
   ```sql
   pg_dump -h host -U user -d admit_db > backup_$(date +%Y%m%d).sql
   ```

2. **Review Migration Script**
   - Renames old `users` table to `users_old`
   - Creates new `users` table with username/password schema
   - Preserves foreign key constraints on `conversations` table

3. **Execute Migration on Supabase**
   - Connect to Supabase SQL Editor
   - Run migration script (do NOT run final DROP until verified)
   - Test authentication endpoints

4. **Verification**
   - Register test user
   - Login with test user
   - Create chat session
   - Verify conversations are linked to user_id

5. **Cleanup (after 7 days of verification)**
   ```sql
   DROP TABLE users_old;
   ```

**Rollback Plan:**
```sql
DROP TABLE users;
ALTER TABLE users_old RENAME TO users;
-- All conversations will still reference old user IDs correctly
```

---

## Deployment Checklist

### Backend (Render)

- [ ] `.env` configured with production values
- [ ] `DATABASE_URL` points to Supabase production database
- [ ] `JWT_SECRET` is a secure 256-bit random key
- [ ] `ALLOWED_ORIGINS` includes production frontend URL
- [ ] `ENVIRONMENT=production` (hides /docs and /redoc)
- [ ] Database migration executed successfully
- [ ] Health check endpoint returns 200: `GET /health`
- [ ] Auth endpoints tested with Postman/curl

### Frontend (Vercel)

- [ ] `.env.production` has production backend URL
- [ ] Build succeeds without errors: `npm run build`
- [ ] Login page loads correctly
- [ ] Registration flow works end-to-end
- [ ] Protected routes redirect properly
- [ ] Token persists after page reload
- [ ] Mobile responsive on real devices
- [ ] No console errors or warnings

### DNS & SSL

- [ ] Custom domain configured (if applicable)
- [ ] SSL certificate active (HTTPS)
- [ ] CORS allows custom domain origin

---

## Common Issues & Troubleshooting

### Issue: "Invalid token" after page reload

**Cause**: Token expired or not stored correctly

**Fix**:
1. Check localStorage/sessionStorage for `admit_user_token`
2. Decode JWT payload to check expiry: `JSON.parse(atob(token.split('.')[1]))`
3. Verify token is sent in Authorization header: `Bearer {token}`

---

### Issue: CORS errors on API calls

**Cause**: Frontend origin not in `ALLOWED_ORIGINS`

**Fix**:
1. Add frontend URL to backend `.env`:
   ```env
   ALLOWED_ORIGINS=http://localhost:5173,https://your-frontend.vercel.app
   ```
2. Restart backend server

---

### Issue: "Username already registered" on fresh database

**Cause**: Migration did not complete, old users table still exists

**Fix**:
1. Check if `users_old` table exists
2. Verify new `users` table has correct schema
3. Re-run migration script if needed

---

### Issue: Password not matching on login

**Cause**: Password hashing mismatch or bcrypt rounds changed

**Fix**:
1. Verify `bcrypt.gensalt(rounds=12)` in `jwt_handler.py`
2. Check password is truncated to 72 bytes
3. Test with fresh registration (not migrated user)

---

### Issue: Protected routes not redirecting

**Cause**: `ProtectedRoute` logic error or token check failing

**Fix**:
1. Check `authService.isAuthenticated()` returns boolean
2. Verify `authService.getUser()` returns user object
3. Check browser console for errors
4. Verify `ProtectedRoute` wraps protected pages in `App.jsx`

---

## Future Enhancements

1. **Email Verification**
   - Send verification email on registration
   - Require verification before full access

2. **Password Reset**
   - "Forgot Password" link on login page
   - Email-based password reset flow

3. **Two-Factor Authentication (2FA)**
   - Optional TOTP-based 2FA
   - SMS verification (via Twilio)

4. **Social Login**
   - Google OAuth (restore if needed)
   - Facebook Login

5. **User Profile**
   - Edit username, email
   - Change password
   - Profile picture upload

6. **Account Management**
   - Delete account
   - Export conversation history
   - Privacy settings

7. **Admin Dashboard**
   - View all users
   - Manage user accounts
   - Assign education levels

8. **Data Retention**
   - Automatic conversation deletion after 90 days
   - User consent management UI
   - GDPR/R.A. 10173 compliance tools

---

## Support & Contact

For issues or questions:
- **Developer**: Check this documentation first
- **Backend Issues**: Review FastAPI logs on Render
- **Frontend Issues**: Check browser console + network tab
- **Database Issues**: Connect to Supabase SQL Editor

---

## Changelog

### December 2024 - Initial Implementation
- Replaced Google OAuth with username/password authentication
- Implemented JWT token system with 7-day expiration
- Created frosted glass login/register pages matching client mockups
- Built onboarding page with 5 illustrated education level buttons
- Added protected routes with automatic redirects
- Integrated user authentication with chat sessions
- Implemented user-specific conversation history filtering
- Added security features: bcrypt hashing, input validation, CORS
- Created comprehensive documentation

---

## License & Credits

**Project**: ADMIT (Admissions & Enrollment AI Assistant)
**Institution**: St. Anne College Lucena, Inc. (SACLI)
**Tech Stack**: FastAPI, React, PostgreSQL, Supabase, Render, Vercel
**Authentication**: JWT with bcrypt password hashing

---

*Last Updated: December 2024*
*Document Version: 1.0*
