interface Props {
  types: string[];
  selectedType: string | null;
  onTypeChange: (type: string | null) => void;
  totalCount: number;
  filteredCount: number;
}

export default function BeerFilter({ types, selectedType, onTypeChange, totalCount, filteredCount }: Props) {
  return (
    <div className="beer-filter">
      <div className="beer-filter__header">
        <h2>Draft Beers</h2>
        <span className="beer-filter__count">
          {selectedType ? `${filteredCount} of ${totalCount}` : totalCount} beers
        </span>
      </div>
      <div className="beer-filter__chips">
        <button
          className={`filter-chip ${!selectedType ? "filter-chip--active" : ""}`}
          onClick={() => onTypeChange(null)}
        >
          All
        </button>
        {types.map((type) => (
          <button
            key={type}
            className={`filter-chip ${selectedType === type ? "filter-chip--active" : ""}`}
            onClick={() => onTypeChange(type === selectedType ? null : type)}
          >
            {type}
          </button>
        ))}
      </div>
    </div>
  );
}
