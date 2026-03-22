from pydantic import BaseModel
from datetime import datetime


class VenueBase(BaseModel):
    osm_id: str
    name: str
    lat: float
    lon: float
    venue_type: str | None = None
    website: str | None = None
    phone: str | None = None
    address: str | None = None


class VenueOut(VenueBase):
    id: int
    last_fetched: datetime | None = None
    beer_count: int = 0

    class Config:
        from_attributes = True


class BeerBase(BaseModel):
    beer_name: str
    beer_type: str | None = None
    brewery: str | None = None
    description: str | None = None


class BeerOut(BeerBase):
    id: int
    venue_id: int
    venue_name: str | None = None
    last_scraped: datetime | None = None

    class Config:
        from_attributes = True


class VenueSearchParams(BaseModel):
    lat: float
    lon: float
    radius: int = 3000  # meters


class ScrapeResult(BaseModel):
    venue_id: int
    beers_found: int
    status: str
    message: str | None = None
