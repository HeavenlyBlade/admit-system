"""
Test admin login security improvements.
Run with: python test_admin_security.py
"""
from pydantic import ValidationError
from models.pydantic_schemas import LoginRequest

def test_admin_password_complexity():
    """Test that LoginRequest enforces password complexity rules."""
    
    # Test 1: Valid password
    try:
        valid = LoginRequest(username="admin", password="Admin123")
        print("✅ Test 1 PASSED: Valid password accepted (Admin123)")
    except ValidationError as e:
        print(f"❌ Test 1 FAILED: Valid password rejected: {e}")
    
    # Test 2: Too short (< 8 chars)
    try:
        LoginRequest(username="admin", password="Short1A")
        print("❌ Test 2 FAILED: Short password accepted (should reject < 8 chars)")
    except ValidationError as e:
        if "at least 8 characters" in str(e):
            print("✅ Test 2 PASSED: Short password rejected")
        else:
            print(f"❌ Test 2 FAILED: Wrong error message: {e}")
    
    # Test 3: No uppercase
    try:
        LoginRequest(username="admin", password="admin1234")
        print("❌ Test 3 FAILED: No uppercase password accepted (should require uppercase)")
    except ValidationError as e:
        if "uppercase letter" in str(e):
            print("✅ Test 3 PASSED: No uppercase password rejected")
        else:
            print(f"❌ Test 3 FAILED: Wrong error message: {e}")
    
    # Test 4: No number
    try:
        LoginRequest(username="admin", password="AdminPassword")
        print("❌ Test 4 FAILED: No number password accepted (should require number)")
    except ValidationError as e:
        if "number" in str(e):
            print("✅ Test 4 PASSED: No number password rejected")
        else:
            print(f"❌ Test 4 FAILED: Wrong error message: {e}")
    
    # Test 5: Old weak password (6 chars)
    try:
        LoginRequest(username="admin", password="admin1")
        print("❌ Test 5 FAILED: Weak password accepted (should reject < 8 chars)")
    except ValidationError as e:
        if "at least 8 characters" in str(e):
            print("✅ Test 5 PASSED: Weak password rejected")
        else:
            print(f"❌ Test 5 FAILED: Wrong error message: {e}")
    
    # Test 6: Current admin password should work
    try:
        current = LoginRequest(username="admin", password="Admin123")
        print("✅ Test 6 PASSED: Current admin password 'Admin123' accepted")
    except ValidationError as e:
        print(f"❌ Test 6 FAILED: Current admin password rejected: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("Admin Login Security Test")
    print("=" * 60)
    test_admin_password_complexity()
    print("=" * 60)
    print("\nRate limiting can only be tested with actual HTTP requests.")
    print("Admin login endpoint: POST /api/admin/login")
    print("Rate limit: 3 requests per minute per IP")
    print("=" * 60)
