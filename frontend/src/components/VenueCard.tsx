import { useState } from "react";
import type { Venue } from "../types";

interface Props {
  venue: Venue;
  selected: boolean;
  scraping: boolean;
  onSelect: (venue: Venue) => void;
  onScrape: (venueId: number) => void;
}

const typeLabels: Record<string, string> = {
  bar: "Bar",
  pub: "Pub",
  brewery: "Brewery",
  biergarten: "Biergarten",
  restaurant: "Restaurant",
};

export default function VenueCard({ venue, selected, scraping, onSelect, onScrape }: Props) {
  const [finding, setFinding] = useState(false);
  const [localWebsite, setLocalWebsite] = useState<string | null>(venue.website);

  const hasWebsite = localWebsite || venue.website;

  const handleFindWebsite = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setFinding(true);
    try {
      const res = await fetch(`/api/venues/${venue.id}/find-website`, { method: "POST" });
      const data = await res.json();
      if (data.website) {
        setLocalWebsite(data.website);
        venue.website = data.website;
      }
    } catch {
      // ignore
    } finally {
      setFinding(false);
    }
  };

  return (
    <div
      className={`venue-card ${selected ? "venue-card--selected" : ""}`}
      onClick={() => onSelect(venue)}
    >
      <div className="venue-card__header">
        <h3 className="venue-card__name">{venue.name}</h3>
        <span className={`venue-type-badge venue-type-badge--${venue.venue_type || "default"}`}>
          {typeLabels[venue.venue_type || ""] || "Venue"}
        </span>
      </div>
      {venue.address && <p className="venue-card__address">{venue.address}</p>}
      <div className="venue-card__footer">
        <span className="venue-card__beers">
          {venue.beer_count > 0
            ? `${venue.beer_count} drafts found`
            : hasWebsite
            ? "Not yet scanned"
            : "No website listed"}
        </span>
        {hasWebsite ? (
          <button
            className="btn btn-sm btn-primary"
            onClick={(e) => {
              e.stopPropagation();
              onScrape(venue.id);
            }}
            disabled={scraping}
          >
            {scraping ? "Scanning..." : venue.beer_count > 0 ? "Rescan" : "Find Drafts"}
          </button>
        ) : (
          <button
            className="btn btn-sm btn-secondary"
            onClick={handleFindWebsite}
            disabled={finding}
          >
            {finding ? "Searching..." : "Find Website"}
          </button>
        )}
      </div>
    </div>
  );
}
