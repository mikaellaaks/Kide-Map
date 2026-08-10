<script lang="ts">
	import type { KideEvent } from '$lib/types';
	import Header from '$lib/components/Header.svelte';
	import Map from '$lib/components/Map.svelte';
	import Sidebar from '$lib/components/Sidebar.svelte';

	let events: KideEvent[] = $state([]);
</script>

<div class="app-layout">
	<Header />
	<main class="content-area">
		<Sidebar {events} />
		<Map onEventsChange={(fetchedEvents) => { events = fetchedEvents; }}/>
	</main>
</div>

<style>
	:global(body) {
		margin: 0;
		padding: 0;
		width: 100vw;
		height: 100vh;
		overflow: hidden;
	}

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
</style>