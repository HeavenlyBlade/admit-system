"""
Bulk KB Name Correction Script
Searches for incorrect school name references and fixes them

CORRECT NAMES:
- Full: St Anne College Lucena Inc.
- Acronym: SACLI

WRONG PATTERNS TO FIX:
- St. Anthony → St Anne College Lucena Inc.
- St Anne / Saint Anne (standalone) → SACLI
- SACL → SACLI
- Saint Agnes College of Ligao → St Anne College Lucena Inc.
- ligao → Lucena
"""
import requests
import re
from typing import List, Dict, Any
import json

# API Configuration
BASE_URL = "https://admit-system-backend.onrender.com/api"

import sys
if len(sys.argv) != 3:
    print("Usage: python fix_kb_names.py <admin_email> <admin_password>")
    sys.exit(1)

ADMIN_EMAIL = sys.argv[1]
ADMIN_PASSWORD = sys.argv[2]

# Wrong patterns to search for (case-insensitive)
WRONG_PATTERNS = [
    r'\bSt\.?\s*Anthony\b',          # St. Anthony, St Anthony
    r'\bSt\.?\s*Anne(?!\s+College)\b',  # St. Anne, St Anne (without "College")
    r'\bSaint\s+Anne(?!\s+College)\b',  # Saint Anne (without "College")
    r'\bSACL\b',                      # SACL (old acronym, should be SACLI)
    r'\bSaint\s+Agnes\s+College\s+of\s+Ligao\b',  # Wrong full name
    r'\bligao\b',                     # lowercase ligao
]

# Replacement rules
def fix_school_name(text: str) -> tuple[str, bool]:
    """
    Fix school name references in text.
    Returns (fixed_text, was_modified)
    """
    original = text
    
    # Replace wrong school names with correct ones
    # St. Anthony → St Anne College Lucena Inc.
    text = re.sub(r'\bSt\.?\s*Anthony\b', 'St Anne College Lucena Inc.', text, flags=re.IGNORECASE)
    
    # St. Anne / Saint Anne (without "College") → SACLI
    text = re.sub(r'\bSt\.?\s*Anne(?!\s+College)\b', 'SACLI', text, flags=re.IGNORECASE)
    text = re.sub(r'\bSaint\s+Anne(?!\s+College)\b', 'SACLI', text, flags=re.IGNORECASE)
    
    # Fix SACL (old acronym) → SACLI
    text = re.sub(r'\bSACL\b', 'SACLI', text)
    
    # Fix "Saint Agnes College of Ligao" → "St Anne College Lucena Inc."
    text = re.sub(r'\bSaint\s+Agnes\s+College\s+of\s+Ligao\b', 'St Anne College Lucena Inc.', text, flags=re.IGNORECASE)
    
    # Capitalize standalone "ligao" → should likely be part of full name or removed
    # For now, replace with "Lucena" if standalone
    text = re.sub(r'\bligao\b', 'Lucena', text, flags=re.IGNORECASE)
    
    return text, (text != original)


def login() -> str:
    """Login and get access token"""
    response = requests.post(
        f"{BASE_URL}/admin/login",
        json={"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    response.raise_for_status()
    return response.json()["access_token"]


def fetch_all_kb_entries(token: str) -> List[Dict[str, Any]]:
    """Fetch all KB entries"""
    headers = {"Authorization": f"Bearer {token}"}
    all_entries = []
    page = 1
    per_page = 100
    
    while True:
        response = requests.get(
            f"{BASE_URL}/admin/kb",
            headers=headers,
            params={"page": page, "per_page": per_page}
        )
        response.raise_for_status()
        data = response.json()
        
        entries = data.get("entries", [])
        if not entries:
            break
            
        all_entries.extend(entries)
        total = data.get("total", 0)
        print(f"Fetched {len(all_entries)}/{total} entries...")
        
        if len(all_entries) >= total:
            break
            
        page += 1
    
    return all_entries


def check_entry_for_errors(entry: Dict[str, Any]) -> bool:
    """Check if entry contains any wrong name patterns"""
    combined_text = f"{entry.get('title', '')} {entry.get('content', '')} {entry.get('category', {}).get('name', '')}"
    
    for pattern in WRONG_PATTERNS:
        if re.search(pattern, combined_text, re.IGNORECASE):
            return True
    return False


def update_kb_entry(token: str, entry_id: int, title: str, content: str) -> bool:
    """Update a KB entry via PUT"""
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.put(
        f"{BASE_URL}/admin/kb/{entry_id}",
        headers=headers,
        json={
            "title": title,
            "content": content
        }
    )
    
    if response.status_code == 200:
        return True
    else:
        print(f"Failed to update entry {entry_id}: {response.status_code} - {response.text}")
        return False


def main():
    print("=== ADMIT KB Name Correction Script ===\n")
    
    # Step 1: Login
    print("Logging in...")
    token = login()
    print("[OK] Logged in successfully\n")
    
    # Step 2: Fetch all entries
    print("Fetching all KB entries...")
    entries = fetch_all_kb_entries(token)
    print(f"[OK] Fetched {len(entries)} total entries\n")
    
    # Step 3: Identify entries with errors
    print("Scanning for incorrect school names...")
    problematic_entries = []
    
    for entry in entries:
        if check_entry_for_errors(entry):
            problematic_entries.append(entry)
    
    print(f"[OK] Found {len(problematic_entries)} entries with incorrect names\n")
    
    if not problematic_entries:
        print("No entries need correction. Exiting.")
        return
    
    # Step 4: Show preview
    print("=== PREVIEW OF CHANGES ===\n")
    for i, entry in enumerate(problematic_entries[:5], 1):  # Show first 5
        cat_name = entry.get('category', {}).get('name', 'N/A') if isinstance(entry.get('category'), dict) else 'N/A'
        print(f"Entry #{entry['id']} - {cat_name}")
        print(f"Title: {entry.get('title', '')[:100]}...")
        print(f"Content: {entry.get('content', '')[:100]}...")
        print()
    
    if len(problematic_entries) > 5:
        print(f"... and {len(problematic_entries) - 5} more entries\n")
    
    # Step 5: Auto-confirm (non-interactive mode)
    print(f"\nProceeding to update {len(problematic_entries)} entries...\n")
    
    # Step 6: Perform updates
    print("\n=== UPDATING ENTRIES ===\n")
    success_count = 0
    
    for i, entry in enumerate(problematic_entries, 1):
        entry_id = entry['id']
        title = entry.get('title', '')
        content = entry.get('content', '')
        
        # Fix each field
        fixed_title, t_changed = fix_school_name(title)
        fixed_content, c_changed = fix_school_name(content)
        
        if t_changed or c_changed:
            print(f"[{i}/{len(problematic_entries)}] Updating entry #{entry_id}...")
            
            if update_kb_entry(token, entry_id, fixed_title, fixed_content):
                success_count += 1
                print(f"  [OK] Updated")
            else:
                print(f"  [FAILED]")
        else:
            print(f"[{i}/{len(problematic_entries)}] Entry #{entry_id} - no changes needed after detailed check")
    
    print(f"\n=== COMPLETE ===")
    print(f"Successfully updated {success_count}/{len(problematic_entries)} entries")
    print("\nNote: Embeddings will be automatically regenerated by the backend.")


if __name__ == "__main__":
    main()
