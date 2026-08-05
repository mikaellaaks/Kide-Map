import type { KideEvent, MapBoundingBox } from '$lib/types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function fetchEventsByBoundingBox(boundingBox: MapBoundingBox): Promise<KideEvent[]> {
    const params = new URLSearchParams({
        minLat: boundingBox.minLat.toString(),
        maxLat: boundingBox.maxLat.toString(),
        minLng: boundingBox.minLng.toString(),
        maxLng: boundingBox.maxLng.toString(),
    });

    const url = `${API_BASE_URL}/events?${params.toString()}`;
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error(`Failed to fetch events: ${response.statusText}`);
    }

    const data: KideEvent[] = await response.json();
    return data;
}

export async function fetchEventById(eventId: string): Promise<KideEvent> {
    const url = `${API_BASE_URL}/events/${eventId}`;

    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`Failed to fetch event: ${response.statusText}`);
    }

    const data: KideEvent = await response.json();
    return data;
}