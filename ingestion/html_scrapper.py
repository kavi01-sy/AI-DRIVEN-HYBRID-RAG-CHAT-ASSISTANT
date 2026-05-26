import os
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse

HTML_URL_FILE = os.path.join("data", "html_urls.txt")
OUTPUT_DIR = os.path.join("data", "website_text")

os.makedirs(OUTPUT_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; Hybrid-RAG-Assistant-HTML-Scraper/1.0)"
}


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def filename_from_url(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.strip("/").replace("/", "_")
    return path if path else "index"


def extract_text_from_html(url: str, index: int, total: int):
    try:
        print(f"[{index}/{total}] 🌐 Scraping: {url}")

        response = requests.get(url, headers=HEADERS, timeout=15)
        if response.status_code != 200:
            print(f"⚠️ Skipped ({response.status_code})")
            return

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove junk
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        text = soup.get_text(separator=" ")
        text = clean_text(text)

        if len(text) < 200:
            print("⚠️ Text too short, skipping")
            return

        filename = filename_from_url(url) + ".txt"
        filepath = os.path.join(OUTPUT_DIR, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(text)

        print(f"✅ Saved: {filename}")

    except Exception as e:
        print(f"❌ Error scraping {url}: {e}")


if __name__ == "__main__":

    if not os.path.exists(HTML_URL_FILE):
        raise FileNotFoundError(
            f"HTML URL file not found: {HTML_URL_FILE}\n"
            "Run crawl_site.py first."
        )

    with open(HTML_URL_FILE, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip()]

    total = len(urls)

    print(f"\n🚀 Starting HTML scraping")
    print(f"📄 Pages to process: {total}\n")

    for index, url in enumerate(urls, start=1):
        extract_text_from_html(url, index, total)

    print("\n🏁 HTML SCRAPING COMPLETE")
    print(f"📁 Text files saved to: {OUTPUT_DIR}")
