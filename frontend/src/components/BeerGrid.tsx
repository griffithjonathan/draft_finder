import type { Beer } from "../types";
import BeerCard from "./BeerCard";
import BeerFilter from "./BeerFilter";

interface Props {
  beers: Beer[];
  beerTypes: string[];
  selectedType: string | null;
  onTypeChange: (type: string | null) => void;
  loading: boolean;
}

export default function BeerGrid({ beers, beerTypes, selectedType, onTypeChange, loading }: Props) {
  const filtered = selectedType
    ? beers.filter((b) => b.beer_type?.toLowerCase() === selectedType.toLowerCase())
    : beers;

  if (loading) {
    return (
      <div className="beer-section">
        <div className="loading-state">
          <div className="spinner" />
          <p>Loading beers...</p>
        </div>
      </div>
    );
  }

  if (beers.length === 0) {
    return (
      <div className="beer-section">
        <div className="empty-state">
          <h2>No drafts found yet</h2>
          <p className="text-muted">
            Click "Find Drafts" on a venue to scan its website for draft beer menus.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="beer-section">
      <BeerFilter
        types={beerTypes}
        selectedType={selectedType}
        onTypeChange={onTypeChange}
        totalCount={beers.length}
        filteredCount={filtered.length}
      />
      <div className="beer-grid">
        {filtered.map((beer) => (
          <BeerCard key={beer.id} beer={beer} />
        ))}
      </div>
      {filtered.length === 0 && selectedType && (
        <div className="empty-state">
          <p>No {selectedType} beers found. Try a different filter.</p>
        </div>
      )}
    </div>
  );
}
