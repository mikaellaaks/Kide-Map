<script lang="ts">
  import Card from '$lib/components/Card.svelte';
  import Search from './Search.svelte';
  import Button from './Button.svelte';
  import { mapState } from '$lib/state.svelte';
</script>

<aside class="sidebar">
    <header>
        <h1>Opiskelijakartta</h1>
        <img src="icon.svg" alt="Website Logo" class="logo" />
    </header>
    <div class="filters-container">
        <Search/>
        <Button buttonType="sort" buttonName="Järjestä" />
        <Button buttonType="filters" buttonName="Suodata" />
    </div>
    
    {#each mapState.filteredEvents as event (event.id)}
        <Card {event} />
    {:else}
        <p>Kartalla ei löydy tapahtumia.</p>
    {/each}
</aside>

<style>
  .sidebar {
    width: 25%;
    height: 100vh;
    margin: 0;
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