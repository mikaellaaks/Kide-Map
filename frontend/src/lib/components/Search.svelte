<script lang="ts">
	import type { KideEvent } from "$lib/types";

    let {
        searchTerm = $bindable(''),
        selectedCity = $bindable(''),
        events = $bindable([]),
    }: {
        searchTerm: string;
        selectedCity: string;
        events: KideEvent[];
    } = $props();


    // Extracts unique city names and filters out null/undefined before sorting
    let uniqueCities = $derived(
        Array.from(
            new Set(events.map((event) => event.city)
            .filter((city): city is string => Boolean(city))))
            .sort()
    );

</script>

<div class="search-filters">
  <div class="search-container">
    <svg class="search-icon" xmlns="http://www.w3.org/2000/svg" width="1.1em" height="1.1em" viewBox="0 0 24 24">
      <path fill="currentColor" d="m19.6 21l-6.3-6.3q-.75.6-1.725.95T9.5 16q-2.725 0-4.612-1.888T3 9.5t1.888-4.612T9.5 3t4.613 1.888T16 9.5q0 1.1-.35 2.075T14.7 13.3l6.3 6.3zM9.5 14q1.875 0 3.188-1.312T14 9.5t-1.312-3.187T9.5 5T6.313 6.313T5 9.5t1.313 3.188T9.5 14"/>
    </svg>
    <input 
      type="text" 
      list="event-suggestions" 
      placeholder="Etsi tapahtumia..." 
      bind:value={searchTerm} 
    />
  </div>

  <select bind:value={selectedCity} class="city-filter">
    <option value="">Kaikki kaupungit</option>
    {#each uniqueCities as city}
      <option value={city}>{city}</option>
    {/each}
  </select>
</div>

<style>
  .search-filters {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    width: 100%;
  }

  .search-container {
    position: relative;
    display: flex;
    align-items: center;
    width: 100%;
  }

  .search-icon {
    position: absolute;
    left: 0.6rem;
    color: var(--ink);
    pointer-events: none;
  }

  input[type="text"], select {
    width: 100%;
    height: 2.5rem;
    border-radius: 8px;
    border: 1px solid var(--ink);
    box-sizing: border-box;
    padding: 0.5rem;
    background: var(--white);
  }

  input[type="text"] {
    padding-left: 2.2rem;
    font: var(--font-body);
  }

  .city-filter {
    width: 100%;
    color: var(--ink);
    background: var(--white);
    font: var(--font-body);
    font-size: 0.95rem;
  }

</style>