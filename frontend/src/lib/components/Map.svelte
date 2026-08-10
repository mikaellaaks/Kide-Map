<script lang="ts">
    import type L from 'leaflet';
    import { fetchEventsInView, fetchAllEvents } from '$lib/api';

    let { onEventsChange }: { onEventsChange: (events: any[]) => void } = $props();

    const BASE_COORDS: [number, number] = [64.9141, 26.0148];
    const BASE_ZOOM = 5;
    let mapContainer: HTMLDivElement;

    // Sort events first by date and then alphabetically by name
    const sortEvents = (events: any[]): any[] => {
        return events.sort((a, b) => {
            const dateA = new Date(a.dateActualFrom);
            const dateB = new Date(b.dateActualFrom);

            if (dateA < dateB) return -1;
            if (dateA > dateB) return 1;

            // If dates are equal, sort alphabetically by name
            return a.name.localeCompare(b.name);
        });
    };

    $effect(() => {
        let map: L.Map | undefined;

        import('leaflet').then(async (module) => {

            // Setup Leaflet map
            const LLib = module.default;
            map = LLib.map(mapContainer).setView(BASE_COORDS, BASE_ZOOM);

            LLib.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '&copy; OpenStreetMap contributors'
            }).addTo(map);

            const markersLayer = LLib.layerGroup().addTo(map);

            // Setup the markers for the map
            const fetchedEvents = await fetchAllEvents();

            for (const event of fetchedEvents) {
                LLib.marker([event.latitude, event.longitude])
                    .bindPopup(`<b>${event.name}</b>`)
                    .addTo(markersLayer);
            }

            sortEvents(fetchedEvents);
            onEventsChange(fetchedEvents);

            // Update events in sidebar when map is moved
            map.on('moveend', async () => {
                if (!map) return;
                const eventsInView = await fetchEventsInView(map);

                sortEvents(eventsInView);
                onEventsChange(eventsInView);   
            });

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
    }
</style>