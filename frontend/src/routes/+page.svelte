<script lang="ts">
	import type { KideEvent } from '$lib/types';
	import Header from '$lib/components/Header.svelte';
	import Map from '$lib/components/Map.svelte';
	import Sidebar from '$lib/components/Sidebar.svelte';
	import '../lib/app.css'

	let events: KideEvent[] = $state([]);
</script>

<div class="app-layout">
	<main class="content-area">
		<Sidebar {events}/>
		<div class="map-container">
			<Map onEventsChange={(fetchedEvents) => { events = fetchedEvents; }}/>
		</div>
		
	</main>
</div>

<style>
	.app-layout {
		display: flex;
		flex-direction: column;
		height: 100vh;
		width: 100vw;
	}

	.content-area {
		display: flex;
		flex-grow: 1;
		overflow: hidden;
	}

	.map-container {
		flex-grow: 1;
		margin: 12px;
	}

</style>