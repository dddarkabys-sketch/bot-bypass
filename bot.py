import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urlunparse
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# Token Anda sudah dimasukkan di sini
TOKEN = "9196691667:AAGkpQnGNYQNlEe6ehX4tFxrD6FvYnM1TcY"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.google.com/"
}

def clean_url(url):
    parsed = urlparse(url)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, "", parsed.fragment))

def extract_links(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    found = set()
    
    for tag in soup.find_all(["a", "iframe", "script"]):
        link = tag.get("href") or tag.get("src")
        if not link:
            continue
        if link.startswith("//"):
            link = "https:" + link
        elif link.startswith("/"):
            link = base_url.rstrip("/") + link
        if link.startswith("http"):
            found.add(link)

    raw_matches = re.findall(r'https?://[^\s"\'<>]+', html)
    for match in raw_matches:
        found.add(match)

    keywords = [".ipa", ".zip", ".apk", "mediafire", "terabox", "mega.nz", "drive.google", "dropbox", "key=", "token="]
    priority = [l for l in found if any(k in l.lower() for k in keywords)]
    others = [l for l in found if l not in priority]
    
    return priority + list(others)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Kirim URL penipuan/scam yang mau di-bypass. Bot akan ekstrak link aslinya.")

async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    if not url.startswith("http"):
        await update.message.reply_text("Format salah. Kirim URL lengkap (http/https).")
        return

    clean = clean_url(url)
    await update.message.reply_text(f"Memproses: {clean}\nTunggu sebentar...")

    try:
        response = requests.get(clean, headers=HEADERS, timeout=15, allow_redirects=True)
        response.raise_for_status()
        html = response.text
    except Exception as e:
        await update.message.reply_text(f"Gagal konek ke server: {str(e)}")
        return

    links = extract_links(html, clean)

    if not links:
        await update.message.reply_text("Tidak ada link yang ditemukan. Situs mungkin memblokir bot atau memakai JS dinamis.")
        return

    result_text = "Link ditemukan:\n\n"
    for i, link in enumerate(links[:20]):
        result_text += f"{i+1}. {link}\n"
    
    if len(links) > 20:
        result_text += f"\n...dan {len(links)-20} link lainnya disembunyikan."

    await update.message.reply_text(result_text, disable_web_page_preview=True)

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))
    print("Bot jalan...")
    app.run_polling()
