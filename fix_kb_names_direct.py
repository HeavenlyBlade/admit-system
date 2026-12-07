"""
Direct database KB name correction script
Bypasses the API and updates directly via SQL
"""
import asyncio
import asyncpg
import re
from typing import List, Tuple

# Database connection from .env
DATABASE_URL = "postgresql+asyncpg://postgres.dznavpqrugncpffqgmva:84fkXJQmRSnemuzY123@aws-0-ap-southeast-2.pooler.supabase.com:5432/postgres"
# Convert asyncpg format
DB_URL_DIRECT = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")

# Wrong patterns
WRONG_PATTERNS = [
    r'\bSt\.?\s*Anthony\b',
    r'\bSt\.?\s*Anne(?!\s+College)\b',
    r'\bSaint\s+Anne(?!\s+College)\b',
    r'\bSACL\b',
    r'\bSaint\s+Agnes\s+College\s+of\s+Ligao\b',
    r'\bligao\b',
]

def fix_school_name(text: str) -> Tuple[str, bool]:
    """Fix school name references in text"""
    original = text
    
    # Replace wrong school names with correct ones
    text = re.sub(r'\bSt\.?\s*Anthony\b', 'St Anne College Lucena Inc.', text, flags=re.IGNORECASE)
    text = re.sub(r'\bSt\.?\s*Anne(?!\s+College)\b', 'SACLI', text, flags=re.IGNORECASE)
    text = re.sub(r'\bSaint\s+Anne(?!\s+College)\b', 'SACLI', text, flags=re.IGNORECASE)
    text = re.sub(r'\bSACL\b', 'SACLI', text)
    text = re.sub(r'\bSaint\s+Agnes\s+College\s+of\s+Ligao\b', 'St Anne College Lucena Inc.', text, flags=re.IGNORECASE)
    text = re.sub(r'\bligao\b', 'Lucena', text, flags=re.IGNORECASE)
    
    return text, (text != original)


def check_for_errors(title: str, content: str) -> bool:
    """Check if entry contains any wrong patterns"""
    combined = f"{title} {content}"
    for pattern in WRONG_PATTERNS:
        if re.search(pattern, combined, re.IGNORECASE):
            return True
    return False


async def main():
    print("=== Direct DB KB Name Correction ===\n")
    
    # Connect to database
    print("Connecting to database...")
    conn = await asyncpg.connect(DB_URL_DIRECT)
    print("[OK] Connected\n")
    
    try:
        # Fetch all KB entries
        print("Fetching KB entries...")
        rows = await conn.fetch("SELECT id, title, content FROM knowledge_base ORDER BY id")
        print(f"[OK] Fetched {len(rows)} entries\n")
        
        # Find problematic entries
        print("Scanning for incorrect names...")
        problematic = []
        for row in rows:
            if check_for_errors(row['title'], row['content']):
                problematic.append(row)
        
        print(f"[OK] Found {len(problematic)} entries with incorrect names\n")
        
        if not problematic:
            print("No entries need correction.")
            return
        
        # Preview
        print("=== PREVIEW ===\n")
        for i, row in enumerate(problematic[:5], 1):
            print(f"Entry #{row['id']}")
            print(f"  Title: {row['title'][:80]}...")
            print(f"  Content: {row['content'][:80]}...\n")
        
        if len(problematic) > 5:
            print(f"... and {len(problematic) - 5} more\n")
        
        # Update
        print("Updating entries...\n")
        success_count = 0
        
        for i, row in enumerate(problematic, 1):
            entry_id = row['id']
            title = row['title']
            content = row['content']
            
            fixed_title, t_changed = fix_school_name(title)
            fixed_content, c_changed = fix_school_name(content)
            
            if t_changed or c_changed:
                print(f"[{i}/{len(problematic)}] Updating entry #{entry_id}...")
                
                try:
                    # Update without touching embedding or updated_at (let triggers handle it)
                    await conn.execute(
                        "UPDATE knowledge_base SET title = $1, content = $2 WHERE id = $3",
                        fixed_title, fixed_content, entry_id
                    )
                    success_count += 1
                    print(f"  [OK] Updated")
                except Exception as e:
                    print(f"  [FAILED] {str(e)}")
            else:
                print(f"[{i}/{len(problematic)}] Entry #{entry_id} - no changes after check")
        
        print(f"\n=== COMPLETE ===")
        print(f"Successfully updated {success_count}/{len(problematic)} entries")
        print("\nNote: You'll need to regenerate embeddings for updated entries.")
        print("Run this SQL to regenerate embeddings:")
        print(f"-- Regenerate embeddings for updated entries --")
        for row in problematic:
            print(f"-- Entry #{row['id']}: {row['title'][:50]}")
        
    finally:
        await conn.close()
        print("\n[OK] Database connection closed")


if __name__ == "__main__":
    asyncio.run(main())
