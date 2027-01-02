import os
import re
import requests
from bs4 import BeautifulSoup

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_ID = os.environ.get("CHAT_ID", "")
PRODUCT_URLS = [
    u.strip()
    for u in os.environ.get("PRODUCT_URLS", "").split(",")
    if u.strip()
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}


def send_telegram(message: str) -> None:
    if not BOT_TOKEN or not CHAT_ID:
        print("BOT_TOKEN veya CHAT_ID eksik; mesaj gönderilemedi.")
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    resp = requests.post(
        url,
        json={"chat_id": CHAT_ID, "text": message, "disable_web_page_preview": True},
        timeout=20,
    )
    print(f"Telegram yanıtı: {resp.status_code}")


def check_page(url: str) -> str:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=25)
    except requests.RequestException as exc:
        return f"İstek hatası ({url}): {exc}"

    if resp.status_code in (401, 403, 429):
        return f"Engellendi ({resp.status_code}) - {url}"

    if resp.status_code != 200:
        return f"HTTP {resp.status_code} - {url}"

    soup = BeautifulSoup(resp.text, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else "Başlık yok"

    # Beden kısıtlaması olmadan sayfadaki olası stok/beden ifadelerini topla
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    in_stock_hints = []
    for kw in ["stokta", "tükendi", "out of stock", "in stock", "sepete ekle", "add to cart"]:
        if kw in text.lower():
            in_stock_hints.append(kw)

    summary = ", ".join(in_stock_hints) if in_stock_hints else "belirsiz/dinamik yükleniyor"
    return f"{title} | İpuçları: {summary} | {url}"


def main() -> None:
    if not PRODUCT_URLS:
        print("PRODUCT_URLS tanımlı değil. Kontrol edilecek URL yok.")
        return

    results = [check_page(url) for url in PRODUCT_URLS]
    for line in results:
        print(line)

    # Sadece engellenmemiş veya anlamlı sonuç varsa tek özet göndermek istersen:
    blocked = [r for r in results if r.startswith("Engellendi") or r.startswith("İstek hatası")]
    if len(blocked) == len(results):
        print("Tüm URL'ler engellendi veya hata verdi; Telegram bildirimi atlandı.")
        return

    send_telegram("Stok Kontrol Özeti:\n" + "\n".join(results))


if __name__ == "__main__":
    main()