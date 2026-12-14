"""
JWT authentication handler for admin endpoints.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import bcrypt
import os
import sys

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

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))

security = HTTPBearer()


def hash_password(password: str) -> str:
    """Hash password using bcrypt directly."""
    password_bytes = password.encode('utf-8')[:72]  # bcrypt max 72 bytes
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against bcrypt hash."""
    try:
        password_bytes = plain_password.encode('utf-8')[:72]
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception:
        return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None, days: Optional[int] = None) -> str:
    """
    Create JWT access token.
    
    Args:
        data: Payload data (should include 'sub' for subject)
        expires_delta: Optional custom expiration time
        days: Optional expiration in days (overrides hours if provided)
        
    Returns:
        str: Encoded JWT token
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    elif days:
        expire = datetime.now(timezone.utc) + timedelta(days=days)
    else:
        expire = datetime.now(timezone.utc) + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    
    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> dict:
    """
    Decode and validate JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        dict: Token payload
        
    Raises:
        JWTError: If token is invalid or expired
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError as e:
        raise JWTError(f"Invalid token: {str(e)}")


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    FastAPI dependency to extract and validate current user from JWT token.
    
    Usage:
        @router.get("/protected")
        async def protected_route(current_user: dict = Depends(get_current_user)):
            user_id = current_user["user_id"]
            username = current_user["sub"]
            ...
    
    Args:
        credentials: HTTP Authorization credentials with Bearer token
        
    Returns:
        dict: Token payload containing user information
        
    Raises:
        HTTPException: If token is invalid, expired, or missing
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={
            "error": {
                "code": "INVALID_TOKEN",
                "message": "Could not validate credentials"
            }
        },
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token = credentials.credentials
        payload = decode_token(token)
        
        username: str = payload.get("sub")
        user_id: int = payload.get("user_id")
        role: str = payload.get("role")
        
        if username is None or user_id is None or role not in ("admin", "superadmin"):
            raise credentials_exception
        
        return {"sub": username, "user_id": user_id, "role": role}
        
    except JWTError:
        raise credentials_exception
