<script lang="ts">
  import Card from '$lib/components/Card.svelte';
  import Search from './Search.svelte';
  import Button from './Button.svelte';
  import { mapState } from '$lib/state.svelte';
  import { mapActions } from '$lib/mapActions';
  import type { KideEvent } from '$lib/types';

  const selected = $derived(
    mapState.events.find((e) => e.id === mapState.selectedEventId) ?? null,
  );

  // Keep rendering the last selected event while the detail view slides out
  let shown = $state.raw<KideEvent | null>(null);
  $effect.pre(() => {
    if (selected) shown = selected;
  });

  // Freeze the list while a detail is open. The map zooms in, so "visible on the map"
  // shrinks to a few events, but the list should be exactly as the user left it.
  let listEvents = $state.raw(mapState.visibleEvents);
  $effect.pre(() => {
    if (!selected) listEvents = mapState.visibleEvents;
  });

  const onKeydown = (e: KeyboardEvent) => {
    if (e.key === 'Escape' && selected) mapActions.back();
  };
</script>

<svelte:window onkeydown={onKeydown} />

<aside class="sidebar">
  <!-- Both views stay mounted, so the list keeps its scroll position -->
  <div class="view list" class:away={!!selected} inert={!!selected}>
    <header>
      <h1>Opiskelijakartta</h1>
      <img src="icon.svg" alt="Website Logo" class="logo" />
    </header>
    <div class="filters-container">
      <Search />
      <Button buttonType="sort" buttonName="Järjestä" />
      <Button buttonType="filters" buttonName="Suodata" />
    </div>

    {#each listEvents as event (event.id)}
      <Card {event} />
    {:else}
      <p>Kartalla ei löydy tapahtumia.</p>
    {/each}
  </div>

  <div class="view detail" class:active={!!selected} inert={!selected}>
    <button class="back-btn" onclick={() => mapActions.back()}>
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M19 12H5" />
        <path d="M12 19l-7-7 7-7" />
      </svg>
      Takaisin
    </button>

    {#if shown}
      {#key shown.id}
        <Card event={shown} detail />
      {/key}
    {/if}
  </div>
</aside>

<style>
  .sidebar {
    position: relative;
    width: 35%;
    height: 100vh;
    margin: 0;
    flex-shrink: 0;
    background-color: var(--paper);
    overflow: hidden;
    box-sizing: border-box;
  }

  /* Each view is a full-size scroller of its own, stacked on top of each other */
  .view {
    position: absolute;
    inset: 0;
    overflow-y: auto;
    padding: 1rem;
    box-sizing: border-box;
    scrollbar-color: gray transparent;
    transition:
      transform 0.3s ease,
      opacity 0.3s ease;
  }

  .view[inert] {
    pointer-events: none;
  }

  .list.away {
    transform: translateX(-2rem);
    opacity: 0;
  }

  .detail {
    transform: translateX(2rem);
    opacity: 0;
  }

  .detail.active {
    transform: none;
    opacity: 1;
  }

  @media (prefers-reduced-motion: reduce) {
    .view {
      transition: none;
    }
  }

  .back-btn {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    height: 2.5rem;
    margin-bottom: 1rem;
    padding: 0.5rem 1rem;
    border: none;
    border-radius: 8px;
    background-color: var(--red);
    color: white;
    font-size: 1rem;
    font-weight: bold;
    cursor: pointer;
  }

  .back-btn:hover {
    background-color: var(--dark-red);
  }

  .filters-container {
    display: flex;
    justify-content: space-between;
    margin-bottom: 1rem;
  }

  header {
    margin-bottom: 1rem;
    border-bottom: 2px solid var(--red);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
  }

  .logo {
    width: 120px;
    height: 120px;
  }
</style>