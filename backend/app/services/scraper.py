import asyncio
import logging
import re
from urllib.parse import urljoin

import aiohttp
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)

DRAFT_KEYWORDS = [
    "on tap", "draft", "draught", "tap list", "tap wall",
    "what's pouring", "now pouring", "beer menu", "beer list",
    "craft beer", "rotating taps", "house taps", "brewed",
    "hoppy", "malty", "abv", "ibu",
]

MENU_PATH_PATTERNS = [
    "/menu", "/menus", "/beer", "/beers", "/drinks",
    "/tap-list", "/taplist", "/draft", "/drafts",
    "/on-tap", "/ontap", "/beer-menu", "/drink-menu",
    "/food-drink", "/our-beer", "/our-beers", "/tap",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


async def _fetch_page(session: aiohttp.ClientSession, url: str) -> str | None:
    try:
        async with session.get(
            url, headers=HEADERS,
            timeout=aiohttp.ClientTimeout(total=10),
            ssl=False,
            allow_redirects=True,
        ) as resp:
            if resp.status != 200:
                return None
            content_type = resp.headers.get("content-type", "")
            if "text/html" not in content_type and "text/plain" not in content_type:
                return None
            return await resp.text(errors="replace")
    except Exception as e:
        logger.debug(f"fetch failed {url}: {e}")
        return None


def _extract_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "path"]):
        tag.decompose()
    text = soup.get_text(separator="\n", strip=True)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


def _find_menu_links(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = []
    seen = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].lower()
        text = a.get_text(strip=True).lower()
        combined = href + " " + text
        if any(kw in combined for kw in ["menu", "beer", "tap", "draft", "drink", "pour", "food"]):
            full_url = urljoin(base_url, a["href"])
            if full_url.startswith("http") and full_url not in seen:
                seen.add(full_url)
                links.append(full_url)
    return links


def _score_text_relevance(text: str) -> int:
    text_lower = text.lower()
    score = 0
    for kw in DRAFT_KEYWORDS:
        score += text_lower.count(kw)
    beer_pattern = r'\b(?:ipa|stout|porter|lager|pilsner|ale|wheat|sour|hazy|pale ale|amber|kolsch|hefeweizen|saison|gose|brown ale|abv|ibu|pint|growler|crowler)\b'
    score += len(re.findall(beer_pattern, text_lower))
    return score


async def _scrape_with_aiohttp(website: str) -> tuple[str | None, list[str]]:
    """Fast path: fetch with aiohttp, follow menu links."""
    menu_links: list[str] = []
    async with aiohttp.ClientSession() as session:
        home_html = await _fetch_page(session, website)
        if not home_html:
            return None, menu_links

        home_text = _extract_text(home_html)
        menu_links = _find_menu_links(home_html, website)

        for pattern in MENU_PATH_PATTERNS:
            candidate = urljoin(website, pattern)
            if candidate not in menu_links:
                menu_links.append(candidate)

        best_text = home_text
        best_score = _score_text_relevance(home_text)

        tasks = [_fetch_page(session, link) for link in menu_links[:10]]
        if tasks:
            pages = await asyncio.gather(*tasks, return_exceptions=True)
            for page in pages:
                if isinstance(page, str) and page:
                    page_text = _extract_text(page)
                    page_score = _score_text_relevance(page_text)
                    if page_score > best_score:
                        best_score = page_score
                        best_text = page_text

        if best_score >= 1 and len(best_text) > 50:
            return best_text[:15000], menu_links

    return None, menu_links


async def _scrape_with_playwright(website: str, extra_links: list[str]) -> str | None:
    """Slow path: render JS-heavy pages with headless Chrome."""
    urls_to_try = [website]
    for link in extra_links[:3]:
        if link not in urls_to_try:
            urls_to_try.append(link)
    for pattern in ["/menu", "/beer", "/tap-list", "/drinks"]:
        candidate = urljoin(website, pattern)
        if candidate not in urls_to_try:
            urls_to_try.append(candidate)

    best_text = ""
    best_score = 0

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=HEADERS["User-Agent"],
                viewport={"width": 1280, "height": 720},
            )
            context.set_default_timeout(12000)

            for url in urls_to_try[:5]:
                try:
                    page = await context.new_page()
                    await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                    await page.wait_for_timeout(2000)
                    html = await page.content()
                    await page.close()

                    text = _extract_text(html)
                    score = _score_text_relevance(text)

                    if score > best_score:
                        best_score = score
                        best_text = text

                    if score >= 3:
                        break
                except Exception as e:
                    logger.debug(f"Playwright page error for {url}: {e}")
                    continue

            await browser.close()

    except Exception as e:
        logger.error(f"Playwright browser error: {e}")

    if best_score >= 1 and len(best_text) > 50:
        return best_text[:15000]
    return None


async def scrape_venue_website(website: str) -> str | None:
    if not website:
        return None

    if not website.startswith("http"):
        website = "https://" + website

    aio_text, menu_links = await _scrape_with_aiohttp(website)
    if aio_text and len(aio_text) > 100:
        logger.info(f"aiohttp OK for {website} ({len(aio_text)} chars)")
        return aio_text

    logger.info(f"Trying Playwright for {website}")
    pw_text = await _scrape_with_playwright(website, menu_links)
    if pw_text:
        logger.info(f"Playwright OK for {website} ({len(pw_text)} chars)")
        return pw_text

    logger.info(f"No beer content found for {website}")
    return None
