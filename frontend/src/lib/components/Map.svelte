<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import type L from 'leaflet';
	import { mapState } from '$lib/state.svelte';
	import { fetchEventsByBoundingBox } from '$lib/api';

	let mapContainer: HTMLDivElement;
	let map: L.Map | undefined;
	let markersLayer: L.LayerGroup | undefined;

	onMount(async () => {
		const Leaflet = (await import('leaflet')).default;

		map = Leaflet.map(mapContainer).setView([51.505, -0.09], 13);

		Leaflet.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
			attribution:
				'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
		}).addTo(map);

		markersLayer = Leaflet.layerGroup().addTo(map);

		await updateMarkers();

		map.on('moveend', async () => {
			await updateMarkers();
		});
	});

	async function updateMarkers() {
		if (!map || !markersLayer) return;

		const bounds = map.getBounds();
		const events = await fetchEventsByBoundingBox({
			minLat: bounds.getSouthWest().lat,
			minLng: bounds.getSouthWest().lng,
			maxLat: bounds.getNorthEast().lat,
			maxLng: bounds.getNorthEast().lng
		});

		mapState.setEvents(events);
	}

	$effect(() => {
		const eventsToDraw = mapState.events;
		drawMarkers(eventsToDraw);
	});

	async function drawMarkers(events: typeof mapState.events) {
		if (!map || !markersLayer) return;

		markersLayer.clearLayers();

		const Leaflet = (await import('leaflet')).default;

		events.forEach((event) => {
			const marker = Leaflet.marker([event.latitude, event.longitude]);
			marker.bindPopup(`<b>${event.name}</b>`);

			if (markersLayer) {
				markersLayer.addLayer(marker);
			}
		});
	}

	onDestroy(() => {
		map?.remove();
	});
</script>

<div bind:this={mapContainer} class="map"></div>

<style>
	.map {
		width: 100%;
		height: 100%;
	}
</style>
