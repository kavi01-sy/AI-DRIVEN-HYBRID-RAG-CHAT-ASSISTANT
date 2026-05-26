# api.py
import asyncio
import os
import time
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from .personalization import personalize_query, expand_query_for_retrieval
from .chroma_retriever import vector_search
from .neo4j_retriever import graph_search
from .llm import call_llama, rewrite_query
from .sync_service import start_observer
from .ollama_manager import init_ollama
from .chitchat import is_greeting, get_greeting_response

# -------------------------
# App initialization
# -------------------------
app = FastAPI(
    title="Hybrid RAG Assistant API",
    description="Role-based personalized chatbot backend",
    version="1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
if os.path.exists(os.path.join(FRONTEND_PATH, "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_PATH, "assets")), name="assets")

# -------------------------
# Request / Response models
# -------------------------
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    question: str
    persona: Optional[str] = "general"
    history: Optional[List[ChatMessage]] = []

# -------------------------
# Endpoints
# -------------------------
@app.get("/")
async def root():
    return FileResponse(os.path.join(FRONTEND_PATH, "main.html"))

async def background_initialization():
    try:
        await asyncio.to_thread(init_ollama)
        await asyncio.to_thread(start_observer)
    except Exception as e:
        print(f"Error during initialization: {e}")

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(background_initialization())

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    print("\n" + "="*50)
    print(f"NEW REQUEST: {request.question}")
    print("="*50)
    # 0. Fast Path
    start_fast = time.time()
    is_chit = is_greeting(request.question)
    print(f"DEBUG: Checking chitchat for '{request.question}' -> {is_chit}")
    
    if is_chit:
        print(f"DEBUG: Fast path triggered for: {request.question}")
        response_text = get_greeting_response(request.question)
        async def fast_stream():
            yield " " # Flush headers
            yield response_text
        return StreamingResponse(fast_stream(), media_type="text/plain")

    try:
        # 1. Async Rewrite bypassed for speed (Llama 3 optimization)
        # import time (Moved to top)
        start_time = time.time()
        print(f"DEBUG: Skipping rewrite for speed...")
        history_list = [{"role": h.role, "content": h.content} for h in request.history]
        search_query = await rewrite_query(request.question, history_list)
        # search_query = request.question
        print(f"DEBUG: Rewrite finished in {time.time() - start_time:.2f}s. Query: {search_query}")
        
        # 2. Parallel Async Retrieval
        # Use to_thread for synchronous RAG functions
        retrieval_start = time.time()
        print(f"DEBUG: Starting retrieval...")
        
        # Expand query for better retrieval (e.g. Germicidal -> UVKey)
        expanded_search_query = expand_query_for_retrieval(search_query)
        if expanded_search_query != search_query:
            print(f"DEBUG: Query expanded to: {expanded_search_query}")

        vector_task = asyncio.to_thread(vector_search, expanded_search_query, top_k=4)
        graph_task = asyncio.to_thread(graph_search, expanded_search_query, limit=4)
        
        vector_results, graph_results = await asyncio.gather(vector_task, graph_task)
        print(f"DEBUG: Retrieval finished in {time.time() - retrieval_start:.2f}s")
        print(f"DEBUG: Found {len(vector_results)} vector documents and {len(graph_results)} graph nodes.")

        # 3. Context Preparation
        print(f"DEBUG: Preparing context...")
        vector_context = [doc.get("text", "")[:800] for doc in vector_results]
        for i, text in enumerate(vector_context):
            print(f"  [Vector {i+1}] {text[:50]}...")

        graph_context = []
        for i, node in enumerate(graph_results):
            # Only take meaningful properties to avoid noise
            important_keys = ["text", "content", "description", "name", "title"]
            node_text = ""
            for k in important_keys:
                if k in node and node[k]:
                    node_text += f"{k}: {node[k]} "
            
            if not node_text:
                # Fallback to general text if no important keys found, but skip long URLs/blobs
                node_text = " ".join([str(v) for k, v in node.items() if k not in ["id", "labels"] and not str(v).startswith("http")])
            
            # Final truncation to keep the prompt lean
            node_text = node_text[:500].strip()
            if node_text:
                graph_context.append(node_text)
                print(f"  [Graph {i+1}] {node_text[:50]}...")

        # 4. Personalize
        # Note: personalize_query handles detection if persona is 'general'
        prompt = personalize_query(
            user_query=request.question,
            persona=request.persona,
            vector_context=vector_context,
            graph_context=graph_context
        )
        # Re-detect for logging if we want to see what was chosen
        # Or we could modify personalize_query to return the detected persona
        print(f"DEBUG: Persona logic applied. Sending to Llama 3...")

        # 5. Stream
        async def stream_generator():
            print("DEBUG: [stream_generator] BEGIN")
            yield " " # Send initial space to flush headers
            gen_start = time.time()
            first_chunk = True
            print("DEBUG: Streaming Llama 3 Response:")
            try:
                async for chunk in call_llama(prompt):
                     if first_chunk:
                         print(f"DEBUG: First token generated in {time.time() - gen_start:.2f}s")
                         first_chunk = False
                     
                     # Mirror chunk to terminal without adding extra newlines
                     print(chunk, end="", flush=True)
                     yield chunk
            except Exception as e:
                print(f"\nERROR in stream_generator: {e}")
                yield f"\n[Backend Error: {str(e)}]"
            
            print(f"\nDEBUG: Total generation time: {time.time() - gen_start:.2f}s")
            print("="*50 + "\n")

        return StreamingResponse(stream_generator(), media_type="text/plain")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    # Run the server on localhost:8000
    uvicorn.run(app, host="127.0.0.1", port=8000)
