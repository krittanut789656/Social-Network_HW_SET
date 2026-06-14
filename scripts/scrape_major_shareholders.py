"""Scrape major shareholders for each SET50 stock from the SET website.

Uses Playwright to bypass Cloudflare, then calls the SET API via requests
with captured cookies for all 50 SET50 symbols.
"""
import asyncio
import logging
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from playwright.async_api import async_playwright

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

SET_STOCK_LIST_URL = "https://www.set.or.th/api/set/stock/list"
SET50_OVERVIEW_URL = "https://www.set.or.th/th/market/index/set50/overview"

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data"
REQUEST_DELAY = 1.0  # seconds between API calls to be respectful


async def get_browser_cookies() -> dict:
    """Open the SET50 page once to pass Cloudflare and capture cookies."""
    logger.info("Launching Playwright to bypass Cloudflare...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        )
        page = await context.new_page()
        await page.goto(SET50_OVERVIEW_URL, wait_until="networkidle", timeout=30000)
        await asyncio.sleep(3)
        cookies = await context.cookies()
        cookie_dict = {c["name"]: c["value"] for c in cookies}
        await browser.close()
    logger.info(f"Captured {len(cookie_dict)} cookies")
    return cookie_dict


def make_headers(referer: str = None) -> dict:
    return {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9,th;q=0.8",
        "Referer": referer or SET50_OVERVIEW_URL,
        "Origin": "https://www.set.or.th",
    }


def fetch_set50_symbols(cookies: dict) -> list[str]:
    """Fetch SET50 symbols from composition API."""
    url = "https://www.set.or.th/api/set/index/set50/composition?lang=th"
    resp = requests.get(url, headers=make_headers(), cookies=cookies, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    stock_infos = data.get("composition", {}).get("stockInfos", [])
    symbols = [s["symbol"] for s in stock_infos]
    logger.info(f"Got {len(symbols)} SET50 symbols")
    return symbols


def fetch_shareholders(symbol: str, cookies: dict) -> list[dict]:
    """Fetch major shareholders for a given stock symbol."""
    url = f"https://www.set.or.th/api/set/stock/{symbol}/shareholder?lang=th"
    referer = (
        f"https://www.set.or.th/th/market/product/stock/quote/{symbol}/major-shareholders"
    )
    try:
        resp = requests.get(
            url, headers=make_headers(referer), cookies=cookies, timeout=15
        )
        resp.raise_for_status()
        data = resp.json()
        shareholders = data.get("majorShareholders", [])
        return shareholders
    except Exception as e:
        logger.warning(f"Failed to fetch shareholders for {symbol}: {e}")
        return []


def main():
    """Main entry point."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    start = time.time()

    # Step 1: Get cookies from Playwright
    cookies = asyncio.run(get_browser_cookies())

    # Step 2: Get SET50 symbols
    symbols = fetch_set50_symbols(cookies)

    # Step 3: Fetch shareholders for each symbol
    all_rows = []
    scraped_at = datetime.now().isoformat()

    for i, symbol in enumerate(symbols):
        logger.info(f"[{i + 1}/{len(symbols)}] Fetching shareholders for {symbol}...")
        shareholders = fetch_shareholders(symbol, cookies)

        # Take top 5 only
        top5 = [sh for sh in shareholders if sh.get("sequence", 99) <= 5]
        if not top5:
            # Sort by sequence and take first 5
            top5 = sorted(shareholders, key=lambda x: x.get("sequence", 99))[:5]

        for sh in top5:
            all_rows.append({
                "symbol": symbol,
                "shareholder_rank": sh.get("sequence", 0),
                "shareholder_name": sh.get("name", "").strip(),
                "shares": sh.get("numberOfShare", 0),
                "holding_percent": sh.get("percentOfShare", None),
                "source_url": (
                    f"https://www.set.or.th/th/market/product/stock/quote/"
                    f"{symbol}/major-shareholders"
                ),
                "scraped_at": scraped_at,
            })

        time.sleep(REQUEST_DELAY)

    # Step 4: Save
    df = pd.DataFrame(all_rows)
    output_path = OUTPUT_DIR / "major_shareholders.csv"
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    logger.info(f"Saved {len(df)} shareholder records to {output_path}")

    # Summary
    companies_with_data = df["symbol"].nunique()
    logger.info(f"Companies with shareholder data: {companies_with_data}/{len(symbols)}")

    elapsed = time.time() - start
    logger.info(f"Done in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
