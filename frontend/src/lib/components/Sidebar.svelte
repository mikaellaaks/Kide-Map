<script lang="ts">
    import Card from '$lib/components/Card.svelte';
    import Search from './Search.svelte';
    import Button from './Button.svelte';
    import type { KideEvent } from '$lib/types';
	
    let { events }: { events: KideEvent[] } = $props();
</script>

<aside class="sidebar">
    <header>
        <h1>Opiskelija Tapahtumat</h1>
    </header>
    <div class="filters-container">
        <Search />
        <Button button_type="sort" button_name="Sort by" />
        <Button button_type="filters" button_name="Filters" />
    </div>
    {#each events as event (event.id)}
        <Card {event} />
    {:else}
        <p>No events found in the current map view.</p>
    {/each}
</aside>

<style>
    .sidebar {
        width: 25%;
        flex-shrink: 0;
        background-color: var(--paper);
        overflow-y: auto;
        padding: 1rem;

        scrollbar-color: gray transparent;
  }

  .filters-container {
    display: flex;
    justify-content: space-between;
    margin-bottom: 1rem;
  }

  header {
    margin-bottom: 1rem;
    border-bottom: 2px solid var(--red);
  }

</style>