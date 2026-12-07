"""
Regenerate embeddings for updated KB entries
"""
import asyncio
import asyncpg
import sys
sys.path.append('backend')

from services.embeddings import embed

# Database connection
DATABASE_URL = "postgresql://postgres.dznavpqrugncpffqgmva:84fkXJQmRSnemuzY123@aws-0-ap-southeast-2.pooler.supabase.com:5432/postgres"

# IDs of entries that need embedding regeneration
ENTRY_IDS = [1, 26, 27, 28, 29, 33, 63, 64]


async def main():
    print("=== Regenerate KB Embeddings ===\n")
    
    # Connect
    print("Connecting to database...")
    conn = await asyncpg.connect(DATABASE_URL)
    print("[OK] Connected\n")
    
    try:
        success_count = 0
        
        for i, entry_id in enumerate(ENTRY_IDS, 1):
            print(f"[{i}/{len(ENTRY_IDS)}] Processing entry #{entry_id}...")
            
            # Fetch current content
            row = await conn.fetchrow(
                "SELECT id, title, content FROM knowledge_base WHERE id = $1",
                entry_id
            )
            
            if not row:
                print(f"  [SKIP] Entry not found")
                continue
            
            print(f"  Title: {row['title'][:60]}...")
            
            # Generate new embedding
            try:
                print(f"  Generating embedding...")
                new_embedding = embed(row['content'])
                
                # Update embedding (convert to PostgreSQL vector format)
                await conn.execute(
                    "UPDATE knowledge_base SET embedding = $1::vector WHERE id = $2",
                    str(new_embedding), entry_id
                )
                
                print(f"  [OK] Updated embedding\n")
                success_count += 1
                
            except Exception as e:
                print(f"  [FAILED] {str(e)}\n")
        
        print(f"=== COMPLETE ===")
        print(f"Successfully regenerated {success_count}/{len(ENTRY_IDS)} embeddings")
        
    finally:
        await conn.close()
        print("\n[OK] Database connection closed")


if __name__ == "__main__":
    asyncio.run(main())
