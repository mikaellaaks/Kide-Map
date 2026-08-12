<script lang="ts">
    import type { Map, Marker, MarkerClusterGroup } from 'leaflet';
    import type {} from 'leaflet.markercluster';
    import { fetchEventsInView, fetchAllEvents } from '$lib/api';

    let { onEventsChange }: { onEventsChange: (events: any[]) => void } = $props();

    const BASE_COORDS: [number, number] = [65.5, 27.5];
    const BASE_ZOOM = 6;
    let mapContainer: HTMLDivElement;
    

    const sortEvents = (events: any[]): any[] => {
        return [...events].sort((a, b) => {
            const dateA = new Date(a.dateActualFrom).getTime();
            const dateB = new Date(b.dateActualFrom).getTime();

            if (dateA !== dateB) return dateA - dateB;

            return a.name.localeCompare(b.name);
        });
    };

    $effect(() => {
        let map: Map;
        let clusterGroup: MarkerClusterGroup | undefined;

        if (typeof window === 'undefined' || !(window as any).L) return;
        const L = (window as any).L;

        // 1. Map instance typed as L.Map
        map = L.map(mapContainer).setView(BASE_COORDS, BASE_ZOOM);
        map.setMinZoom(BASE_ZOOM);

        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>',
            className: 'leaflet-tile-layer'
        }).addTo(map);

        // 2. Cluster group instance typed as L.MarkerClusterGroup
        clusterGroup = L.markerClusterGroup();

        // 3. Fetch and populate markers
        fetchAllEvents().then((fetchedEvents) => {
            for (const event of fetchedEvents) {
                const marker: Marker = L.marker([event.latitude, event.longitude])
                    .bindPopup(`<b>${event.name}</b>`);
                
                clusterGroup?.addLayer(marker);
            }

            if (map && clusterGroup) {
                map.addLayer(clusterGroup);
            }

            const sorted = sortEvents(fetchedEvents);
            onEventsChange(sorted);
        });

        // 4. Handle moveend event
        map.on('moveend', async () => {
            if (!map) return;
            const eventsInView = await fetchEventsInView(map);
            const sortedInView = sortEvents(eventsInView);
            onEventsChange(sortedInView);   
        });

        return () => {
            map?.remove();
        };
    });
</script>

<section class="map-container">
    <div bind:this={mapContainer} class="leaflet-map"></div>
</section>

<style>
    .map-container {
        flex-grow: 1;
        position: relative;
        height: 100%;
    }

    .leaflet-map {
        height: 100%;
        width: 100%;
        z-index: 1;
        border-radius: 16px;
        border: 1.5px solid var(--primary);
    }

</style>