import { useState, type FormEvent } from "react";
import type { MapPosition } from "../types";

interface Props {
  onLocationChange: (pos: MapPosition) => void;
  loading: boolean;
}

const NOMINATIM_URL = "https://nominatim.openstreetmap.org/search";

export default function LocationSearch({ onLocationChange, loading }: Props) {
  const [query, setQuery] = useState("Denver, CO");
  const [searching, setSearching] = useState(false);

  const handleSearch = async (e: FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    setSearching(true);
    try {
      const res = await fetch(
        `${NOMINATIM_URL}?q=${encodeURIComponent(query)}&format=json&limit=1`,
        { headers: { "User-Agent": "DraftFinder/1.0" } }
      );
      const results = await res.json();
      if (results.length > 0) {
        onLocationChange({
          lat: parseFloat(results[0].lat),
          lon: parseFloat(results[0].lon),
        });
      }
    } catch {
      // fall through
    } finally {
      setSearching(false);
    }
  };

  const handleUseMyLocation = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        onLocationChange({ lat: pos.coords.latitude, lon: pos.coords.longitude });
      },
      () => {
        // denied or error
      }
    );
  };

  return (
    <form className="location-search" onSubmit={handleSearch}>
      <div className="search-row">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Enter a city or address..."
          className="search-input"
        />
        <button type="submit" disabled={searching || loading} className="btn btn-primary">
          {searching ? "Searching..." : "Search"}
        </button>
        <button type="button" onClick={handleUseMyLocation} className="btn btn-secondary" title="Use my location">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="3" />
            <path d="M12 2v4M12 18v4M2 12h4M18 12h4" />
          </svg>
        </button>
      </div>
    </form>
  );
}
