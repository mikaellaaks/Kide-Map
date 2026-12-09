<script lang="ts">
  import Card from '$lib/components/Card.svelte';
  import Search from './Search.svelte';
  import Button from './Button.svelte';
  import { mapState } from '$lib/state.svelte';

  let sidebarEl: HTMLElement;
  let anchor: { id: string; top: number } | null = null;

  // Before the list re-renders: remember where the selected card sits in the sidebar
  $effect.pre(() => {
    void mapState.visibleEvents;
    const id = mapState.selectedEventId;
    const el = id ? document.getElementById(`event-${id}`) : null;

    anchor =
      el && sidebarEl && mapState.selectionSource === 'sidebar'
        ? { id: id!, top: el.getBoundingClientRect().top - sidebarEl.getBoundingClientRect().top }
        : null;
  });

  // After the list re-rendered: scroll so it's back at that position
  $effect(() => {
    void mapState.visibleEvents;
    if (!anchor || !sidebarEl) return;

    const el = document.getElementById(`event-${anchor.id}`);
    if (!el) return;

    const top = el.getBoundingClientRect().top - sidebarEl.getBoundingClientRect().top;
    sidebarEl.scrollTop += top - anchor.top;
  });
</script>

<aside class="sidebar" bind:this={sidebarEl}>
    <header>
        <h1>Opiskelijakartta</h1>
        <img src="icon.svg" alt="Website Logo" class="logo" />
    </header>
    <div class="filters-container">
        <Search/>
        <Button buttonType="sort" buttonName="Järjestä" />
        <Button buttonType="filters" buttonName="Suodata" />
    </div>
    
    {#each mapState.visibleEvents as event (event.id)}
        <Card {event} />
    {:else}
        <p>Kartalla ei löydy tapahtumia.</p>
    {/each}
</aside>

<style>
  .sidebar {
    width: 35%;
    height: 100vh;
    margin: 0;
    flex-shrink: 0;
    background-color: var(--paper);
    overflow-y: auto;
    padding: 1rem;
    scrollbar-color: gray transparent;
    box-sizing: border-box;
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