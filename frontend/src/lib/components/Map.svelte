<script lang="ts">
    import type L from 'leaflet';
    import { fetchEventsInView } from '$lib/api';

    const BASE_COORDS: [number, number] = [64.9141, 26.0148];
    const BASE_ZOOM = 5;
    let mapContainer: HTMLDivElement;

    $effect(() => {
        let map: L.Map | undefined;

        import('leaflet').then(async (module) => {
            const LLib = module.default;
            map = LLib.map(mapContainer).setView(BASE_COORDS, BASE_ZOOM);

            LLib.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '&copy; OpenStreetMap contributors'
            }).addTo(map);

            const markersLayer = LLib.layerGroup().addTo(map);

            const updateMarkers = async () => {
                if (!map) return;
                
                const fetchedEvents = await fetchEventsInView(map);
                console.log('Fetched events:', fetchedEvents.length); // Log the fetched events for debugging
                // Clear existing markers after the fetch completes to avoid a blank map during loading
                markersLayer.clearLayers();

                for (const event of fetchedEvents) {
                    LLib.marker([event.latitude, event.longitude])
                        .bindPopup(`<b>${event.name}</b>`)
                        .addTo(markersLayer);
                }
            };

            // 1. Initial fetch on load
            await updateMarkers();

            // 2. Fetch whenever the map stops moving or zooming
            map.on('moveend', updateMarkers);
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