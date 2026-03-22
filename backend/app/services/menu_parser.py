import json
import logging
import os
import re

logger = logging.getLogger(__name__)

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

EXTRACTION_PROMPT = """You are a beer menu parser. Extract all DRAFT / ON TAP beers from the following restaurant or bar menu text.

For each draft beer, extract:
- beer_name: The name of the beer (e.g. "Hazy Little Thing")
- beer_type: The style/type (e.g. "Hazy IPA", "Stout", "Pilsner")
- brewery: The brewery that makes it (e.g. "Sierra Nevada")

Rules:
- ONLY include draft/on-tap beers, NOT bottled or canned beers
- If draft vs bottled is ambiguous, include it
- If you cannot determine the brewery, set it to null
- If you cannot determine the beer_type, make your best guess from the name
- Normalize beer_type to common style names (IPA, Double IPA, Hazy IPA, Stout, Imperial Stout, Porter, Pilsner, Lager, Pale Ale, Amber Ale, Brown Ale, Wheat, Hefeweizen, Kolsch, Saison, Sour, Gose, Belgian, Red Ale, Cream Ale, Blonde Ale, Scottish Ale, Barleywine, Bock, Dunkel, Marzen, ESB, Bitter, Mild, Fruit Beer, Cider)
- Return ONLY a JSON array, no markdown, no explanation

Example: [{"beer_name": "Hazy Little Thing", "beer_type": "Hazy IPA", "brewery": "Sierra Nevada"}]

If no draft beers found, return: []

Menu text:
"""


def _parse_response_json(text: str) -> list[dict]:
    text = text.strip()
    json_match = re.search(r'\[.*\]', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
    return []


async def _parse_with_groq(menu_text: str) -> list[dict] | None:
    if not GROQ_API_KEY:
        return None
    try:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You extract structured beer data from menu text. Respond only with JSON."},
                {"role": "user", "content": EXTRACTION_PROMPT + menu_text[:8000]},
            ],
            temperature=0.1,
            max_tokens=4000,
        )
        result_text = response.choices[0].message.content
        beers = _parse_response_json(result_text)
        return [b for b in beers if b.get("beer_name")]
    except Exception as e:
        logger.error(f"Groq API error: {e}")
        return None


async def parse_menu_for_beers(menu_text: str) -> list[dict]:
    groq_result = await _parse_with_groq(menu_text)
    if groq_result is not None:
        logger.info(f"Groq extracted {len(groq_result)} beers")
        return groq_result

    logger.info("Groq unavailable, using regex fallback")
    return _regex_fallback(menu_text)


def _regex_fallback(text: str) -> list[dict]:
    beers = []
    seen = set()

    beer_styles = [
        "double ipa", "hazy ipa", "session ipa", "west coast ipa", "new england ipa",
        "imperial ipa", "ipa",
        "imperial stout", "milk stout", "oatmeal stout", "coffee stout", "chocolate stout",
        "dry stout", "stout",
        "robust porter", "baltic porter", "imperial porter", "smoked porter", "porter",
        "czech pilsner", "german pilsner", "pilsner", "pils",
        "amber lager", "dark lager", "mexican lager", "vienna lager", "lager",
        "american pale ale", "english pale ale", "pale ale",
        "amber ale", "red ale", "irish red",
        "brown ale", "nut brown ale",
        "american wheat", "hefeweizen", "witbier", "wheat",
        "kolsch", "kölsch",
        "saison", "farmhouse ale", "farmhouse",
        "berliner weisse", "gose", "fruited sour", "kettle sour", "sour",
        "belgian blonde", "belgian dubbel", "belgian tripel", "belgian quad", "belgian",
        "blonde ale", "golden ale", "cream ale",
        "scottish ale", "scotch ale", "wee heavy",
        "barleywine",
        "doppelbock", "maibock", "bock",
        "dunkel", "schwarzbier",
        "marzen", "oktoberfest", "festbier",
        "esb", "bitter", "mild",
        "fruit beer", "cider", "hard cider", "mead", "hard seltzer",
    ]

    style_pattern = "|".join(re.escape(s) for s in beer_styles)

    pattern = re.compile(
        rf'([A-Z][A-Za-z\s\'\-\.&]+?)[\s\-–—|:,]+\b({style_pattern})\b',
        re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        name = match.group(1).strip().rstrip("-–—:, ")
        style = match.group(2).strip().title()
        if 3 < len(name) < 60 and name.lower() not in seen:
            seen.add(name.lower())
            beers.append({"beer_name": name, "beer_type": style, "brewery": None})

    reverse_pattern = re.compile(
        rf'\b({style_pattern})\b[\s\-–—|:]+([A-Z][A-Za-z\s\'\-\.&]{{3,50}})',
        re.IGNORECASE,
    )
    for match in reverse_pattern.finditer(text):
        style = match.group(1).strip().title()
        name = match.group(2).strip().rstrip("-–—:, ")
        if 3 < len(name) < 60 and name.lower() not in seen:
            seen.add(name.lower())
            beers.append({"beer_name": name, "beer_type": style, "brewery": None})

    return beers
