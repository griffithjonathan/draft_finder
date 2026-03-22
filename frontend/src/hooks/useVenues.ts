import { useState, useCallback, useRef } from "react";
import type { Venue, MapPosition } from "../types";

const API_BASE = "/api";

export function useVenues() {
  const [venues, setVenues] = useState<Venue[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const fetchVenues = useCallback(async (position: MapPosition, radius = 3000) => {
    if (abortRef.current) {
      abortRef.current.abort();
    }
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);
    setVenues([]);
    try {
      const res = await fetch(
        `${API_BASE}/venues?lat=${position.lat}&lon=${position.lon}&radius=${radius}`,
        { signal: controller.signal }
      );
      if (!res.ok) throw new Error(`Failed to fetch venues: ${res.statusText}`);
      const data: Venue[] = await res.json();
      if (!controller.signal.aborted) {
        setVenues(data);
      }
    } catch (e) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      setError(e instanceof Error ? e.message : "Failed to fetch venues");
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }, []);

  return { venues, loading, error, fetchVenues };
}
