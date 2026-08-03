import { useQuery } from "@tanstack/react-query";
import type { KideEvent } from "../types/event";
import { fetchEvents } from "../api/events";

export function useEvents() {
  return useQuery<KideEvent[], Error>({
    queryKey: ["events"],
    queryFn: fetchEvents,
    staleTime: 1000 * 60 * 5, // 5 minutes
    refetchOnWindowFocus: false,
  });
}

