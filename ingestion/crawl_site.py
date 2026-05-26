import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from collections import deque

BASE_URL = os.getenv("CRAWL_BASE_URL", "https://www.client20.com")
ALLOWED_DOMAIN = os.getenv("CRAWL_DOMAIN", "client20.com")
MAX_PAGES = 500  # safety limit

DATA_DIR = os.path.join("data")
os.makedirs(DATA_DIR, exist_ok=True)

with open(os.path.join(DATA_DIR, "html_urls.txt"), "w", encoding="utf-8") as f:
    ...
with open(os.path.join(DATA_DIR, "pdf_urls.txt"), "w", encoding="utf-8") as f:
    ...


HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; Hybrid-RAG-Assistant-Crawler/1.0)"
}


def is_valid_url(url: str) -> bool:
    if not url:
        return False
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    if ALLOWED_DOMAIN not in parsed.netloc:
        return False
    if any(url.startswith(x) for x in ["mailto:", "tel:", "javascript:"]):
        return False
    return True


def crawl_site(start_url: str):
    visited = set()
    queue = deque([start_url])

    html_pages = set()
    pdf_links = set()

    page_count = 0

    print("🚀 Starting crawl...\n")

    while queue and len(visited) < MAX_PAGES:
        current_url = queue.popleft()

        if current_url in visited:
            continue

        visited.add(current_url)
        page_count += 1

        print(f"[{page_count}] Fetching: {current_url}")

        try:
            response = requests.get(
                current_url,
                headers=HEADERS,
                timeout=10
            )
            if response.status_code != 200:
                print(f"⚠️ Skipped (status {response.status_code})")
                continue
        except Exception as e:
            print(f"❌ Error: {e}")
            continue

        content_type = response.headers.get("Content-Type", "").lower()

        # PDF detection
        if "application/pdf" in content_type or current_url.lower().endswith(".pdf"):
            pdf_links.add(current_url)
            print("📄 PDF found")
            continue

        # Only parse HTML
        if "text/html" not in content_type:
            continue

        html_pages.add(current_url)

        soup = BeautifulSoup(response.text, "html.parser")

        for tag in soup.find_all("a", href=True):
            href = tag["href"].strip()
            full_url = urljoin(current_url, href)

            if not is_valid_url(full_url):
                continue

            if full_url.lower().endswith(".pdf"):
                pdf_links.add(full_url)
            elif full_url not in visited:
                queue.append(full_url)

        if page_count % 10 == 0:
            print(
                f"✅ Progress: {page_count} pages crawled | "
                f"{len(html_pages)} HTML | {len(pdf_links)} PDFs\n"
            )

    return html_pages, pdf_links


if __name__ == "__main__":
    html_pages, pdf_links = crawl_site(BASE_URL)

    print("\n🏁 CRAWL COMPLETE")
    print(f"HTML pages found: {len(html_pages)}")
    print(f"PDF files found: {len(pdf_links)}")

    html_path = os.path.join(DATA_DIR, "html_urls.txt")
    pdf_path = os.path.join(DATA_DIR, "pdf_urls.txt")

    with open(html_path, "w", encoding="utf-8") as f:
        for url in sorted(html_pages):
            f.write(url + "\n")

    with open(pdf_path, "w", encoding="utf-8") as f:
        for url in sorted(pdf_links):
            f.write(url + "\n")

    print("\n📁 Saved:")
    print(f" - {html_path}")
    print(f" - {pdf_path}")
