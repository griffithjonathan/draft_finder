import type { Venue } from "../types";
import VenueCard from "./VenueCard";

interface Props {
  venues: Venue[];
  selectedVenueId: number | null;
  scrapingVenueId: number | null;
  onVenueSelect: (venue: Venue) => void;
  onScrape: (venueId: number) => void;
  onScanAll: () => void;
  onCancelScan: () => void;
  scanProgress: { done: number; total: number; current: string } | null;
  loading: boolean;
}

export default function VenueList({
  venues,
  selectedVenueId,
  scrapingVenueId,
  onVenueSelect,
  onScrape,
  onScanAll,
  onCancelScan,
  scanProgress,
  loading,
}: Props) {
  if (loading) {
    return (
      <div className="venue-list">
        <div className="loading-state">
          <div className="spinner" />
          <p>Searching for nearby venues...</p>
          <p className="text-muted">This may take up to a minute on first search</p>
        </div>
      </div>
    );
  }

  if (venues.length === 0) {
    return (
      <div className="venue-list">
        <div className="empty-state">
          <p>No bars or breweries found yet.</p>
          <p className="text-muted">
            The first search for a new area can take 30-60 seconds.
            If it fails, try clicking Search again.
          </p>
        </div>
      </div>
    );
  }

  const scannableVenues = venues.filter((v) => v.website);
  const noWebsiteVenues = venues.filter((v) => !v.website);

  return (
    <div className="venue-list">
      <div className="venue-list__header">
        <h2>{venues.length} venues found</h2>
        <span className="venue-list__subtitle">{scannableVenues.length} scannable</span>
      </div>

      {scanProgress ? (
        <div className="scan-progress">
          <div className="scan-progress__bar">
            <div
              className="scan-progress__fill"
              style={{ width: `${(scanProgress.done / scanProgress.total) * 100}%` }}
            />
          </div>
          <p className="scan-progress__text">
            Scanning {scanProgress.done + 1}/{scanProgress.total}: {scanProgress.current}
          </p>
          <button className="btn btn-sm btn-secondary" onClick={onCancelScan}>
            Stop
          </button>
        </div>
      ) : scannableVenues.length > 0 ? (
        <div className="scan-all-bar">
          <button className="btn btn-primary btn-sm" onClick={onScanAll}>
            Scan All Venues ({scannableVenues.length})
          </button>
        </div>
      ) : null}

      <div className="venue-list__items">
        {scannableVenues.length > 0 && (
          <div className="venue-list__group-label">Has website</div>
        )}
        {scannableVenues.map((venue) => (
          <VenueCard
            key={venue.id}
            venue={venue}
            selected={venue.id === selectedVenueId}
            scraping={venue.id === scrapingVenueId}
            onSelect={onVenueSelect}
            onScrape={onScrape}
          />
        ))}
        {noWebsiteVenues.length > 0 && (
          <div className="venue-list__group-label venue-list__group-label--muted">
            No website listed ({noWebsiteVenues.length})
          </div>
        )}
        {noWebsiteVenues.map((venue) => (
          <VenueCard
            key={venue.id}
            venue={venue}
            selected={venue.id === selectedVenueId}
            scraping={venue.id === scrapingVenueId}
            onSelect={onVenueSelect}
            onScrape={onScrape}
          />
        ))}
      </div>
    </div>
  );
}
