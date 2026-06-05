# AI-DRIVEN-HYBRID-RAG-CHAT-ASSISTANT
A role-based, personalized AI chat assistant built for a UV measurement products company. This system leverages a Hybrid RAG architecture combining Vector Search (ChromaDB) and Graph Search (Neo4j), powered by a local Ollama model (Llama 3), to deliver accurate and context-aware responses about domain-specific product queries.
Key Features

Hybrid RAG: Merges semantic vector search (ChromaDB) with relationship-based graph retrieval (Neo4j) for high-accuracy, context-aware answers.
Dynamic Persona Personalization: Automatically adapts response tone and focus based on user query intent:

Technical Support — specifications, troubleshooting, and manual references
Sales Assistant — value propositions, pricing inquiries, and purchasing decisions
Product Advisor — product comparisons and recommendations
General Website Guide — high-level overviews and navigational help


Fast Chitchat Bypass: Optimized static responses for common greetings, avoiding unnecessary LLM overhead.
Hallucination Prevention: Keyword filtering and strict instruction prompting to keep answers strictly within the product domain.
Automated Data Ingestion: Built-in scripts to crawl HTML websites and parse PDF manuals into vector and graph storage.


Architecture Stack
LayerTechnologyBackend FrameworkFastAPI (async)LLM EngineOllama — llama3 / phi3:miniRAG OrchestrationLlamaIndexEmbeddingsHuggingFace sentence-transformers/all-mpnet-base-v2Vector DatabaseChromaDBGraph DatabaseNeo4jFrontendVanilla HTML / JS / CSS

System Architecture

## System Architecture

```text
hybrid-rag-assistant/
│
├── User Query
│       │
│       ▼
├── FastAPI Backend
│       │
│       ├── Chitchat Check
│       │       ├── Simple greeting ──► Static Response
│       │       └── Domain query
│       │               │
│       │               ▼
│       ├── Query Expansion
│       │               │
│       │               ▼
│       ├── Parallel Retrieval
│       │       ├── ChromaDB (Vector Search)
│       │       └── Neo4j (Graph Traversal)
│       │               │
│       │               ▼
│       ├── Persona Detection
│       │       ├── Technical Support
│       │       ├── Sales Assistant
│       │       ├── Product Advisor
│       │       └── General Guide
│       │               │
│       │               ▼
│       ├── Dynamic Prompt Construction
│       │               │
│       │               ▼
│       └── LLaMA 3 Response Generation
│                       │
│                       ▼
└── Context-aware Response
```
```
Project structure
hybrid-rag-assistant/
│
├── backend/
│       ├── app/
│       │       ├── api.py              # FastAPI main application and routing
│       │       ├── chitchat.py         # Static routing for greetings & basic interaction
│       │       ├── chroma_retriever.py # LlamaIndex ChromaDB search logic
│       │       ├── llm.py              # Ollama interface & query rewriting
│       │       ├── neo4j_retriever.py  # Neo4j query and retrieval logic
│       │       ├── personalization.py  # Intent detection & prompt building
│       │       └── sync_service.py     # Background filesystem sync observer
│       ├── requirements.txt            # Python backend dependencies
│       └── __main__.py                 # Entry module for running backend
│
├── frontend/
│       ├── assets/                     # UI graphics (logos, avatars)
│       └── main.html                   # Chatbot UI
│
├── ingestion/
│       ├── crawl_site.py               # Web scraping pipeline
│       ├── download_pdf.py             # Automated PDF downloader
│       ├── graph_ingest.py             # Neo4j ingestion pipeline
│       └── vector_ingest.py            # ChromaDB embedding pipeline
│
├── data/                               # Raw input files (PDFs, website text, URLs)
├── storage/                            # Persistent vector database storage
└── neo4j_server/                       # Neo4j initialization scripts
```

Getting Started
Prerequisites

Python 3.10+
Ollama installed and running with llama3 model (ollama run llama3)
Neo4j Desktop or Docker running on default port (bolt://localhost:7687)

1. Clone and set up environment
bashgit clone https://github.com/kavi01-sy/hybrid-rag-assistant.git
cd hybrid-rag-assistant
python -m venv myenv
source myenv/bin/activate        # Windows: myenv\Scripts\activate
pip install -r backend/requirements.txt
2. Configure environment variables
Create a .env file (see .env.example):
bashexport NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="your-password"
3. Run data ingestion (one-time setup)
Embed product manuals and website data into the databases:
bash# Vector database (ChromaDB)
python ingestion/vector_ingest.py

# Graph database (Neo4j)
python ingestion/graph_ingest.py
4. Start the backend server
bashcd backend
python -m __main__
Server starts locally on port 8000. The frontend chat UI is auto-served at the root / route.

Core Personalization Pipeline
When a query is received, it passes through this pipeline:

Chitchat check — bypasses LLM for simple greetings ("hello", "thank you")
Query expansion — fills missing context for better retrieval
Parallel retrieval — simultaneous search in ChromaDB (semantic) and Neo4j (relational)
Persona detection — maps user intent to Technical / Sales / Product / General persona using heuristic keyword analysis
Dynamic prompting — instructs LLaMA 3 with persona-specific tone, formatting rules, and domain scope
Response generation — grounded, hallucination-resistant answer delivered to user


Results
MetricValueTest set size36 domain-specific questionsCorrect answers35Response accuracy97.2%Retrieval methodHybrid (vector + graph)LLMLLaMA 3 (via Ollama)

Tech Stack Summary
Python FastAPI LlamaIndex LLaMA 3 Ollama ChromaDB Neo4j HuggingFace Sentence Transformers HTML/CSS/JS

Environment Variables Reference
See .env.example for all required variables. Never commit your .env file.
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password_here

Note
This project was developed during an AI/ML engineering internship. Company-specific data and proprietary product information have been removed from this repository. The architecture, pipeline logic, and all source code are original work.

