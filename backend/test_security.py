"""
Test script for security improvements:
1. Password complexity validation
2. JWT secret strength validation
3. Rate limiting (manual test instructions provided)
"""
import os
from models.pydantic_schemas import UserCreate
from pydantic import ValidationError


def test_password_validation():
    """Test password complexity requirements"""
    print("\n" + "="*60)
    print("TEST 1: Password Complexity Validation")
    print("="*60)
    
    tests = [
        ("Password123", True, "Valid password with uppercase and number"),
        ("Pass1", False, "Too short (< 8 characters)"),
        ("password123", False, "Missing uppercase letter"),
        ("Password", False, "Missing number"),
        ("PASSWORD123", True, "Valid with all uppercase"),
        ("P@ssw0rd", True, "Valid with special characters"),
    ]
    
    passed = 0
    failed = 0
    
    for password, should_pass, description in tests:
        try:
            user = UserCreate(username="testuser", password=password, email="test@test.com")
            if should_pass:
                print(f"✓ PASS: {description} - '{password}'")
                passed += 1
            else:
                print(f"✗ FAIL: {description} - '{password}' (should have been rejected)")
                failed += 1
        except ValidationError as e:
            if not should_pass:
                print(f"✓ PASS: {description} - '{password}' (rejected: {e.errors()[0]['msg']})")
                passed += 1
            else:
                print(f"✗ FAIL: {description} - '{password}' (should have been accepted)")
                print(f"  Error: {e.errors()[0]['msg']}")
                failed += 1
    
    print(f"\nPassword Validation: {passed} passed, {failed} failed")
    return failed == 0


def test_jwt_secret_validation():
    """Test JWT secret strength validation"""
    print("\n" + "="*60)
    print("TEST 2: JWT Secret Validation")
    print("="*60)
    
    jwt_secret = os.getenv("JWT_SECRET")
    
    if not jwt_secret:
        print("✗ FAIL: JWT_SECRET not set in environment")
        return False
    
    print(f"JWT_SECRET length: {len(jwt_secret)} characters")
    
    # Check length
    if len(jwt_secret) < 32:
        print("✗ FAIL: JWT_SECRET is less than 32 characters")
        return False
    
    print("✓ PASS: JWT_SECRET is at least 32 characters")
    
    # Check for weak secrets
    weak_secrets = ['secret', 'password', 'default', 'changeme', 'admin', '12345678']
    if jwt_secret.lower() in weak_secrets or any(weak in jwt_secret.lower() for weak in weak_secrets):
        print("✗ FAIL: JWT_SECRET contains common/weak values")
        return False
    
    print("✓ PASS: JWT_SECRET does not contain common weak values")
    
    return True


def print_rate_limiting_instructions():
    """Print manual testing instructions for rate limiting"""
    print("\n" + "="*60)
    print("TEST 3: Rate Limiting (Manual Test)")
    print("="*60)
    print("\nTo test rate limiting, start the backend server and use curl or Postman:\n")
    print("1. Start server: python -m uvicorn main:app --host 0.0.0.0 --port 8000\n")
    print("2. Test LOGIN rate limit (5/minute):")
    print('   Run 6 times rapidly:')
    print('   curl -X POST http://localhost:8000/api/auth/login \\')
    print('        -H "Content-Type: application/json" \\')
    print('        -d \'{"username":"test","password":"test"}\'')
    print('   Expected: First 5 requests return 401, 6th returns 429\n')
    print("3. Wait 1 minute, then test REGISTER rate limit (3/minute):")
    print('   Run 4 times rapidly with different usernames:')
    print('   curl -X POST http://localhost:8000/api/auth/register \\')
    print('        -H "Content-Type: application/json" \\')
    print('        -d \'{"username":"user1","password":"Password123"}\'')
    print('   Expected: First 3 may succeed or fail validation, 4th returns 429\n')
    print("="*60)


def main():
    """Run all security tests"""
    print("\n" + "="*60)
    print("ADMIT AUTHENTICATION SECURITY TEST SUITE")
    print("="*60)
    
    # Test 1: Password validation (synchronous, no server needed)
    test1_pass = test_password_validation()
    
    # Test 2: JWT secret validation (synchronous, no server needed)
    test2_pass = test_jwt_secret_validation()
    
    # Test 3: Rate limiting instructions
    print_rate_limiting_instructions()
    
    # Summary
    print("\n" + "="*60)
    print("AUTOMATED TEST SUMMARY")
    print("="*60)
    print(f"1. Password Complexity:     {'✓ PASS' if test1_pass else '✗ FAIL'}")
    print(f"2. JWT Secret Validation:   {'✓ PASS' if test2_pass else '✗ FAIL'}")
    print("3. Rate Limiting:           ⊙ MANUAL TEST (see instructions above)")
    print("="*60)
    
    # Overall result
    if test1_pass and test2_pass:
        print("\n🎉 ALL AUTOMATED TESTS PASSED!")
        print("   Manually test rate limiting using the instructions above.")
        return True
    else:
        print("\n❌ SOME TESTS FAILED")
        return False


if __name__ == "__main__":
    main()
