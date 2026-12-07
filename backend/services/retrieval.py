"""
Retrieval service for semantic search using pgvector.
Performs cosine similarity search and confidence scoring.
"""
from typing import List, Dict, Any, Optional
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
import os
import re
import logging

from models.schemas import KnowledgeBase, KBCategory
from services.embeddings import embed

logger = logging.getLogger(__name__)

# Confidence threshold from environment (default 0.35)
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.35"))

# Lightweight Tagalog/Taglish -> English admissions synonym map for English embeddings
_TAGLISH_SYNONYMS = {
    "magkano": "tuition fee cost payment",
    "bayad": "payment fee tuition",
    "matrikula": "tuition fee",
    "iskolar": "scholarship financial aid",
    "iskolarsyip": "scholarship financial aid",
    "kailangan": "requirements documents",
    "dokumento": "requirements documents",
    "papeles": "requirements documents",
    "paano": "how steps process",
    "enroll": "enrollment steps process",
    "mag-enroll": "enrollment steps process",
    "pasukan": "enrollment schedule academic calendar",
    "kurso": "programs courses offered",
    "kolehiyo": "college HED higher education",
    "lipat": "transferee transfer requirements",
    "saan": "location office contact",
    "oras": "office hours schedule",
    "numero": "contact phone number",
}


def normalize_taglish_query(query: str) -> str:
    """
    Append English admissions synonyms when common Tagalog/Taglish terms appear,
    improving retrieval recall with English-centric embedding models.
    """
    tokens = re.findall(r"[a-zA-Z0-9\-]+", query.lower())
    expansions = []
    for tok in tokens:
        if tok in _TAGLISH_SYNONYMS:
            expansions.append(_TAGLISH_SYNONYMS[tok])
    if not expansions:
        return query
    return f"{query} ({' '.join(dict.fromkeys(expansions))})"


class KBMatch:
    """Container for knowledge base search match"""
    def __init__(self, kb_entry: KnowledgeBase, similarity_score: float, category: KBCategory = None):
        self.id = kb_entry.id
        self.title = kb_entry.title
        self.content = kb_entry.content
        self.category_id = kb_entry.category_id
        self.similarity_score = similarity_score
        self.category = category
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "category_id": self.category_id,
            "similarity_score": self.similarity_score,
            "category_name": self.category.name if self.category else None,
            "department": self.category.department if self.category else None,
        }


