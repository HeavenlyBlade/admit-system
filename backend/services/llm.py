"""
LLM service for response generation using Groq API.
Implements grounded generation with fallback mechanism.
"""
from typing import List
import os
import logging
from groq import Groq

from services.retrieval import KBMatch

logger = logging.getLogger(__name__)

# Groq API configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    logger.warning("GROQ_API_KEY not set, LLM service will not function")

# Initialize Groq client lazily
_groq_client = None


def get_groq_client():
    """Get or initialize Groq client lazily"""
    global _groq_client
    if _groq_client is None:
        if not GROQ_API_KEY:
            raise RuntimeError("Groq API client not initialized (missing API key)")
        _groq_client = Groq(api_key=GROQ_API_KEY)
    return _groq_client


# LLM parameters
MODEL_NAME = "openai/gpt-oss-20b"  # 1000 t/s, free tier
TEMPERATURE = 0.3                   # Low for factual consistency
MAX_TOKENS = 1024                   # Raised from 512 — prevents truncation on longer answers


def build_prompt(matches: List[KBMatch], query: str) -> str:
    """Build a grounded prompt using retrieved KB context."""

    system_msg = """You are ADMIT, the official AI admissions assistant of St. Anne College Lucena, Inc. (SACLI).

RULES:
1. Answer ONLY using the context provided below. Never invent facts.
2. If the context does not fully answer the question, say so clearly and direct the user to the right office.
3. If the question is personal, irrelevant, or completely unrelated to SACLI admissions (e.g. "kilala mo mama ko", "magandang babae ka ba", "ano ulam mo"), respond warmly but redirect — example: "Haha, hindi ko alam 'yan, pero kung may tanong ka tungkol sa SACLI admissions, nandito ako! 😊"
4. Support Filipino, Tagalog, and Taglish questions — reply in the same language the user used while keeping official SACLI program names, document names, and office names accurate.
5. Be concise, warm, and helpful. Use bullet points for lists.
6. Always complete your answer fully — never stop mid-sentence.

OFFICE CONTACTS (use when redirecting):
- Admissions / CCO: sacli.admission@gmail.com | 0985-922-8238
- Registrar's Office: sacli.registrar@gmail.com | 710-5624 local 105
- Accounting Office: sacli.acctng@gmail.com | 710-5624 local 103
- TESDA: stanne.tesda@gmail.com"""

    # Build context from top 5 matches
    context_parts = []
    for i, match in enumerate(matches[:5], 1):
        context_parts.append(f"[Context {i}]")
        context_parts.append(f"Title: {match.title}")
        if match.category:
            context_parts.append(f"Category: {match.category.name} ({match.category.department})")
        context_parts.append(f"Content: {match.content}")
        context_parts.append("")

    context = "\n".join(context_parts)

    return f"""{system_msg}

CONTEXT:
{context}

QUESTION: {query}

ANSWER:"""


def generate_response(matches: List[KBMatch], query: str) -> str:
    """Generate a full response using the Groq API."""
    client = get_groq_client()
    prompt = build_prompt(matches, query)

    try:
        logger.info(f"Calling Groq API (model: {MODEL_NAME})")
        completion = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            top_p=0.9,
            # No stop sequences — they were causing premature truncation
        )
        response = completion.choices[0].message.content.strip()
        finish_reason = completion.choices[0].finish_reason

        # If the model ran out of tokens mid-response, append a continuation
        # note rather than returning a truncated sentence.
        if finish_reason == "length":
            logger.warning("Response hit max_tokens limit — appending continuation note")
            response += (
                "\n\n*Para sa kumpletong impormasyon, makipag-ugnayan sa "
                "Admissions Office: sacli.admission@gmail.com | 0985-922-8238*"
            )

        logger.info(f"Generated response ({len(response)} chars, finish_reason={finish_reason})")
        return response

    except Exception as e:
        logger.error(f"Groq API error: {str(e)}")
        raise RuntimeError(f"LLM generation failed: {str(e)}")


