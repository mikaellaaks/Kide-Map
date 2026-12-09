import type { KideEvent, MapBoundingBox } from '$lib/types';

class MapState {
    // ALL events, always. This is never replaced by "what's in view".
    events = $state.raw<KideEvent[]>([]);

    // Current map viewport (updated by Map.svelte on moveend)
    bounds = $state.raw<MapBoundingBox | null>(null);

    hoveredEventId = $state<string | null>(null);
    selectedCity = $state<string>('');
    searchTerm = $state<string>('');
	selectedEventId = $state<string | null>(null);
	selectionSource = $state<'map' | 'sidebar' | null>(null);

	selectEvent(id: string | null, source: 'map' | 'sidebar' | null = null) {
		this.selectedEventId = id;
		this.selectionSource = source;
	}

    setEvents(newEvents: KideEvent[]) {
        // Sort once here (by date, then name) instead of on every map move
        this.events = [...newEvents].sort((a, b) => {
            const dateA = new Date(a.dateActualFrom).getTime();
            const dateB = new Date(b.dateActualFrom).getTime();
            if (dateA !== dateB) return dateA - dateB;
            return a.name.localeCompare(b.name);
        });
    }

    setBounds(bounds: MapBoundingBox) {
        this.bounds = bounds;
    }

    setSelectedCity(city: string) {
        this.selectedCity = city;
    }

    setSearchTerm(term: string) {
        this.searchTerm = term;
    }

    // Events matching the search + city filter -> these are the MARKERS on the map
    filteredEvents = $derived.by(() => {
        const query = this.searchTerm.toLowerCase().trim();

        return this.events.filter((event) => {
            const matchesSearch =
                query === '' ||
                event.name.toLowerCase().includes(query) ||
                (event.place && event.place.toLowerCase().includes(query));

            const matchesCity = this.selectedCity === '' || event.city === this.selectedCity;
            return matchesSearch && matchesCity;
        });
    });

    // Filtered events that are also inside the current viewport -> these are the SIDEBAR CARDS
    visibleEvents = $derived.by(() => {
        const b = this.bounds;
        if (!b) return this.filteredEvents;

        return this.filteredEvents.filter(
            (e) =>
                e.latitude >= b.minLat &&
                e.latitude <= b.maxLat &&
                e.longitude >= b.minLng &&
                e.longitude <= b.maxLng
        );
    });

    // Every city that has at least one event, with event counts
    cities = $derived.by(() => {
        const counts: Record<string, number> = {};
        for (const e of this.events) {
            if (e.city) counts[e.city] = (counts[e.city] ?? 0) + 1;
        }
        return Object.entries(counts)
            .map(([name, count]) => ({ name, count }))
            .sort((a, b) => a.name.localeCompare(b.name, 'fi'));
    });
}

export const mapState = new MapState();