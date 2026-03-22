import { useState, useCallback, useRef } from "react";
import type { Beer, ScrapeResult, Venue } from "../types";

const API_BASE = "/api";

export function useBeers() {
  const [beers, setBeers] = useState<Beer[]>([]);
  const [beerTypes, setBeerTypes] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [scraping, setScraping] = useState(false);
  const [scanProgress, setScanProgress] = useState<{ done: number; total: number; current: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const cancelScanRef = useRef(false);

  const fetchBeers = useCallback(async (params?: { beer_type?: string; venue_id?: number }) => {
    setLoading(true);
    setError(null);
    try {
      const searchParams = new URLSearchParams();
      if (params?.beer_type) searchParams.set("beer_type", params.beer_type);
      if (params?.venue_id) searchParams.set("venue_id", String(params.venue_id));

      const res = await fetch(`${API_BASE}/beers?${searchParams}`);
      if (!res.ok) throw new Error("Failed to fetch beers");
      const data: Beer[] = await res.json();
      setBeers(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to fetch beers");
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchBeerTypes = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/beers/types`);
      if (!res.ok) return;
      const data: string[] = await res.json();
      setBeerTypes(data);
    } catch {
      // non-critical
    }
  }, []);

  const scrapeVenue = useCallback(async (venueId: number): Promise<ScrapeResult | null> => {
    setScraping(true);
    try {
      const res = await fetch(`${API_BASE}/venues/${venueId}/scrape`, { method: "POST" });
      if (!res.ok) throw new Error("Scrape failed");
      const data: ScrapeResult = await res.json();
      return data;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Scrape failed");
      return null;
    } finally {
      setScraping(false);
    }
  }, []);

  const scanAllVenues = useCallback(async (venues: Venue[]) => {
    const scannableVenues = venues.filter((v) => v.website);
    if (scannableVenues.length === 0) return;

    cancelScanRef.current = false;
    setScanProgress({ done: 0, total: scannableVenues.length, current: "" });

    for (let i = 0; i < scannableVenues.length; i++) {
      if (cancelScanRef.current) break;
      const venue = scannableVenues[i];
      setScanProgress({ done: i, total: scannableVenues.length, current: venue.name });

      try {
        await fetch(`${API_BASE}/venues/${venue.id}/scrape`, { method: "POST" });
      } catch {
        // continue to next
      }
    }

    setScanProgress(null);
    await fetchBeers();
    await fetchBeerTypes();
  }, [fetchBeers, fetchBeerTypes]);

  const cancelScan = useCallback(() => {
    cancelScanRef.current = true;
  }, []);

  return {
    beers, beerTypes, loading, scraping, scanProgress, error,
    fetchBeers, fetchBeerTypes, scrapeVenue, scanAllVenues, cancelScan,
  };
}