def generate_response_streaming(matches: List[KBMatch], query: str):
    """
    Stream a response token-by-token from the Groq API.
    Yields str tokens as they arrive.
    """
    client = get_groq_client()
    prompt = build_prompt(matches, query)

    try:
        logger.info(f"Calling Groq API (streaming, model: {MODEL_NAME})")
        completion = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            top_p=0.9,
            stream=True,
        )

        finish_reason = None
        for chunk in completion:
            if chunk.choices:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    yield delta.content
                # Capture finish_reason from the last chunk
                if chunk.choices[0].finish_reason:
                    finish_reason = chunk.choices[0].finish_reason

        # If truncated, append a continuation note as the final token
        if finish_reason == "length":
            logger.warning("Streaming response hit max_tokens limit — appending continuation note")
            yield (
                "\n\n*Para sa kumpletong impormasyon, makipag-ugnayan sa "
                "Admissions Office: sacli.admission@gmail.com | 0985-922-8238*"
            )

        logger.info(f"Streaming response completed (finish_reason={finish_reason})")

    except Exception as e:
        logger.error(f"Groq streaming API error: {str(e)}")
        raise RuntimeError(f"LLM streaming generation failed: {str(e)}")


def build_fallback_message(query: str) -> str:
    """
    Build a warm fallback message for out-of-scope or low-confidence queries.
    Uses real SACLI contact details.
    """
    query_lower = query.lower()

    # Detect personal / completely irrelevant questions and give a fun redirect
    irrelevant_signals = [
        "kilala", "mama", "papa", "lola", "lolo", "mahal kita", "crush",
        "maganda", "gwapo", "ulam", "kumain", "laro", "joke", "funny",
        "kaibigan", "friend", "tawag", "chat", "kumusta ka",
    ]
    if any(word in query_lower for word in irrelevant_signals):
        return (
            "Haha, 'yan ay wala sa aking knowledge base! 😄 "
            "Pero kung may tanong ka tungkol sa admission, enrollment, "
            "scholarships, o mga program ng SACLI — nandito ako!\n\n"
            "Para sa tulong, makipag-ugnayan sa:\n"
            "📧 sacli.admission@gmail.com\n"
            "📞 0985-922-8238"
        )

    # Route to the right office based on keywords
    if any(w in query_lower for w in ["scholarship", "financial", "aid", "grant",
                                       "iskolarship", "tulong", "libre"]):
        office = "Scholarships and Grants Office"
        contact = "sacli.admission@gmail.com | 0985-922-8238"
    elif any(w in query_lower for w in ["tuition", "fee", "bayad", "payment",
                                         "installment", "receipt", "accounting"]):
        office = "Accounting Office"
        contact = "sacli.acctng@gmail.com | 710-5624 local 103"
    elif any(w in query_lower for w in ["enroll", "admission", "register", "pasok",
                                         "requirements", "document", "tor", "form 138"]):
        office = "Registrar's Office"
        contact = "sacli.registrar@gmail.com | 710-5624 local 105"
    elif any(w in query_lower for w in ["tesda", "technical", "vocational", "nc ii", "nc2"]):
        office = "SACLI TESDA Office"
        contact = "stanne.tesda@gmail.com"
    else:
        office = "Admissions Office"
        contact = "sacli.admission@gmail.com | 0985-922-8238"

    return (
        f"Wala pa akong specific na impormasyon tungkol doon sa aking knowledge base. "
        f"Para sa mas detalyadong sagot, makipag-ugnayan sa **{office}**:\n\n"
        f"📧 {contact}\n"
        f"🏫 SACLI Main Campus, Lucena City\n"
        f"🕐 Lunes–Biyernes, 8:00 AM – 5:00 PM\n\n"
        f"Maaari ka rin bumisita sa campus para sa personal na tulong."
    )


def infer_department_from_query(query: str) -> str:
    """Infer department from query keywords."""
    query_lower = query.lower()

    if "ibed" in query_lower or "basic education" in query_lower:
        return "IBED"
    elif "shs" in query_lower or "senior high" in query_lower:
        return "SHS"
    elif "hed" in query_lower or "college" in query_lower or "higher education" in query_lower:
        return "HED"
    elif "tesda" in query_lower or "technical" in query_lower or "vocational" in query_lower:
        return "TESDA"
    else:
        return "GENERAL"
