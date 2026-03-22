import type { Beer } from "../types";

interface Props {
  beer: Beer;
}

const typeColors: Record<string, string> = {
  IPA: "#f59e0b",
  "Double IPA": "#d97706",
  "Hazy IPA": "#fbbf24",
  "Session IPA": "#fcd34d",
  "West Coast IPA": "#b45309",
  Stout: "#1f2937",
  "Imperial Stout": "#111827",
  "Milk Stout": "#374151",
  Porter: "#4b5563",
  Pilsner: "#fde68a",
  Lager: "#bfdbfe",
  "Pale Ale": "#fb923c",
  "Amber Ale": "#dc2626",
  "Red Ale": "#b91c1c",
  "Brown Ale": "#92400e",
  Wheat: "#fef3c7",
  Hefeweizen: "#fef9c3",
  Sour: "#a78bfa",
  Gose: "#c4b5fd",
  Belgian: "#f9a8d4",
  Saison: "#fdba74",
  Kolsch: "#d9f99d",
  "Blonde Ale": "#fef08a",
  Cider: "#86efac",
};

function getTypeColor(type: string | null): string {
  if (!type) return "#6b7280";
  return typeColors[type] || "#6b7280";
}

function getTextColor(bgColor: string): string {
  const hex = bgColor.replace("#", "");
  const r = parseInt(hex.substring(0, 2), 16);
  const g = parseInt(hex.substring(2, 4), 16);
  const b = parseInt(hex.substring(4, 6), 16);
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminance > 0.5 ? "#1f2937" : "#ffffff";
}

export default function BeerCard({ beer }: Props) {
  const bgColor = getTypeColor(beer.beer_type);
  const textColor = getTextColor(bgColor);

  return (
    <div className="beer-card">
      <div
        className="beer-card__type-badge"
        style={{ backgroundColor: bgColor, color: textColor }}
      >
        {beer.beer_type || "Unknown"}
      </div>
      <h3 className="beer-card__name">{beer.beer_name}</h3>
      {beer.brewery && <p className="beer-card__brewery">{beer.brewery}</p>}
      <p className="beer-card__venue">{beer.venue_name}</p>
    </div>
  );
}
