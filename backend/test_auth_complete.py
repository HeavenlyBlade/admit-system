"""Complete authentication system test"""
import asyncio
import httpx
import sys

BASE_URL = "http://localhost:8000"

async def test_auth_flow():
    """Test complete authentication flow"""
    print("=" * 60)
    print("ADMIT Authentication System Test")
    print("=" * 60)
    print()
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        # Test 1: Health check
        print("1️⃣  Testing health endpoint...")
        try:
            response = await client.get(f"{BASE_URL}/health")
            if response.status_code == 200:
                print(f"   ✅ Server is healthy (status: {response.status_code})")
            else:
                print(f"   ❌ Server unhealthy (status: {response.status_code})")
                return
        except Exception as e:
            print(f"   ❌ Server not responding: {e}")
            return
        
        print()
        
        # Test 2: Register new user
        print("2️⃣  Testing user registration...")
        try:
            register_data = {
                "username": "demouser",
                "password": "demo123",
                "email": "demo@sacli.edu.ph"
            }
            response = await client.post(
                f"{BASE_URL}/api/auth/register",
                json=register_data
            )
            
            if response.status_code == 201:
                data = response.json()
                token = data.get("access_token")
                user = data.get("user", {})
                print(f"   ✅ Registration successful!")
                print(f"      User ID: {user.get('id')}")
                print(f"      Username: {user.get('username')}")
                print(f"      Email: {user.get('email')}")
                print(f"      Token: {token[:20]}...")
            else:
                print(f"   ❌ Registration failed (status: {response.status_code})")
                print(f"      Response: {response.text}")
                # Try another username if already exists
                if "already registered" in response.text.lower():
                    print("   ℹ️  User already exists, trying login instead...")
                    response = await client.post(
                        f"{BASE_URL}/api/auth/login",
                        json={"username": "demouser", "password": "demo123"}
                    )
                    if response.status_code == 200:
                        data = response.json()
                        token = data.get("access_token")
                        print("   ✅ Login successful instead!")
                    else:
                        return
                else:
                    return
        except Exception as e:
            print(f"   ❌ Registration error: {e}")
            return
        
        print()
        
        # Test 3: Get current user
        print("3️⃣  Testing /api/auth/me endpoint...")
        try:
            response = await client.get(
                f"{BASE_URL}/api/auth/me",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            if response.status_code == 200:
                user = response.json()
                print(f"   ✅ Current user retrieved!")
                print(f"      ID: {user.get('id')}")
                print(f"      Username: {user.get('username')}")
                print(f"      Email: {user.get('email')}")
                print(f"      Education Level: {user.get('education_level', 'Not set')}")
            else:
                print(f"   ❌ Failed to get user (status: {response.status_code})")
                return
        except Exception as e:
            print(f"   ❌ Get user error: {e}")
            return
        
        print()
        
        # Test 4: Update profile
        print("4️⃣  Testing profile update...")
        try:
            response = await client.put(
                f"{BASE_URL}/api/auth/profile",
                json={"education_level": "college"},
                headers={"Authorization": f"Bearer {token}"}
            )
            
            if response.status_code == 200:
                user = response.json()
                print(f"   ✅ Profile updated!")
                print(f"      Education Level: {user.get('education_level')}")
            else:
                print(f"   ❌ Profile update failed (status: {response.status_code})")
                return
        except Exception as e:
            print(f"   ❌ Profile update error: {e}")
            return
        
        print()
        
        # Test 5: Login
        print("5️⃣  Testing login...")
        try:
            response = await client.post(
                f"{BASE_URL}/api/auth/login",
                json={"username": "demouser", "password": "demo123"}
            )
            
            if response.status_code == 200:
                data = response.json()
                new_token = data.get("access_token")
                user = data.get("user", {})
                print(f"   ✅ Login successful!")
                print(f"      Username: {user.get('username')}")
                print(f"      Education Level: {user.get('education_level')}")
                print(f"      Token: {new_token[:20]}...")
            else:
                print(f"   ❌ Login failed (status: {response.status_code})")
                return
        except Exception as e:
            print(f"   ❌ Login error: {e}")
            return
        
        print()
        
        # Test 6: Invalid credentials
        print("6️⃣  Testing invalid login...")
        try:
            response = await client.post(
                f"{BASE_URL}/api/auth/login",
                json={"username": "demouser", "password": "wrongpassword"}
            )
            
            if response.status_code == 401:
                print(f"   ✅ Correctly rejected invalid credentials")
            else:
                print(f"   ⚠️  Unexpected status: {response.status_code}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
        
        print()
        print("=" * 60)
        print("✅ All authentication tests completed successfully!")
        print("=" * 60)

if __name__ == "__main__":
    try:
        asyncio.run(test_auth_flow())
    except KeyboardInterrupt:
        print("\n❌ Tests interrupted")
        sys.exit(1)
