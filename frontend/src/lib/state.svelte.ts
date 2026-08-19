import type { KideEvent } from '$lib/types';

class MapState {
    events = $state<KideEvent[]>([]);
    hoveredEventId = $state<string | null>(null);
    selectedCity = $state<string>('');
    searchTerm = $state<string>('');
    
    setEvents(newEvents: KideEvent[]) {
        this.events = newEvents;
    }

    setSelectedCity(city: string) {
        this.selectedCity = city;
    }

    setSearchTerm(term: string) {
        this.searchTerm = term;
    }

    get filteredEvents() {
        const query = this.searchTerm.toLowerCase().trim();

        return this.events.filter(event => {
            
            const matchesSearch = 
                query === '' ||
                event.name.toLowerCase().includes(query) ||
                (event.place && event.place.toLowerCase().includes(query));


            const matchesCity = this.selectedCity === '' || event.city === this.selectedCity;
            return matchesSearch && matchesCity;
        });
    }
}

export const mapState = new MapState();