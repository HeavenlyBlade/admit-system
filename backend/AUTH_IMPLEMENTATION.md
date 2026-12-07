# ADMIT Authentication Security Implementation

## Overview

This document describes the authentication system security features implemented in the ADMIT conversational AI system. The system uses JWT-based authentication with enhanced security measures to protect user accounts and prevent common attacks.

## Security Features

### 1. Rate Limiting (Brute Force Protection)

**Implementation:** `backend/routers/auth.py`

Rate limiting prevents brute force attacks by restricting the number of authentication attempts per IP address:

- **Login endpoint (`POST /api/auth/login`)**: 5 attempts per minute
- **Register endpoint (`POST /api/auth/register`)**: 3 attempts per minute

**Technical Details:**
- Uses `slowapi` library for rate limiting
- Keyed by client IP address (`get_remote_address`)
- Returns HTTP 429 (Too Many Requests) when limit exceeded
- Limiter instance shared via `app.state.limiter` in `main.py`

**Code Example:**
```python
@router.post("/login", response_model=Token)
async def login(
    request: Request,
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    """
    Authenticate user with username and password.
    Returns JWT token and user information.
    Rate limited to 5 attempts per minute to prevent brute force attacks.
    """
    limiter = request.app.state.limiter
    await limiter.check_limit("5/minute", key_func=lambda req: req.client.host)(request)
    # ... authentication logic
```

**Testing:**
```bash
# Test login rate limiting (should block 6th request with 429)
for i in {1..6}; do
  curl -X POST http://localhost:8000/api/auth/login \
       -H "Content-Type: application/json" \
       -d '{"username":"test","password":"test"}'
  echo "Request $i"
done
```

### 2. Password Complexity Requirements

**Implementation:** `backend/models/pydantic_schemas.py` and `frontend/src/pages/RegisterPage.jsx`

Strong password requirements enforce minimum security standards:

**Requirements:**
- Minimum 8 characters
- At least 1 uppercase letter (A-Z)
- At least 1 number (0-9)
- Alphanumeric and special characters allowed

**Backend Validation:**
```python
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, description="Password (min 8 chars, 1 uppercase, 1 number)")
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one number')
        return v
```

**Frontend Validation:**
```javascript
const validatePassword = (password) => {
  if (password.length < 8) {
    return "Password must be at least 8 characters";
  }
  if (!/[A-Z]/.test(password)) {
    return "Password must contain at least one uppercase letter";
  }
  if (!/[0-9]/.test(password)) {
    return "Password must contain at least one number";
  }
  return null;
};
```

**User Experience:**
- Real-time validation on registration form
- Clear error messages for each requirement violation
- Password requirements displayed below input field: "Must be 8+ characters with at least 1 uppercase letter and 1 number"

**Backward Compatibility:**
- Existing passwords continue to work (validation only on new registrations)
- Login endpoint does not enforce complexity requirements
- Password hashing uses bcrypt with 12 rounds (unchanged)

### 3. JWT Secret Key Validation

**Implementation:** `backend/auth/jwt_handler.py`

JWT secret strength validation ensures the application cannot start with weak or missing secrets:

**Validation Rules:**
- JWT_SECRET environment variable must be set
- Minimum 32 characters required
- Cannot contain common weak values: `secret`, `password`, `default`, `changeme`, `admin`, `12345678`

**Code:**
```python
SECRET_KEY = os.getenv("JWT_SECRET")

# Validate JWT_SECRET at startup
if not SECRET_KEY:
    print("ERROR: JWT_SECRET environment variable is not set", file=sys.stderr)
    sys.exit(1)

if len(SECRET_KEY) < 32:
    print(f"ERROR: JWT_SECRET must be at least 32 characters (current: {len(SECRET_KEY)})", file=sys.stderr)
    sys.exit(1)

# Check for common weak secrets
WEAK_SECRETS = ['secret', 'password', 'default', 'changeme', 'admin', '12345678']
if SECRET_KEY.lower() in WEAK_SECRETS or any(weak in SECRET_KEY.lower() for weak in WEAK_SECRETS):
    print("ERROR: JWT_SECRET cannot be a common/default value", file=sys.stderr)
    sys.exit(1)
```