async def search_kb(
    db: AsyncSession,
    query_embedding: List[float],
    top_k: int = 5,
    query_text: Optional[str] = None,
) -> List[KBMatch]:
    """
    Perform hybrid search (pgvector semantic similarity + PostgreSQL full-text search
    combined via Reciprocal Rank Fusion) against the knowledge base.

    Falls back cleanly to pure vector search when query_text is omitted or FTS
    produces no keyword hits.
    """
    try:
        embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"
        candidate_k = max(top_k * 3, 15)

        # 1. Dense semantic search via pgvector
        vec_query = text("""
            SELECT 
                kb.id,
                kb.category_id,
                kb.title,
                kb.content,
                kb.is_active,
                kb.updated_by,
                kb.updated_at,
                1 - (kb.embedding <=> CAST(:embedding AS vector)) AS similarity_score
            FROM knowledge_base kb
            WHERE kb.is_active = true
            ORDER BY kb.embedding <=> CAST(:embedding AS vector)
            LIMIT :candidate_k
        """)
        vec_result = await db.execute(vec_query, {"embedding": embedding_str, "candidate_k": candidate_k})
        vec_rows = vec_result.fetchall()

        if not vec_rows:
            logger.warning("No active KB entries found")
            return []

        # 2. Sparse full-text keyword search (best-effort, never fails retrieval)
        fts_ranks: Dict[int, int] = {}
        fts_rows_by_id: Dict[int, Any] = {}
        if query_text and query_text.strip():
            try:
                fts_query = text("""
                    SELECT
                        kb.id,
                        kb.category_id,
                        kb.title,
                        kb.content,
                        kb.is_active,
                        kb.updated_by,
                        kb.updated_at,
                        1 - (kb.embedding <=> CAST(:embedding AS vector)) AS similarity_score,
                        ts_rank_cd(
                            to_tsvector('english', kb.title || ' ' || kb.content),
                            plainto_tsquery('english', :qtext)
                        ) AS kw_rank
                    FROM knowledge_base kb
                    WHERE kb.is_active = true
                      AND to_tsvector('english', kb.title || ' ' || kb.content) @@ plainto_tsquery('english', :qtext)
                    ORDER BY kw_rank DESC
                    LIMIT :candidate_k
                """)
                fts_res = await db.execute(
                    fts_query,
                    {"embedding": embedding_str, "qtext": query_text.strip(), "candidate_k": candidate_k},
                )
                for rank_idx, row in enumerate(fts_res.fetchall(), start=1):
                    fts_ranks[row[0]] = rank_idx
                    fts_rows_by_id[row[0]] = row
            except Exception as fts_err:
                logger.debug(f"FTS hybrid boost skipped: {fts_err}")

        # 3. Reciprocal Rank Fusion (RRF, k=60)
        rrf_k = 60
        rows_by_id: Dict[int, Any] = {}
        rrf_scores: Dict[int, float] = {}

        for rank_idx, row in enumerate(vec_rows, start=1):
            kb_id = row[0]
            rows_by_id[kb_id] = row
            rrf_scores[kb_id] = rrf_scores.get(kb_id, 0.0) + 1.0 / (rrf_k + rank_idx)

        for kb_id, rank_idx in fts_ranks.items():
            if kb_id not in rows_by_id:
                rows_by_id[kb_id] = fts_rows_by_id[kb_id]
            # Slight weight on keyword match for exact acronyms/codes (SHS, TESDA, ABM, etc.)
            rrf_scores[kb_id] = rrf_scores.get(kb_id, 0.0) + 1.0 / (rrf_k + rank_idx)

        sorted_ids = sorted(rrf_scores.keys(), key=lambda kid: rrf_scores[kid], reverse=True)[:top_k]
        selected_rows = [rows_by_id[kid] for kid in sorted_ids]

        # Fetch categories for matched entries
        category_ids = list({row[1] for row in selected_rows})
        category_result = await db.execute(
            select(KBCategory).where(KBCategory.id.in_(category_ids))
        )
        categories = {cat.id: cat for cat in category_result.scalars().all()}

        # Build KBMatch objects
        matches = []
        for row in selected_rows:
            kb_entry = KnowledgeBase(
                id=row[0],
                category_id=row[1],
                title=row[2],
                content=row[3],
                is_active=row[4],
                updated_by=row[5],
                updated_at=row[6],
            )
            similarity_score = float(row[7])
            category = categories.get(kb_entry.category_id)
            matches.append(KBMatch(kb_entry, similarity_score, category))

        # Keep highest semantic similarity first so confidence check reflects best semantic match
        matches.sort(key=lambda m: m.similarity_score, reverse=True)
        logger.info(
            f"Hybrid search returned {len(matches)} matches "
            f"(best semantic score: {matches[0].similarity_score:.3f}, FTS hits: {len(fts_ranks)})"
        )
        return matches

    except Exception as e:
        logger.error(f"Error during KB search: {str(e)}")
        raise RuntimeError(f"Knowledge base search failed: {str(e)}")


def calculate_confidence(similarity_score: float) -> float:
    """
    Calculate confidence score from similarity.
    
    Args:
        similarity_score: Cosine similarity (0.0 to 1.0)
        
    Returns:
        float: Confidence score (0.0 to 1.0)
    """
    # For now, confidence = similarity
    # Could be extended with more sophisticated logic
    return max(0.0, min(1.0, similarity_score))


def is_high_confidence(similarity_score: float) -> bool:
    """
    Check if similarity score exceeds confidence threshold.
    
    Args:
        similarity_score: Best match similarity score
        
    Returns:
        bool: True if confidence is high enough for LLM generation
    """
    confidence = calculate_confidence(similarity_score)
    return confidence >= CONFIDENCE_THRESHOLD


async def retrieve_relevant_context(
    db: AsyncSession,
    query: str,
    top_k: int = 5
) -> tuple[List[KBMatch], bool]:
    """
    End-to-end retrieval: embed query, search KB, check confidence.
    
    Args:
        db: Database session
        query: User query text
        top_k: Number of matches to retrieve
        
    Returns:
        tuple: (List of KB matches, is_high_confidence flag)
    """
    # Normalize Taglish queries for stronger English-model retrieval
    normalized_query = normalize_taglish_query(query)

    # Generate query embedding
    try:
        query_embedding = embed(normalized_query)
    except Exception as e:
        logger.error(f"Failed to embed query: {str(e)}")
        return [], False
    
    # Hybrid search knowledge base (pgvector + FTS RRF)
    matches = await search_kb(db, query_embedding, top_k, query_text=normalized_query)
    
    if not matches:
        logger.info("No KB matches found, triggering fallback")
        return [], False
    
    # Check confidence
    best_score = matches[0].similarity_score
    is_confident = is_high_confidence(best_score)
    
    logger.info(
        f"Query: '{query[:50]}...' | Best score: {best_score:.3f} | "
        f"Threshold: {CONFIDENCE_THRESHOLD} | High confidence: {is_confident}"
    )
    
    return matches, is_confident
