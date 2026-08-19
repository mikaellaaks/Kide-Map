<script lang="ts">
    import type { DivIcon, Map, Marker, MarkerClusterGroup } from 'leaflet';
    import type {} from 'leaflet.markercluster';
    import { fetchEventsInView, fetchAllEvents } from '$lib/api';
    import type typeofLeaflet from 'leaflet';
    import type { KideEvent } from '$lib/types';
	import { mapState } from '$lib/state.svelte';

    type LType = typeof import('leaflet');

    const BASE_COORDS: [number, number] = [63.1, 27.5];
    const BASE_ZOOM = 7;
    const MIN_ZOOM = 6;

    const ATTRIBUTION = '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>';
    const TILE_LAYER_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

    const ICON_SIZE = 16;
    const MAX_CLUSTER_RADIUS = 80;
    const CLUSTER_ZOOM_THRESHOLD = 12;
    const CLUSTER_RADIUS = 20;

    let mapContainer: HTMLDivElement;

    let clusterGroupInstance = $state<MarkerClusterGroup | null>(null);
    let leafLib = $state<typeof typeofLeaflet | null>(null);
    
    // Get the Leaflet library from the global window object if it exists
    const getLeaflet = () => typeof window !== 'undefined' ? (window as any).L : null;

    // Sort events by date and name
    const sortEvents = (events: KideEvent[]): KideEvent[] => {
        return [...events].sort((a, b) => {
            const dateA = new Date(a.dateActualFrom).getTime();
            const dateB = new Date(b.dateActualFrom).getTime();

            if (dateA !== dateB) return dateA - dateB;

            return a.name.localeCompare(b.name);
        });
    };

    // Create a custom icon for event markers
    const getCustomIcon = (L: LType) => {
        const eventIcon = L.divIcon({
            className: 'event-marker',
            html: '<div class="event-marker-dot"></div>',
            iconSize: [ICON_SIZE, ICON_SIZE],
            iconAnchor: [ICON_SIZE / 2, ICON_SIZE / 2],
        });

        return eventIcon;
    }

    // Initialize the Leaflet map with the specified base coordinates and zoom level
    const initMap = (L: LType) => {

        const map: Map = L.map(mapContainer).setView(BASE_COORDS, BASE_ZOOM);
        map.setMinZoom(MIN_ZOOM);

        L.tileLayer(TILE_LAYER_URL, {
            attribution: ATTRIBUTION,
            className: 'leaflet-tile-layer'
        }).addTo(map);

        return map;
    };

    // Create a cluster group with custom options and icon creation function
    const createClusterGroup = (L: LType): MarkerClusterGroup => {
        const clusterGroup: MarkerClusterGroup = L.markerClusterGroup({
            zoomToBoundsOnClick: false,
            maxClusterRadius: (zoom: number) => zoom >= CLUSTER_ZOOM_THRESHOLD ? CLUSTER_RADIUS : MAX_CLUSTER_RADIUS,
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

        return clusterGroup;
    };

    // Create a marker for an event with a custom icon and bind a popup to it
    const createMarker = (event: KideEvent, eventMarker: DivIcon, L: LType): Marker => {
        const marker: Marker = L.marker([event.latitude, event.longitude], { icon: eventMarker })
            .bindPopup(`<b>${event.name}</b>`);

        return marker;
    };


    // Spiderfy the cluster to show individual markers if the zoom level is at maximum
    // or if the cluster's markers share the same location bounding box (i.e., they are overlapping)
    const handleClusterClick = (map: Map, e: any) => {
        const bounds = e.layer.getBounds();
        const isMaxZoom = map.getZoom() >= map.getMaxZoom();
        const equalBounds = bounds.getNorthEast().equals(bounds.getSouthWest());

        if (isMaxZoom || equalBounds) {
            e.layer.spiderfy();
            return;
        }

        map.flyToBounds(e.layer.getBounds(), {
            animate: true,
            duration: 0.5,
        });
    };

    // Fetch events in the current map view and update the parent component
    const handleMoveEnd = async (map: Map) => {
        const eventsInView = await fetchEventsInView(map);
        if (eventsInView && eventsInView.length > 0) {
            const sorted = sortEvents(eventsInView);
            mapState.setEvents(sorted);
        }
    };

    // Effect to initialize the map, fetch events, and set up event listeners
    $effect(() => {
        
        let L: typeof typeofLeaflet = getLeaflet();
        if (!L) return;

        leafLib = L;

        let map: Map = initMap(L);
        let clusterGroup: MarkerClusterGroup = createClusterGroup(L);

        clusterGroup.on('clusterclick', (e: any) => handleClusterClick(map!, e));
        map.addLayer(clusterGroup);

        clusterGroupInstance = clusterGroup;

        // 3. Fetch and populate markers
        fetchAllEvents().then((fetchedEvents) => {

            const eventMarker = getCustomIcon(L);

            for (const event of fetchedEvents) {
                const marker: Marker = createMarker(event, eventMarker, L);
                clusterGroup.addLayer(marker);
            }

            if (map && clusterGroup) {
                map.addLayer(clusterGroup);
            }

            const sorted = sortEvents(fetchedEvents);
            mapState.setEvents(sorted);
        })
        .catch((error) => {
            console.error('Error fetching events:', error);
    });

        // 4. Handle moveend event
        map.on('moveend', async () => {
            await handleMoveEnd(map!);
        });
        
        return () => {
            map?.remove();
        };
    });



    // Re-render markers whenever mapState.filteredEvents changes
    $effect(() => {
        if (!clusterGroupInstance || !leafLib) return;

        clusterGroupInstance.clearLayers();
        const eventMarker = getCustomIcon(leafLib);

        for (const event of mapState.filteredEvents) {
            const marker = createMarker(event, eventMarker, leafLib);
            clusterGroupInstance.addLayer(marker);
        }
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