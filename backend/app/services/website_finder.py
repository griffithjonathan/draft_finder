import asyncio
import logging
import re
from urllib.parse import unquote, urlparse

import aiohttp
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

SKIP_DOMAINS = {
    "facebook.com", "yelp.com", "tripadvisor.com", "instagram.com",
    "twitter.com", "x.com", "tiktok.com", "linkedin.com",
    "google.com", "youtube.com", "duckduckgo.com", "wikipedia.org",
    "foursquare.com", "opentable.com", "doordash.com", "grubhub.com",
    "ubereats.com", "restaurantji.com", "chamberofcommerce.com",
    "beeradvocate.com", "untappd.com", "ratebeer.com",
    "colorado.com", "visitgolden.com", "brewing.com",
    "craftbeerspots.com", "homedepot.com", "amazon.com", "walmart.com",
    "target.com", "ebay.com", "lowes.com", "pinterest.com",
    "reddit.com", "mapquest.com", "yellowpages.com", "bbb.org",
    "manta.com", "buzzfile.com", "dandb.com", "bloomberg.com",
    "indeed.com", "glassdoor.com", "zomato.com", "menuism.com",
    "allmenus.com", "menupix.com", "singleplatform.com",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}


def _extract_url_from_ddg(href: str) -> str | None:
    if "uddg=" in href:
        match = re.search(r'uddg=([^&]+)', href)
        if match:
            return unquote(match.group(1))
    return None


def _is_likely_official_site(url: str, venue_name: str, result_title: str = "") -> bool:
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower().replace("www.", "")
    except Exception:
        return False

    for skip in SKIP_DOMAINS:
        if skip in domain:
            return False

    name_lower = venue_name.lower()
    name_words = set(re.findall(r'[a-z]{3,}', name_lower))
    name_words.discard("the")
    name_words.discard("and")

    # Check if the domain or title relates to the venue
    domain_text = domain.replace(".", " ").replace("-", " ").lower()
    title_lower = result_title.lower()

    # Strong signal: venue name appears in the result title
    if name_lower in title_lower:
        return True

    # Check for word overlap between venue name and domain
    domain_words = set(re.findall(r'[a-z]{3,}', domain_text))
    overlap = name_words & domain_words
    if overlap:
        return True

    # Check if significant venue name words appear in the title
    title_words = set(re.findall(r'[a-z]{3,}', title_lower))
    title_overlap = name_words & title_words
    if len(title_overlap) >= 2:
        return True

    return False


async def find_website(venue_name: str, city: str = "") -> str | None:
    query = f"{venue_name} {city} official site"
    url = f"https://html.duckduckgo.com/html/?q={query}"

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                html = await resp.text()
                soup = BeautifulSoup(html, "html.parser")

                for a in soup.select("a.result__a"):
                    href = a.get("href", "")
                    title = a.get_text(strip=True)
                    actual_url = _extract_url_from_ddg(href)
                    if actual_url and _is_likely_official_site(actual_url, venue_name, title):
                        logger.info(f"Found website for '{venue_name}': {actual_url}")
                        return actual_url

    except Exception as e:
        logger.debug(f"Website search failed for '{venue_name}': {e}")

    return None


async def find_websites_batch(
    venues: list[dict], city: str = ""
) -> dict[str, str]:
    """Find websites for multiple venues sequentially. Returns {osm_id: website_url}."""
    results: dict[str, str] = {}
    to_search = [v for v in venues if not v.get("website")]

    if not to_search:
        return results

    logger.info(f"Searching for websites for {len(to_search)} venues...")

    for i, venue in enumerate(to_search):
        url = await find_website(venue["name"], city)
        if url:
            results[venue["osm_id"]] = url
            logger.info(f"  [{i+1}/{len(to_search)}] {venue['name']} -> {url}")
        else:
            logger.info(f"  [{i+1}/{len(to_search)}] {venue['name']} -> not found")

        if i < len(to_search) - 1:
            await asyncio.sleep(1.0)

    logger.info(f"Website discovery complete: found {len(results)}/{len(to_search)}")
    return results
