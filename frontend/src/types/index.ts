export interface Venue {
  id: number;
  osm_id: string;
  name: string;
  lat: number;
  lon: number;
  venue_type: string | null;
  website: string | null;
  phone: string | null;
  address: string | null;
  beer_count: number;
  last_fetched?: string;
}

export interface Beer {
  id: number;
  venue_id: number;
  venue_name: string | null;
  beer_name: string;
  beer_type: string | null;
  brewery: string | null;
  description: string | null;
  last_scraped?: string;
}

export interface ScrapeResult {
  venue_id: number;
  beers_found: number;
  status: "success" | "cached" | "skipped" | "no_menu" | "error";
  message: string | null;
}

export interface MapPosition {
  lat: number;
  lon: number;
}
