<script lang="ts">
    import type * as Leaflet from 'leaflet';
    import type {} from 'leaflet.markercluster';
    import { untrack } from 'svelte';
    import { fetchAllEvents } from '$lib/api';
    import type { KideEvent } from '$lib/types';
    import { mapState } from '$lib/state.svelte';
    import { mapActions } from '$lib/mapActions';

    type LType = typeof import('leaflet');
    type ClusterClickEvent = Leaflet.LeafletEvent & { layer: Leaflet.MarkerCluster };

    interface MapContext {
        L: LType;
        map: Leaflet.Map;
        group: Leaflet.MarkerClusterGroup;
        icon: Leaflet.DivIcon;
    }

    const BASE_COORDS: [number, number] = [63.1, 27.5];
    const BASE_ZOOM = 7;
    const MIN_ZOOM = 6;
    const EVENT_ZOOM = 17;

    const ATTRIBUTION = '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>';
    const TILE_LAYER_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

    const ICON_SIZE = 16;
    const CLUSTER_ICON_SIZE = 36;
    const MAX_CLUSTER_RADIUS = 80;
    const CLUSTER_ZOOM_THRESHOLD = 12;
    const CLUSTER_RADIUS = 20;

    // One animation style for every programmatic camera move (cluster click, city select, reset)
    const FLY_DURATION = 0.65;
    const FLY_PADDING: [number, number] = [48, 48];
    const CITY_MAX_ZOOM = 13;

    let mapContainer: HTMLDivElement;

    // Everything that exists only after client-side init, set in one assignment
    let ctx = $state.raw<MapContext | null>(null);

    // Markers are created once per event and reused. Plain (non-reactive) bookkeeping.
    const markers = new Map<string, Leaflet.Marker>();
    const shownIds = new Set<string>();
    let previousCity = '';

    // View to return to after zooming in on an event. Saved on the first zoom-in only,
    // so jumping between several events still returns to where the user started.
    let savedView: { center: Leaflet.LatLng; zoom: number } | null = null;
    let onReturnEnd: (() => void) | null = null;

    const hasValidCoords = (event: KideEvent): boolean =>
        Number.isFinite(event.latitude) && Number.isFinite(event.longitude);

    const loadLeaflet = async (): Promise<LType> => {
        const mod: any = await import('leaflet');
        const L: LType = mod.default ?? { ...mod };
        (window as any).L = L;
        await import('leaflet.markercluster');
        return L;
    };

    const createEventIcon = (L: LType): Leaflet.DivIcon =>
        L.divIcon({
            className: 'event-marker',
            html: '<div class="event-marker-dot"></div>',
            iconSize: [ICON_SIZE, ICON_SIZE],
            iconAnchor: [ICON_SIZE / 2, ICON_SIZE / 2],
        });

    const initMap = (L: LType): Leaflet.Map => {
        const map = L.map(mapContainer, { minZoom: MIN_ZOOM }).setView(BASE_COORDS, BASE_ZOOM);

        L.tileLayer(TILE_LAYER_URL, {
            attribution: ATTRIBUTION,
            className: 'leaflet-tile-layer',
        }).addTo(map);

        return map;
    };

    const createClusterGroup = (L: LType): Leaflet.MarkerClusterGroup =>
        L.markerClusterGroup({
            zoomToBoundsOnClick: false,
            // Adding/removing markers on filter change should not play the
            // "fly in" animation, otherwise it looks like random fading/teleporting
            animateAddingMarkers: false,
            chunkedLoading: true,
            maxClusterRadius: (zoom: number) =>
                zoom >= CLUSTER_ZOOM_THRESHOLD ? CLUSTER_RADIUS : MAX_CLUSTER_RADIUS,
            iconCreateFunction: (cluster) =>
                L.divIcon({
                    html: `<div class="cluster-bubble" style="background:var(--gold)">${cluster.getChildCount()}</div>`,
                    className: 'cluster-icon-wrapper',
                    iconSize: L.point(CLUSTER_ICON_SIZE, CLUSTER_ICON_SIZE),
                }),
        });

    const flyToEvent = (map: Leaflet.Map, event: KideEvent) => {
        if (!hasValidCoords(event)) return;
        const zoom = Math.max(map.getZoom(), EVENT_ZOOM);
        map.flyTo([event.latitude, event.longitude], zoom, { duration: FLY_DURATION });
    };

    // Selecting is all a marker does; the camera follows the selection (effect 4)
    const createMarker = (event: KideEvent, { L, icon }: MapContext): Leaflet.Marker =>
        L.marker([event.latitude, event.longitude], { icon }).on('click', () =>
            mapState.selectEvent(event.id, 'map'),
        );

    const cancelReturn = (map: Leaflet.Map) => {
        if (onReturnEnd) map.off('moveend', onReturnEnd);
        onReturnEnd = null;
    };

    // Fly back to the saved view first. The selection is cleared only once the map has
    // arrived, so the sidebar keeps showing the event and then swaps to a correct list.
    const returnToSavedView = () => {
        const current = ctx;
        if (!current || onReturnEnd) return;

        if (!savedView) {
            mapState.selectEvent(null);
            return;
        }

        onReturnEnd = () => {
            onReturnEnd = null;
            savedView = null;
            mapState.selectEvent(null);
        };
        current.map.once('moveend', onReturnEnd);
        current.map.flyTo(savedView.center, savedView.zoom, { duration: FLY_DURATION });
    };

    // Spiderfy at max zoom / identical positions, otherwise fly into the cluster
    const handleClusterClick = (map: Leaflet.Map, { layer }: ClusterClickEvent) => {
        const bounds = layer.getBounds();
        const isMaxZoom = map.getZoom() >= map.getMaxZoom();
        const equalBounds = bounds.getNorthEast().equals(bounds.getSouthWest());

        if (isMaxZoom || equalBounds) {
            layer.spiderfy();
            return;
        }

        map.flyToBounds(bounds, { padding: FLY_PADDING, duration: FLY_DURATION });
    };

    // Tell the sidebar which area the map is currently showing
    const publishBounds = (map: Leaflet.Map) => {
        const b = map.getBounds();
        mapState.setBounds({
            minLat: b.getSouth(),
            maxLat: b.getNorth(),
            minLng: b.getWest(),
            maxLng: b.getEast(),
        });
    };

    // 1) Initialize Leaflet client-side once and load events
    $effect(() => {
        let cancelled = false;
        let map: Leaflet.Map | undefined;

        mapActions.back = returnToSavedView;

        (async () => {
            const L = await loadLeaflet();
            if (cancelled) return;

            map = initMap(L);
            const group = createClusterGroup(L);
            const icon = createEventIcon(L);
            const createdMap = map;

            group.on('clusterclick', (e) => handleClusterClick(createdMap, e as ClusterClickEvent));
            createdMap.addLayer(group);
            createdMap.on('moveend', () => publishBounds(createdMap));
            publishBounds(createdMap);

            ctx = { L, map: createdMap, group, icon };

            try {
                const events = await fetchAllEvents();
                if (!cancelled) mapState.setEvents(events);
            } catch (error) {
                console.error('Error fetching events:', error);
            }
        })();

        return () => {
            cancelled = true;
            mapActions.back = () => {};
            map?.remove();
            ctx = null;
            markers.clear();
            shownIds.clear();
            previousCity = '';
            savedView = null;
            onReturnEnd = null;
        };
    });

    // 2) Diff visible markers on filter changes without rebuilding existing markers
    $effect(() => {
        const current = ctx;
        const wanted = new Set(mapState.filteredEvents.map((e) => e.id));
        if (!current) return;

        untrack(() => {
            const toAdd: Leaflet.Marker[] = [];
            const toRemove: Leaflet.Marker[] = [];

            for (const event of mapState.events) {
                const isShown = shownIds.has(event.id);
                const shouldShow = wanted.has(event.id);

                if (shouldShow && !isShown) {
                    if (!hasValidCoords(event)) continue;
                    let marker = markers.get(event.id);
                    if (!marker) {
                        marker = createMarker(event, current);
                        markers.set(event.id, marker);
                    }
                    toAdd.push(marker);
                    shownIds.add(event.id);
                } else if (!shouldShow && isShown) {
                    const marker = markers.get(event.id);
                    if (marker) toRemove.push(marker);
                    shownIds.delete(event.id);
                }
            }

            if (toRemove.length) current.group.removeLayers(toRemove);
            if (toAdd.length) current.group.addLayers(toAdd);
        });
    });

    // 3) Move camera when selected city changes
    $effect(() => {
        const city = mapState.selectedCity;
        const current = ctx;
        if (!current) return;

        untrack(() => {
            if (city === previousCity) return;
            previousCity = city;

            const { L, map } = current;

            if (city === '') {
                map.flyTo(BASE_COORDS, BASE_ZOOM, { duration: FLY_DURATION });
                return;
            }

            const points = mapState.events
                .filter((e) => e.city === city && hasValidCoords(e))
                .map((e) => [e.latitude, e.longitude] as [number, number]);

            if (points.length === 0) return;

            map.flyToBounds(L.latLngBounds(points), {
                padding: FLY_PADDING,
                maxZoom: CITY_MAX_ZOOM,
                duration: FLY_DURATION,
            });
        });
    });

    // 4) Zoom to the selected event (from a marker or a sidebar card).
    //    Clearing the selection is handled by returnToSavedView, not here.
    $effect(() => {
        const id = mapState.selectedEventId;
        const current = ctx;
        if (!current || !id) return;

        untrack(() => {
            const event = mapState.events.find((e) => e.id === id);
            if (!event) return;

            cancelReturn(current.map); // picked another event mid-return
            savedView ??= { center: current.map.getCenter(), zoom: current.map.getZoom() };
            flyToEvent(current.map, event);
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