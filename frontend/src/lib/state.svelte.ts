import type { KideEvent } from '$lib/types';

class MapState {
    events = $state<KideEvent[]>([]);
    hoveredEventId = $state<string | null>(null);

    setEvents(newEvents: KideEvent[]) {
        this.events = newEvents;
    }
}

export const mapState = new MapState();