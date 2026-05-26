import os
import requests
from urllib.parse import urlparse

PDF_URL_FILE = os.path.join("data", "pdf_urls.txt")
PDF_SAVE_DIR = os.path.join("data", "pdfs")

os.makedirs(PDF_SAVE_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; Hybrid-RAG-Assistant-PDF-Downloader/1.0)"
}


def get_filename_from_url(url: str) -> str:
    parsed = urlparse(url)
    filename = os.path.basename(parsed.path)
    return filename if filename else "unknown.pdf"


def download_pdf(url: str, index: int, total: int):
    try:
        filename = get_filename_from_url(url)
        save_path = os.path.join(PDF_SAVE_DIR, filename)

        if os.path.exists(save_path):
            print(f"[{index}/{total}] ⏭️ Already exists: {filename}")
            return

        print(f"[{index}/{total}] 📥 Downloading: {filename}")

        response = requests.get(url, headers=HEADERS, timeout=20)

        if response.status_code != 200:
            print(f"⚠️ Failed ({response.status_code}): {url}")
            return

        with open(save_path, "wb") as f:
            f.write(response.content)

        print(f"✅ Saved: {filename}")

    except Exception as e:
        print(f"❌ Error downloading {url}: {e}")


if __name__ == "__main__":

    if not os.path.exists(PDF_URL_FILE):
        raise FileNotFoundError(
            f"PDF URL file not found: {PDF_URL_FILE}\n"
            "Run crawl_site.py first."
        )

    with open(PDF_URL_FILE, "r", encoding="utf-8") as f:
        pdf_urls = [line.strip() for line in f if line.strip()]

    total = len(pdf_urls)

    print(f"\n🚀 Starting PDF download")
    print(f"📄 Total PDFs found: {total}\n")

    for index, url in enumerate(pdf_urls, start=1):
        download_pdf(url, index, total)

    print("\n🏁 PDF DOWNLOAD COMPLETE")
    print(f"📁 PDFs saved to: {PDF_SAVE_DIR}")
