import type { KideEvent } from '$lib/types';
import { Map } from 'leaflet';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function fetchAllEvents(): Promise<KideEvent[]> {
    const url = `${API_BASE_URL}/events`;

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

export async function fetchEventsInView(map: Map): Promise<KideEvent[]> {
    const bounds = map.getBounds();

    const params = new URLSearchParams({
        minLat: bounds.getSouthWest().lat.toString(),
        maxLat: bounds.getNorthEast().lat.toString(),
        minLng: bounds.getSouthWest().lng.toString(),
        maxLng: bounds.getNorthEast().lng.toString(),
    });

    const response = await fetch(`${API_BASE_URL}/events/bounding-box/?${params.toString()}`);
    if (!response.ok) {
        throw new Error(`Failed to fetch events in view: ${response.statusText}`);
    }

    const data: KideEvent[] = await response.json();
    return data;
}