"""Quick test script for registration endpoint"""
import asyncio
import httpx

async def test_register():
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                "http://localhost:8000/api/auth/register",
                json={
                    "username": "testuser123",
                    "password": "password123",
                    "email": "test123@example.com"
                }
            )
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_register())
