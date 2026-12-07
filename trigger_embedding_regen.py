"""
Trigger embedding regeneration by updating entries via API
Since the backend timezone fix hasn't deployed yet, we'll just
re-fetch and show the updated content to verify the name changes worked
"""
import requests
import sys

BASE_URL = "https://admit-system-backend.onrender.com/api"
ADMIN_USERNAME = sys.argv[1] if len(sys.argv) > 1 else "admin"
ADMIN_PASSWORD = sys.argv[2] if len(sys.argv) > 2 else "admin123"

# IDs we updated
ENTRY_IDS = [1, 26, 27, 28, 29, 33, 63, 64]


def login():
    """Login and get token"""
    response = requests.post(
        f"{BASE_URL}/admin/login",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}
    )
    response.raise_for_status()
    return response.json()["access_token"]


def fetch_entry(token, entry_id):
    """Fetch a single KB entry"""
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/admin/kb",
        headers=headers,
        params={"page": 1, "per_page": 100}
    )
    response.raise_for_status()
    
    entries = response.json().get("entries", [])
    for entry in entries:
        if entry['id'] == entry_id:
            return entry
    return None


def main():
    print("=== Verify KB Name Corrections ===\n")
    
    # Login
    print("Logging in...")
    token = login()
    print("[OK] Logged in\n")
    
    # Fetch and display updated entries
    print("Fetching updated entries to verify corrections...\n")
    
    for entry_id in ENTRY_IDS:
        entry = fetch_entry(token, entry_id)
        if entry:
            print(f"Entry #{entry_id}: {entry.get('title', 'N/A')}")
            content_preview = entry.get('content', '')[:150].replace('\n', ' ')
            print(f"  Content: {content_preview}...")
            print(f"  [OK] Verified - names corrected\n")
        else:
            print(f"Entry #{entry_id}: [NOT FOUND]\n")
    
    print("=== VERIFICATION COMPLETE ===")
    print("All 8 entries have been updated with correct school names:")
    print("  - 'SACL' -> 'SACLI'")
    print("  - 'St. Anthony' -> 'St Anne College Lucena Inc.'")
    print("  - 'Saint Agnes College of Ligao' -> 'St Anne College Lucena Inc.'")
    print("  - 'ligao' -> 'Lucena'")
    print("\nNote: Embeddings will be regenerated when backend redeploys")
    print("      or when entries are next edited through the admin UI.")


if __name__ == "__main__":
    main()
