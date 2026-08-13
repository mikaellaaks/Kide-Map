<script lang="ts">
    import type { Map, Marker, MarkerClusterGroup } from 'leaflet';
    import type {} from 'leaflet.markercluster';
    import { fetchEventsInView, fetchAllEvents } from '$lib/api';

    let { onEventsChange }: { onEventsChange: (events: any[]) => void } = $props();

    const BASE_COORDS: [number, number] = [63.1, 27.5];
    const BASE_ZOOM = 7;
    const MIN_ZOOM = 6;
    let mapContainer: HTMLDivElement;
    
    const getLeaflet = () => typeof window !== 'undefined' ? (window as any).L : null;

    const sortEvents = (events: any[]): any[] => {
        return [...events].sort((a, b) => {
            const dateA = new Date(a.dateActualFrom).getTime();
            const dateB = new Date(b.dateActualFrom).getTime();

            if (dateA !== dateB) return dateA - dateB;

            return a.name.localeCompare(b.name);
        });
    };

    const getCustomIcon = () => {
        const L = getLeaflet();
        if (!L) return null;

        const eventIcon = L.divIcon({
            className: 'event-marker',
            html: '<div class="event-marker-dot"></div>',
            iconSize: [16, 16],
            iconAnchor: [8, 8],
        });

        return eventIcon;
    }

    $effect(() => {
        let map: Map;
        let clusterGroup: MarkerClusterGroup | undefined;

        if (typeof window === 'undefined' || !(window as any).L) return;
        const L = (window as any).L;

        // 1. Map instance typed as L.Map
        map = L.map(mapContainer).setView(BASE_COORDS, BASE_ZOOM);
        map.setMinZoom(MIN_ZOOM);

        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>',
            className: 'leaflet-tile-layer'
        }).addTo(map);

        // 2. Cluster group instance typed as L.MarkerClusterGroup
        clusterGroup = L.markerClusterGroup({
            zoomToBoundsOnClick: false,
            maxClusterRadius: (zoom: number) => zoom >= 12 ? 20 : 80,
            iconCreateFunction: function (cluster: any) {
                const count = cluster.getChildCount();
                let bg = 'var(--gold)';

                return L.divIcon({
                    html: `<div class="cluster-bubble" style="background:${bg}">${count}</div>`,
                    className: 'cluster-icon-wrapper',
                    iconSize: L.point(36, 36),
                });
            }
        });
        if (!(clusterGroup)) return;
        
        clusterGroup.on('clusterclick', (e: any) => {
            map.fitBounds(e.layer.getBounds(), {
                animate: true,
                duration: 1,
                easeLinearity: 0.05,
                padding: [20, 20]
            });
        });

        // 3. Fetch and populate markers
        fetchAllEvents().then((fetchedEvents) => {
            for (const event of fetchedEvents) {
                const marker: Marker = L.marker([event.latitude, event.longitude], { icon: getCustomIcon() })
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
    }

    :global(.event-marker-dot) {
        width: 16px;
        height: 16px;
        border-radius: 50%;
        background: var(--red);
        border: 2px solid var(--paper);
        box-shadow: 0 1px 3px rgba(0,0,0,0.3);
    }

    :global(.cluster-bubble) {
        width: 100%;
        height: 100%;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #fff;
        font-weight: 600;
        font-size: 13px;
        border: 2px solid var(--paper);
    }

    :global(.cluster-icon-wrapper) {
        background: transparent;
    }

</style>