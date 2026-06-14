"""Scrape SET50 company list from the Stock Exchange of Thailand via their API.

Uses Playwright to bypass Cloudflare protection, then uses requests with the
captured cookies to call the SET JSON API for performance.
"""
import asyncio
import json
import logging
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from playwright.async_api import async_playwright

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

SET50_COMPOSITION_URL = "https://www.set.or.th/api/set/index/set50/composition?lang=th"
SET_STOCK_LIST_URL = "https://www.set.or.th/api/set/stock/list"
SET50_OVERVIEW_URL = "https://www.set.or.th/th/market/index/set50/overview"

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data"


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


def make_headers(referer: str = SET50_OVERVIEW_URL) -> dict:
    return {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9,th;q=0.8",
        "Referer": referer,
        "Origin": "https://www.set.or.th",
    }


def fetch_set50_composition(cookies: dict) -> list[dict]:
    """Fetch the SET50 composition from the SET API."""
    logger.info("Fetching SET50 composition...")
    resp = requests.get(
        SET50_COMPOSITION_URL,
        headers=make_headers(),
        cookies=cookies,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    stock_infos = data.get("composition", {}).get("stockInfos", [])
    logger.info(f"Found {len(stock_infos)} stocks in SET50 composition")
    return stock_infos


def fetch_stock_list(cookies: dict) -> dict:
    """Fetch the full stock list to get company names and sectors."""
    logger.info("Fetching full stock list for company names and sectors...")
    resp = requests.get(
        SET_STOCK_LIST_URL,
        headers=make_headers(),
        cookies=cookies,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    symbols_list = data.get("securitySymbols", [])
    lookup = {}
    for s in symbols_list:
        lookup[s["symbol"]] = {
            "company_name_en": s.get("nameEN", ""),
            "company_name_th": s.get("nameTH", ""),
            "sector": s.get("sector", ""),
            "industry": s.get("industry", ""),
        }
    logger.info(f"Built stock lookup for {len(lookup)} symbols")
    return lookup


def build_set50_companies(stock_infos: list[dict], stock_lookup: dict) -> pd.DataFrame:
    """Build the SET50 companies DataFrame."""
    rows = []
    for s in stock_infos:
        symbol = s.get("symbol", "")
        info = stock_lookup.get(symbol, {})
        rows.append({
            "symbol": symbol,
            "company_name": info.get("company_name_en", ""),
            "company_name_th": info.get("company_name_th", ""),
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
            "source_url": (
                f"https://www.set.or.th/th/market/product/stock/quote/{symbol}/overview"
            ),
        })
    df = pd.DataFrame(rows)
    logger.info(f"Built companies DataFrame with {len(df)} rows")
    return df


def main():
    """Main entry point."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    start = time.time()

    # Step 1: Get browser cookies to bypass Cloudflare
    cookies = asyncio.run(get_browser_cookies())

    # Step 2: Fetch SET50 composition
    stock_infos = fetch_set50_composition(cookies)

    # Step 3: Fetch full stock list for names and sectors
    stock_lookup = fetch_stock_list(cookies)

    # Step 4: Build DataFrame
    df_companies = build_set50_companies(stock_infos, stock_lookup)

    # Step 5: Save
    output_path = OUTPUT_DIR / "set50_companies.csv"
    df_companies.to_csv(output_path, index=False, encoding="utf-8-sig")
    logger.info(f"Saved SET50 companies to {output_path}")

    elapsed = time.time() - start
    logger.info(f"Done in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
