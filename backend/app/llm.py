# llm.py
import ollama
from .neo4j_retriever import graph_search
from .chroma_retriever import vector_search
from .personalization import personalize_query

async def rewrite_query(user_query: str, history: list) -> str:
    """
    Uses the LLM to rewrite a potentially vague user query 
    into a specific, search-optimized query.
    """
    if not history:
        return user_query

    history_str = "\n".join([f"{h['role'].upper()}: {h['content']}" for h in history])
    
    rewrite_prompt = f"""
Given the history and a new question, rewrite it to be a standalone search query.
### RULES:
1. PRESERVE specific product names (e.g., PowerPuck, LEDMAP, L-365).
2. If the user mentions a category (e.g., "LED instruments") in a follow-up, INHERIT the product context from the history (e.g., "LED instruments for PowerPuck").
3. DO NOT use pronouns like "it", "them", or "those". Replace them with the actual subjects from the history.
4. Output ONLY the rewritten question.

### HISTORY:
{history_str}
### NEW QUESTION:
{user_query}
### REWRITTEN:
"""
    try:
        response = await ollama.AsyncClient().chat(
            model="llama3",
            messages=[{"role": "user", "content": rewrite_prompt}],
            stream=False,
            options={"temperature": 0}
        )
        return response["message"]["content"].strip()
    except Exception:
        return user_query

def filter_hallucinations(text: str) -> tuple[str, bool]:
    """
    Detect and filter off-topic hallucinations.
    """
    text_lower = text.lower()
    hallucination_keywords = ['simpsons', 'tv show', 'movie', 'episode', 'season', 'channel surfing']
    
    if any(keyword in text_lower for keyword in hallucination_keywords):
        return ("I apologize, but I can only provide information about Hybrid RAG Assistant products and services.", True)
    
    # Simple formatting cleaning
    text = text.replace('•', '-')
    
    return (text, False)

async def call_llama(prompt: str):
    """
    Call phi3:mini via Ollama with streaming and filtering.
    """
    print(f"DEBUG: [call_llama] Calling Ollama with model: llama3...")
    try:
        stream = await ollama.AsyncClient().chat(
            model="llama3",
            messages=[
                {"role": "system", "content": "You are a professional assistant for Hybrid RAG Assistant LLC. ONLY discuss UV measurement. NO off-topic talk. Start directly."},
                {"role": "user", "content": prompt}
            ],
            stream=True,
            options={"temperature": 0, "num_predict": 500}
        )
        print("DEBUG: [call_llama] Ollama stream object received.")
        
        full_response = ""
        async for chunk in stream:
            content = chunk["message"]["content"]
            if content:
                full_response += content
                filtered, is_hallucination = filter_hallucinations(full_response)
                if is_hallucination:
                    print("\nDEBUG: [HALLUCINATION DETECTED] Filtering response...")
                    yield filtered
                    return
                yield content.replace('•', '-')
    except Exception as e:
        yield f"Error calling Ollama: {str(e)}"

def generate_answer(user_query: str, persona: str = "general", neo4j_limit: int = 5, chroma_top_k: int = 5) -> str:
    """
    Legacy compatibility function for synchronous calls.
    """
    # ... logic handled by api.py mostly ...
    pass
