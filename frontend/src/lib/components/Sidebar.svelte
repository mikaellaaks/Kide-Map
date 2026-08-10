<script lang="ts">
    import Card from '$lib/components/Card.svelte';
    import type { KideEvent } from '$lib/types';

    let { events }: { events: KideEvent[] } = $props();
</script>

<aside class="sidebar">
    <p>Events listed: {events.length}</p>
    {#each events as event (event.id)}
        <Card {event} />
    {:else}
        <p>No events found in the current map view.</p>
    {/each}
</aside>

<style>
    .sidebar {
        width: 35%;
        flex-shrink: 0;
        background-color: #f9fafb;
        border-right: 1px solid #e5e7eb;
        overflow-y: auto;
        padding: 1rem;
  }

</style>