import logging
import aiohttp

logger = logging.getLogger(__name__)

OVERPASS_SERVERS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]

# Bounding box queries are much faster than `around` queries
VENUE_QUERY_TEMPLATE = """
[out:json][timeout:90];
(
  node["amenity"="bar"]({south},{west},{north},{east});
  node["amenity"="pub"]({south},{west},{north},{east});
  node["amenity"="biergarten"]({south},{west},{north},{east});
  node["microbrewery"="yes"]({south},{west},{north},{east});
  node["craft"="brewery"]({south},{west},{north},{east});
  node["brewery"]({south},{west},{north},{east});
  node["industrial"="brewery"]({south},{west},{north},{east});
  node["amenity"="restaurant"]["microbrewery"="yes"]({south},{west},{north},{east});
  way["amenity"="bar"]({south},{west},{north},{east});
  way["amenity"="pub"]({south},{west},{north},{east});
  way["amenity"="biergarten"]({south},{west},{north},{east});
  way["microbrewery"="yes"]({south},{west},{north},{east});
  way["craft"="brewery"]({south},{west},{north},{east});
  way["brewery"]({south},{west},{north},{east});
  way["industrial"="brewery"]({south},{west},{north},{east});
  relation["craft"="brewery"]({south},{west},{north},{east});
  relation["microbrewery"="yes"]({south},{west},{north},{east});
);
out center body;
"""


def _lat_lon_to_bbox(lat: float, lon: float, radius_m: int) -> dict:
    deg_lat = radius_m / 111_000
    deg_lon = radius_m / (111_000 * max(0.1, abs(__import__("math").cos(__import__("math").radians(lat)))))
    return {
        "south": lat - deg_lat,
        "north": lat + deg_lat,
        "west": lon - deg_lon,
        "east": lon + deg_lon,
    }


def _classify_venue(tags: dict) -> str:
    amenity = tags.get("amenity", "")
    if tags.get("microbrewery") == "yes" or tags.get("craft") == "brewery" or tags.get("brewery"):
        return "brewery"
    if amenity == "pub":
        return "pub"
    if amenity == "biergarten":
        return "biergarten"
    if amenity == "bar":
        return "bar"
    if amenity == "restaurant":
        return "restaurant"
    return "bar"


def _build_address(tags: dict) -> str | None:
    parts = []
    house = tags.get("addr:housenumber", "")
    street = tags.get("addr:street", "")
    if house or street:
        parts.append(f"{house} {street}".strip())
    city = tags.get("addr:city", "")
    state = tags.get("addr:state", "")
    if city:
        parts.append(city)
    if state:
        parts.append(state)
    return ", ".join(parts) if parts else None


async def search_venues(lat: float, lon: float, radius: int = 3000) -> list[dict]:
    bbox = _lat_lon_to_bbox(lat, lon, radius)
    query = VENUE_QUERY_TEMPLATE.format(**bbox)

    last_error = None
    for server_url in OVERPASS_SERVERS:
        try:
            logger.info(f"Querying Overpass at {server_url}")
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    server_url,
                    data={"data": query},
                    timeout=aiohttp.ClientTimeout(total=120),
                ) as resp:
                    resp.raise_for_status()
                    data = await resp.json(content_type=None)
                    venues = _parse_venues(data)
                    logger.info(f"Found {len(venues)} venues from Overpass")
                    return venues
        except Exception as e:
            logger.warning(f"Overpass server {server_url} failed: {e}")
            last_error = e

    raise last_error or RuntimeError("All Overpass servers failed")


def _parse_venues(data: dict) -> list[dict]:
    venues = []
    seen_ids = set()

    for element in data.get("elements", []):
        osm_id = f"{element['type']}/{element['id']}"
        if osm_id in seen_ids:
            continue
        seen_ids.add(osm_id)

        tags = element.get("tags", {})
        name = tags.get("name")
        if not name:
            continue

        venue_lat = element.get("lat") or element.get("center", {}).get("lat")
        venue_lon = element.get("lon") or element.get("center", {}).get("lon")
        if not venue_lat or not venue_lon:
            continue

        venues.append({
            "osm_id": osm_id,
            "name": name,
            "lat": venue_lat,
            "lon": venue_lon,
            "venue_type": _classify_venue(tags),
            "website": tags.get("website") or tags.get("contact:website"),
            "phone": tags.get("phone") or tags.get("contact:phone"),
            "address": _build_address(tags),
        })

    return venues
