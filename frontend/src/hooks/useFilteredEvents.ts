import { useQuery } from "@tanstack/react-query";
import type { KideEvent, MapBoundingBox } from "../types/event";
import { fetchEventsByBoundingBox } from "../api/events";

export function useEventsInBounds(boundingBox: MapBoundingBox | null) {
  return useQuery<KideEvent[], Error>({
    queryKey: ["events", boundingBox],
    queryFn: () => fetchEventsByBoundingBox(boundingBox!),
    enabled: !!boundingBox, // Only run the query if boundingBox is not null
    staleTime: 1000 * 60 * 5, // 5 minutes
    refetchOnWindowFocus: false,
  });
}