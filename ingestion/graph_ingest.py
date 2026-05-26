import os
from urllib.parse import urlparse
from neo4j import GraphDatabase
from bs4 import BeautifulSoup
import requests
import PyPDF2

# ---------------- Config ---------------- #
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password_placeholder")

DATA_DIR = os.path.join("data")
HTML_URL_FILE = os.path.join(DATA_DIR, "html_urls.txt")
PDF_URL_FILE = os.path.join(DATA_DIR, "pdf_urls.txt")
PDF_DIR = os.path.join(DATA_DIR, "pdfs")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; Hybrid-RAG-Assistant-GraphIngest/1.0)"
}

# ---------------- Neo4j Driver ---------------- #
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


# ---------------- Helper Functions ---------------- #
def fetch_html_text(url: str) -> str:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        if resp.status_code != 200:
            return ""
        soup = BeautifulSoup(resp.text, "html.parser")
        return soup.get_text(separator="\n", strip=True)
    except Exception as e:
        print(f"[ERROR] Fetching HTML {url}: {e}")
        return ""


def read_pdf_text(file_path: str) -> str:
    try:
        text = ""
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() or ""
        return text
    except Exception as e:
        print(f"[ERROR] Reading PDF {file_path}: {e}")
        return ""


def create_document_node(tx, title: str, doc_type: str, url: str, content: str):
    tx.run(
        """
        MERGE (d:Document {title: $title, type: $doc_type, url: $url})
        SET d.content = $content
        """,
        title=title,
        doc_type=doc_type,
        url=url,
        content=content
    )


# ---------------- Graph Ingestion ---------------- #
def ingest_graph():
    print("[INFO] Loading HTML and PDF URLs...")
    with open(HTML_URL_FILE, "r", encoding="utf-8") as f:
        html_pages = [line.strip() for line in f if line.strip()]

    with open(PDF_URL_FILE, "r", encoding="utf-8") as f:
        pdf_links = [line.strip() for line in f if line.strip()]

    print(f"[INFO] HTML pages: {len(html_pages)}, PDFs: {len(pdf_links)}")

    with driver.session() as session:
        # ---------------- HTML ---------------- #
        for idx, url in enumerate(html_pages, start=1):
            print(f"[{idx}/{len(html_pages)}] Processing HTML: {url}")
            text = fetch_html_text(url)
            title = urlparse(url).path.split("/")[-1] or "index"
            with session.begin_transaction() as tx:
                create_document_node(tx, title, "html", url, text)
                tx.commit()

        # ---------------- PDF ---------------- #
        for idx, url in enumerate(pdf_links, start=1):
            filename = os.path.basename(urlparse(url).path)
            pdf_file = os.path.join(PDF_DIR, filename)
            if not os.path.exists(pdf_file):
                print(f"[WARNING] PDF not found locally, skipping: {filename}")
                continue
            print(f"[{idx}/{len(pdf_links)}] Processing PDF: {filename}")
            text = read_pdf_text(pdf_file)
            with session.begin_transaction() as tx:
                create_document_node(tx, filename, "pdf", url, text)
                tx.commit()

    print("[SUCCESS] Neo4j ingestion complete!")


# ---------------- Main ---------------- #
if __name__ == "__main__":
    ingest_graph()
