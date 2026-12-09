<script lang="ts">
    import type { DivIcon, Map, Marker, MarkerClusterGroup } from 'leaflet';
    import type {} from 'leaflet.markercluster';
    import { untrack } from 'svelte';
    import { fetchAllEvents } from '$lib/api';
    import type typeofLeaflet from 'leaflet';
    import type { KideEvent } from '$lib/types';
    import { mapState } from '$lib/state.svelte';

    type LType = typeof import('leaflet');

    const BASE_COORDS: [number, number] = [63.1, 27.5];
    const BASE_ZOOM = 7;
    const MIN_ZOOM = 6;
    const EVENT_ZOOM = 18;

    const ATTRIBUTION = '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>';
    const TILE_LAYER_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

    const ICON_SIZE = 16;
    const MAX_CLUSTER_RADIUS = 80;
    const CLUSTER_ZOOM_THRESHOLD = 12;
    const CLUSTER_RADIUS = 20;

    // One animation style for every programmatic camera move (cluster click, city select, reset)
    const FLY_DURATION = 0.8;
    const FLY_PADDING: [number, number] = [48, 48];
    const CITY_MAX_ZOOM = 13;

    let mapContainer: HTMLDivElement;

    let mapInstance = $state.raw<Map | null>(null);
    let clusterGroupInstance = $state.raw<MarkerClusterGroup | null>(null);
    let leafLib = $state.raw<typeof typeofLeaflet | null>(null);

    // Markers are created once per event and reused. Plain (non-reactive) bookkeeping.
    const markers: Record<string, Marker> = {};
    const shownIds = new Set<string>();
    let previousCity = '';

    // Get the Leaflet library from the global window object if it exists
    const getLeaflet = () => (typeof window !== 'undefined' ? (window as any).L : null);

    // Create a custom icon for event markers
    const getCustomIcon = (L: LType) =>
        L.divIcon({
            className: 'event-marker',
            html: '<div class="event-marker-dot"></div>',
            iconSize: [ICON_SIZE, ICON_SIZE],
            iconAnchor: [ICON_SIZE / 2, ICON_SIZE / 2],
        });

    // Initialize the Leaflet map with the specified base coordinates and zoom level
    const initMap = (L: LType) => {
        const map: Map = L.map(mapContainer).setView(BASE_COORDS, BASE_ZOOM);
        map.setMinZoom(MIN_ZOOM);

        L.tileLayer(TILE_LAYER_URL, {
            attribution: ATTRIBUTION,
            className: 'leaflet-tile-layer',
        }).addTo(map);

        map.on('click', () => mapState.selectEvent(null));

        return map;
    };

    // Create a cluster group with custom options and icon creation function
    const createClusterGroup = (L: LType): MarkerClusterGroup =>
        L.markerClusterGroup({
            zoomToBoundsOnClick: false,
            // Adding/removing markers on filter change should not play the
            // "fly in" animation, otherwise it looks like random fading/teleporting
            animateAddingMarkers: false,
            chunkedLoading: true,
            maxClusterRadius: (zoom: number) =>
                zoom >= CLUSTER_ZOOM_THRESHOLD ? CLUSTER_RADIUS : MAX_CLUSTER_RADIUS,
            iconCreateFunction: (cluster: any) => {
                const count = cluster.getChildCount();
                return L.divIcon({
                    html: `<div class="cluster-bubble" style="background:var(--gold)">${count}</div>`,
                    className: 'cluster-icon-wrapper',
                    iconSize: L.point(36, 36),
                });
            },
        });

    // Create a marker for an event with a custom icon and bind a popup to it
    const createMarker = (event: KideEvent, eventMarker: DivIcon, L: LType): Marker =>
        L.marker([event.latitude, event.longitude], { icon: eventMarker }).on('click', () =>
            mapState.selectEvent(event.id, 'map')
        );

    // Spiderfy at max zoom / identical positions, otherwise fly into the cluster
    const handleClusterClick = (map: Map, e: any) => {
        const bounds = e.layer.getBounds();
        const isMaxZoom = map.getZoom() >= map.getMaxZoom();
        const equalBounds = bounds.getNorthEast().equals(bounds.getSouthWest());

        if (isMaxZoom || equalBounds) {
            e.layer.spiderfy();
            return;
        }

        map.flyToBounds(bounds, { padding: FLY_PADDING, duration: FLY_DURATION });
    };

    // Tell the sidebar which area the map is currently showing
    const publishBounds = (map: Map) => {
        const b = map.getBounds();
        mapState.setBounds({
            minLat: b.getSouth(),
            maxLat: b.getNorth(),
            minLng: b.getWest(),
            maxLng: b.getEast(),
        });
    };

    // 1) Create the map once, load ALL events once
    $effect(() => {
        const L: typeof typeofLeaflet = getLeaflet();
        if (!L) return;

        const map = initMap(L);
        const clusterGroup = createClusterGroup(L);

        clusterGroup.on('clusterclick', (e: any) => handleClusterClick(map, e));
        map.addLayer(clusterGroup);

        map.on('moveend', () => publishBounds(map));
        publishBounds(map);

        leafLib = L;
        mapInstance = map;
        clusterGroupInstance = clusterGroup;

        fetchAllEvents()
            .then((events) => mapState.setEvents(events))
            .catch((error) => console.error('Error fetching events:', error));

        return () => {
            map.remove();
            mapInstance = null;
            clusterGroupInstance = null;
        };
    });

    // 2) Keep markers in sync with the search/city filter.
    //    Only markers whose visibility actually changed are added/removed,
    //    so panning/zooming never rebuilds the layer (that was causing the glitches).
    $effect(() => {
        const group = clusterGroupInstance;
        const L = leafLib;
        if (!group || !L) return;

        const events = mapState.events;
        const wanted = new Set(mapState.filteredEvents.map((e) => e.id));
        const icon = getCustomIcon(L);

        const toAdd: Marker[] = [];
        const toRemove: Marker[] = [];

        for (const event of events) {
            const marker = (markers[event.id] ??= createMarker(event, icon, L));
            const isShown = shownIds.has(event.id);
            const shouldShow = wanted.has(event.id);

            if (shouldShow && !isShown) {
                toAdd.push(marker);
                shownIds.add(event.id);
            } else if (!shouldShow && isShown) {
                toRemove.push(marker);
                shownIds.delete(event.id);
            }
        }

        if (toRemove.length) group.removeLayers(toRemove);
        if (toAdd.length) group.addLayers(toAdd);
    });

    // 3) Move the camera when the selected city changes
    $effect(() => {
        const city = mapState.selectedCity;
        const map = mapInstance;
        const L = leafLib;
        if (!map || !L) return;

        untrack(() => {
            if (city === previousCity) return;
            previousCity = city;

            if (city === '') {
                map.flyTo(BASE_COORDS, BASE_ZOOM, { duration: FLY_DURATION });
                return;
            }

            const points = mapState.events
                .filter((e) => e.city === city)
                .map((e) => [e.latitude, e.longitude] as [number, number]);
            if (points.length === 0) return;

            map.flyToBounds(L.latLngBounds(points), {
                padding: FLY_PADDING,
                maxZoom: CITY_MAX_ZOOM,
                duration: FLY_DURATION,
            });
        });
    });

    // 4) Card clicked in the sidebar -> fly to its marker (same animation as the other camera moves)
    $effect(() => {
        const id = mapState.selectedEventId;
        const source = mapState.selectionSource;
        const map = mapInstance;
        if (!map || !id || source !== 'sidebar') return;

        untrack(() => {
            const event = mapState.events.find((e) => e.id === id);
            if (!event) return;

            map.flyTo([event.latitude, event.longitude], Math.max(map.getZoom(), EVENT_ZOOM), {
                duration: FLY_DURATION,
            });
        });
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
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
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