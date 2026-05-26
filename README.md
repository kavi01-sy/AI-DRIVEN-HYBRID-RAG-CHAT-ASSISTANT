# Hybrid RAG Assistant Hybrid RAG Assistant

A role-based, personalized AI chatbot backend designed for Hybrid RAG Assistant LLC. This system leverages a **Hybrid RAG (Retrieval-Augmented Generation)** architecture combining **Vector Search (ChromaDB)** and **Graph Search (Neo4j)**, powered by a local **Ollama** model (Llama 3), to deliver accurate and context-aware responses about Hybrid RAG Assistant UV Measurement Products.

##  Key Features

- **Hybrid RAG Capabilities**: Merges semantic search (ChromaDB vector store) with relationship-based data retrieval (Neo4j graph database) for high-accuracy answers.
- **Dynamic Persona Personalization**: Automatically adapts the response tone and focus based on the user's query intent:
  -  *Technical Support*: Focuses on specifications, troubleshooting, and manual references.
  -  *Sales Assistant*: Highlights value propositions, pricing inquiries, and purchasing decisions.
  -  *Product Advisor*: Guides users through product comparisons and recommendations.
  -  *General Website Guide*: Provides high-level company overviews and navigational help.
- **Fast Chitchat Bypass**: Optimized static responses for common greetings to quickly interact without LLM overhead.
- **Hallucination Prevention**: Integrated keyword filtering and strict instruction prompting to ensure answers remain strictly bound to Hybrid RAG Assistant products (Product A, LED, Product B).
- **Automated Data Ingestion**: Built-in scripts to crawl HTML websites and parse PDF manuals into the vector and graph storage.

##  Architecture Stack

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Async backend handling)
- **LLM Engine**: [Ollama](https://ollama.com/) running `llama3` (or `phi3:mini`)
- **RAG Orchestration**: [LlamaIndex](https://www.llamaindex.ai/)
- **Embeddings**: HuggingFace (`sentence-transformers/all-mpnet-base-v2`)
- **Vector Database**: [ChromaDB](https://www.trychroma.com/)
- **Graph Database**: [Neo4j](https://neo4j.com/)
- **Frontend**: Lightweight vanilla HTML/JS/CSS single-page application (`main.html`)

##  Project Structure

```text
hybrid-rag-assistant/
├── backend/
│   ├── app/
│   │   ├── api.py              # FastAPI Main Application and routing logic
│   │   ├── chitchat.py         # Static routing for greetings & basic interaction
│   │   ├── chroma_retriever.py # LlamaIndex ChromaDB search logic
│   │   ├── llm.py              # Ollama interface & query rewriting
│   │   ├── neo4j_retriever.py  # Neo4j query and retrieval logic
│   │   ├── personalization.py  # Intent detection & prompt building algorithm
│   │   └── sync_service.py     # Background filesystem sync observer
│   ├── requirements.txt        # Python backend dependencies
│   └── __main__.py             # Entry module for running backend
├── frontend/
│   ├── assets/                 # UI graphics (logos, avatars, gifs)
│   └── main.html               # Chatbot UI
├── ingestion/
│   ├── crawl_site.py           # Web scraping pipeline
│   ├── download_pdf.py         # Automated PDF downloader
│   ├── graph_ingest.py         # Pipeline adding parsed documents to Neo4j
│   └── vector_ingest.py        # Pipeline embedding manuals/html into ChromaDB
├── data/                       # Raw input files (pdfs, website_text, urls)
├── storage/                    # Embedded vector database persistent storage
└── neo4j_server/               # Neo4j initialization scripts
```

## Getting Started

### 1. Prerequisites
- Python 3.10+
- Installed and running instance of **Ollama** with the `llama3` model imported (`ollama run llama3`).
- Installed **Neo4j** Desktop or Docker container running on default port (`bolt://localhost:7687`).

### 2. Environment Setup

Clone the project and set up a virtual environment:

```bash
cd hybrid-rag-assistant
python -m venv myenv
source myenv/bin/activate  # On Windows: myenv\Scripts\activate
pip install -r backend/requirements.txt
```

### 3. Database Credentials (Neo4j)

Ensure your Neo4j server is running and configure the credentials via environment variables before running ingestion scripts or the backend:
```bash
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="your-password"
```

### 4. Data Ingestion (One-time setup)

Before using the chatbot, you must embed the product manuals and website data:

**Vector Database (Chroma):**
```bash
python ingestion/vector_ingest.py
```

**Graph Database (Neo4j):**
```bash
python ingestion/graph_ingest.py
```

### 5. Running the API Server

Start the FastAPI application.

```bash
cd backend
python -m __main__
```
*The server will initialize on `http://127.0.0.1:8000`. It will auto-serve the frontend on the `/` root route.*

### 6. Accessing the Chat UI

Open your browser and navigate to `http://127.0.0.1:8000/`. You will be greeted by the Hybrid RAG Assistant Assistant widget.

##  Core Personalization Logic

When a query is received, it runs through the following pipeline:
1. **Chitchat check**: Bypasses LLM for simple `"hello"` or `"thank you"` messages.
2. **Expansion**: Fills in missing context for better retrieval (e.g., changes `"product b"` to `"Product Product B UVC"`).
3. **Retrieval**: Executes parallel searches inside ChromaDB and Neo4j.
4. **Persona Detection**: Analyzes the query using heuristic keywords to map the user's intent to either a *Technical*, *Sales*, *Product*, or *General* persona.
5. **Dynamic Prompting**: Instructs Llama 3 with specific rules on tone, formatting (Markdown lists), and scope based on the active persona.

## Contributing
For future enhancements, you can update the system instructions in `backend/app/personalization.py` to refine the LLM's behavioral rules or adjust Neo4j Node topologies within `ingestion/graph_ingest.py`.
