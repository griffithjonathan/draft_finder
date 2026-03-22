import { useState, useEffect, useCallback } from "react";
import LocationSearch from "./components/LocationSearch";
import MapView from "./components/MapView";
import VenueList from "./components/VenueList";
import BeerGrid from "./components/BeerGrid";
import { useVenues } from "./hooks/useVenues";
import { useBeers } from "./hooks/useBeers";
import type { Venue, MapPosition } from "./types";
import "./App.css";

const DENVER: MapPosition = { lat: 39.7392, lon: -104.9903 };

export default function App() {
  const [position, setPosition] = useState<MapPosition>(DENVER);
  const [selectedVenue, setSelectedVenue] = useState<Venue | null>(null);
  const [scrapingVenueId, setScrapingVenueId] = useState<number | null>(null);
  const [selectedBeerType, setSelectedBeerType] = useState<string | null>(null);

  const { venues, loading: venuesLoading, fetchVenues } = useVenues();
  const {
    beers, beerTypes, loading: beersLoading, scanProgress,
    fetchBeers, fetchBeerTypes, scrapeVenue, scanAllVenues, cancelScan,
  } = useBeers();

  useEffect(() => {
    fetchVenues(position);
  }, [position, fetchVenues]);

  useEffect(() => {
    fetchBeers();
    fetchBeerTypes();
  }, [fetchBeers, fetchBeerTypes]);

  const handleLocationChange = useCallback((pos: MapPosition) => {
    setPosition(pos);
    setSelectedVenue(null);
    setSelectedBeerType(null);
  }, []);

  const handleVenueSelect = useCallback((venue: Venue) => {
    setSelectedVenue((prev) => (prev?.id === venue.id ? null : venue));
  }, []);

  const handleScrape = useCallback(
    async (venueId: number) => {
      setScrapingVenueId(venueId);
      const result = await scrapeVenue(venueId);
      setScrapingVenueId(null);

      if (result && result.beers_found > 0) {
        await fetchBeers();
        await fetchBeerTypes();
        await fetchVenues(position);
      }
    },
    [scrapeVenue, fetchBeers, fetchBeerTypes, fetchVenues, position]
  );

  const handleScanAll = useCallback(async () => {
    await scanAllVenues(venues);
    await fetchVenues(position);
  }, [scanAllVenues, venues, fetchVenues, position]);

  const displayBeers = selectedVenue
    ? beers.filter((b) => b.venue_id === selectedVenue.id)
    : beers;

  const displayTypes = [...new Set(displayBeers.map((b) => b.beer_type).filter(Boolean))] as string[];

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-header__brand">
          <h1>Draft Finder</h1>
          <span className="app-header__tagline">Find what's on tap near you</span>
        </div>
        <LocationSearch onLocationChange={handleLocationChange} loading={venuesLoading} />
      </header>

      <main className="app-main">
        <aside className="sidebar">
          <VenueList
            venues={venues}
            selectedVenueId={selectedVenue?.id ?? null}
            scrapingVenueId={scrapingVenueId}
            onVenueSelect={handleVenueSelect}
            onScrape={handleScrape}
            onScanAll={handleScanAll}
            onCancelScan={cancelScan}
            scanProgress={scanProgress}
            loading={venuesLoading}
          />
        </aside>

        <section className="map-section">
          <MapView
            position={position}
            venues={venues}
            selectedVenueId={selectedVenue?.id ?? null}
            onVenueSelect={handleVenueSelect}
          />
        </section>

        <section className="beer-panel">
          {selectedVenue && (
            <div className="beer-panel__venue-info">
              <h2>{selectedVenue.name}</h2>
              {selectedVenue.website && (
                <a href={selectedVenue.website} target="_blank" rel="noopener noreferrer" className="text-link">
                  Visit website
                </a>
              )}
            </div>
          )}
          <BeerGrid
            beers={displayBeers}
            beerTypes={displayTypes}
            selectedType={selectedBeerType}
            onTypeChange={setSelectedBeerType}
            loading={beersLoading}
          />
        </section>
      </main>
    </div>
  );
}