**Failure Behavior:**
- Application exits immediately on startup if validation fails
- Clear error message printed to stderr
- Prevents production deployment with weak secrets

**Current Configuration:**
- JWT_SECRET: 64-character hexadecimal string (strong)
- JWT_EXPIRATION_HOURS: 168 hours (7 days)
- Algorithm: HS256 (HMAC-SHA256)

## Authentication Flow

### Registration Flow
1. User submits username, password (optional email) via frontend
2. Frontend validates password complexity client-side
3. Rate limiter checks IP address (3/minute limit)
4. Backend validates password complexity via Pydantic
5. Backend checks username/email uniqueness
6. Password hashed with bcrypt (12 rounds)
7. User record created in database
8. JWT token generated (7-day expiration)
9. Token and user info returned to client

### Login Flow
1. User submits username and password
2. Rate limiter checks IP address (5/minute limit)
3. Backend retrieves user by username
4. Password verified against bcrypt hash
5. JWT token generated (7-day expiration)
6. Token and user info returned to client

### Token Verification
1. Client sends JWT in Authorization header: `Bearer <token>`
2. Backend verifies signature and expiration
3. User ID extracted from token payload
4. User fetched from database via dependency injection
5. Protected endpoint executes with authenticated user context

## Security Best Practices

### For Developers

1. **Never commit secrets to version control**
   - Use `.env` files (already in `.gitignore`)
   - Rotate JWT_SECRET if exposed

2. **Secure production deployment**
   - Set `ENVIRONMENT=production` in production
   - Use strong JWT_SECRET (32+ characters, random)
   - Enable HTTPS/TLS for all API endpoints
   - Configure proper CORS origins

3. **Monitor rate limiting**
   - Log rate limit violations for security analysis
   - Adjust limits based on legitimate usage patterns
   - Consider IP whitelisting for trusted services

4. **Password security**
   - Never log or expose passwords
   - Use bcrypt for hashing (already implemented)
   - Consider adding password strength meter to UI
   - Implement password reset flow with email verification

### For Deployment

**Environment Variables Required:**
```bash
# Strong JWT secret (32+ characters, random)
JWT_SECRET=<64-character-hex-string>

# Token expiration (hours)
JWT_EXPIRATION_HOURS=168

# CORS origins (comma-separated)
ALLOWED_ORIGINS=https://admit.example.com

# Production flag (gates /docs and /redoc)
ENVIRONMENT=production
```

**Recommended Additional Security:**
- Implement account lockout after multiple failed attempts
- Add CAPTCHA for registration/login after rate limit violations
- Enable 2FA (two-factor authentication) for sensitive accounts
- Implement password reset flow with email verification
- Add audit logging for authentication events
- Monitor for suspicious activity patterns

## Testing

### Automated Tests

Run the security test suite:
```bash
cd backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
python test_security.py
```

**Test Coverage:**
- ✓ Password complexity validation (6 test cases)
- ✓ JWT secret strength validation
- ⊙ Rate limiting (manual test instructions provided)

### Manual Rate Limiting Test

1. Start the backend server:
```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

2. Test login rate limiting (5/minute):
```bash
# Should block 6th request with HTTP 429
for i in {1..6}; do
  curl -X POST http://localhost:8000/api/auth/login \
       -H "Content-Type: application/json" \
       -d '{"username":"test","password":"test"}'
  echo "Request $i"
  sleep 0.5
done
```

3. Test register rate limiting (3/minute):
```bash
# Should block 4th request with HTTP 429
for i in {1..4}; do
  curl -X POST http://localhost:8000/api/auth/register \
       -H "Content-Type: application/json" \
       -d "{\"username\":\"user$i\",\"password\":\"Password123\"}"
  echo "Request $i"
  sleep 0.5
