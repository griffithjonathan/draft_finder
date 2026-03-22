import { useEffect } from "react";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import type { Venue, MapPosition } from "../types";
import "leaflet/dist/leaflet.css";

const venueIcons: Record<string, L.Icon> = {
  bar: new L.Icon({
    iconUrl: "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-red.png",
    shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png",
    iconSize: [25, 41],
    iconAnchor: [12, 41],
    popupAnchor: [1, -34],
  }),
  pub: new L.Icon({
    iconUrl: "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-orange.png",
    shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png",
    iconSize: [25, 41],
    iconAnchor: [12, 41],
    popupAnchor: [1, -34],
  }),
  brewery: new L.Icon({
    iconUrl: "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-gold.png",
    shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png",
    iconSize: [25, 41],
    iconAnchor: [12, 41],
    popupAnchor: [1, -34],
  }),
  default: new L.Icon({
    iconUrl: "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-blue.png",
    shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png",
    iconSize: [25, 41],
    iconAnchor: [12, 41],
    popupAnchor: [1, -34],
  }),
};

function getIcon(venueType: string | null): L.Icon {
  if (!venueType) return venueIcons.default;
  return venueIcons[venueType] || venueIcons.default;
}

function MapUpdater({ position }: { position: MapPosition }) {
  const map = useMap();
  useEffect(() => {
    map.setView([position.lat, position.lon], 14);
  }, [map, position.lat, position.lon]);
  return null;
}

interface Props {
  position: MapPosition;
  venues: Venue[];
  selectedVenueId: number | null;
  onVenueSelect: (venue: Venue) => void;
}

export default function MapView({ position, venues, selectedVenueId, onVenueSelect }: Props) {
  return (
    <MapContainer
      center={[position.lat, position.lon]}
      zoom={14}
      className="map-container"
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <MapUpdater position={position} />
      {venues.map((venue) => (
        <Marker
          key={venue.id}
          position={[venue.lat, venue.lon]}
          icon={getIcon(venue.venue_type)}
          eventHandlers={{ click: () => onVenueSelect(venue) }}
          opacity={selectedVenueId && selectedVenueId !== venue.id ? 0.5 : 1}
        >
          <Popup>
            <div className="map-popup">
              <strong>{venue.name}</strong>
              <span className="venue-type-badge">{venue.venue_type || "venue"}</span>
              {venue.address && <p>{venue.address}</p>}
              {venue.beer_count > 0 && <p className="beer-count">{venue.beer_count} draft beers</p>}
            </div>
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  );
}