done
```

## Verification Results

### Test Execution (December 2024)

**Automated Tests:**
```
============================================================
ADMIT AUTHENTICATION SECURITY TEST SUITE
============================================================
TEST 1: Password Complexity Validation
✓ PASS: Valid password with uppercase and number - 'Password123'
✓ PASS: Too short (< 8 characters) - 'Pass1' (rejected)
✓ PASS: Missing uppercase letter - 'password123' (rejected)
✓ PASS: Missing number - 'Password' (rejected)
✓ PASS: Valid with all uppercase - 'PASSWORD123'
✓ PASS: Valid with special characters - 'P@ssw0rd'

TEST 2: JWT Secret Validation
JWT_SECRET length: 64 characters
✓ PASS: JWT_SECRET is at least 32 characters
✓ PASS: JWT_SECRET does not contain common weak values

AUTOMATED TEST SUMMARY
1. Password Complexity:     ✓ PASS
2. JWT Secret Validation:   ✓ PASS
3. Rate Limiting:           ⊙ MANUAL TEST

🎉 ALL AUTOMATED TESTS PASSED!
============================================================
```

**Backend Startup:**
- ✓ Application starts successfully with valid JWT_SECRET
- ✓ Application exits with error on invalid/missing JWT_SECRET
- ✓ Rate limiter initialized correctly

**Frontend Integration:**
- ✓ Password requirements displayed on registration page
- ✓ Client-side validation provides immediate feedback
- ✓ Error messages are user-friendly and actionable
- ✓ Existing authentication flow unaffected

## Files Modified

1. **`backend/routers/auth.py`**
   - Added `Request` parameter to login and register endpoints
   - Added rate limiting checks using `limiter.check_limit()`
   - Updated docstrings to document rate limits

2. **`backend/models/pydantic_schemas.py`**
   - Added `re` import for regex validation
   - Updated `UserCreate.password` field description
   - Added `validate_password()` field validator
   - Updated `UserLogin.password` to skip validation on login

3. **`backend/auth/jwt_handler.py`**
   - Added `sys` import for exit handling
   - Added JWT_SECRET validation at module load time
   - Validates length (32+ chars) and weak secret detection
   - Application exits with clear error message on failure

4. **`frontend/src/pages/RegisterPage.jsx`**
   - Added `validatePassword()` function
   - Added password complexity check before API call
   - Added password requirements hint text below input field
   - Updated error messages for clarity

5. **`backend/test_security.py`** (new file)
   - Automated test suite for security features
   - Password complexity validation tests
   - JWT secret validation tests
   - Manual test instructions for rate limiting

6. **`backend/AUTH_IMPLEMENTATION.md`** (this file)
   - Complete documentation of security features
   - Implementation details and code examples
   - Testing procedures and verification results
   - Deployment best practices

## Maintenance

### Regular Security Reviews

- Review rate limiting thresholds quarterly
- Update password complexity requirements based on NIST guidelines
- Rotate JWT_SECRET annually or on exposure
- Audit authentication logs for suspicious patterns
- Update dependencies regularly (especially security-related)

### Known Limitations

1. **Rate limiting by IP address**
   - Can be bypassed by attackers using multiple IPs
   - Consider implementing account-level rate limiting
   - May affect users behind shared NAT/proxy

2. **Password complexity**
   - Current rules are basic (length, uppercase, number)
   - Consider adding lowercase and special character requirements
   - Consider implementing password strength meter

3. **JWT tokens**
   - No token revocation mechanism (tokens valid until expiration)
   - Consider implementing refresh tokens for longer sessions
   - Consider implementing token blacklist for logout/revocation

## References

- FastAPI Security: https://fastapi.tiangolo.com/tutorial/security/
- SlowAPI Documentation: https://slowapi.readthedocs.io/
- OWASP Authentication Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html
- NIST Password Guidelines: https://pages.nist.gov/800-63-3/sp800-63b.html

---

**Last Updated:** December 2024  
**Version:** 1.0  
**Author:** ADMIT Development Team
