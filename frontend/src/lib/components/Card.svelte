<script lang="ts">
  import type { KideEvent } from '$lib/types';
  import { slide } from 'svelte/transition';
  import { mapState } from '$lib/state.svelte';
  let { event }: { event: KideEvent } = $props();

  let cardEl: HTMLElement;

  const expanded = $derived(mapState.selectedEventId === event.id);

  const toggle = () => {
    mapState.selectEvent(expanded ? null : event.id, 'sidebar');
  };

  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      toggle();
    }
  };

  const MARGIN = 16; // breathing room at the sidebar's top/bottom edge

  let detailsEl = $state<HTMLElement>();

  // Scrolls ONLY the sidebar (the card's parent), never the page.
  // alignCardTop: jump the card to the top first (used for map clicks).
  const reveal = (alignCardTop: boolean) => {
    const scroller = cardEl?.parentElement;
    if (!scroller || !detailsEl) return;

    const view = scroller.getBoundingClientRect();
    const top = view.top + MARGIN;
    const bottom = view.bottom - MARGIN;

    if (alignCardTop) {
      scroller.scrollTop += cardEl.getBoundingClientRect().top - top;
    }

    const d = detailsEl.getBoundingClientRect();
    if (d.height >= bottom - top || d.top < top) {
      // Description can't fit (or is above the edge): show it from its start
      scroller.scrollTop += d.top - top;
    } else if (d.bottom > bottom) {
      // Cut off at the bottom: scroll just enough to show all of it
      scroller.scrollTop += d.bottom - bottom;
    }
    // Otherwise it's already fully visible: don't move
  };

  // Selected from the map: jump to the card, then make sure the description is visible
  $effect(() => {
    if (expanded && detailsEl && mapState.selectionSource === 'map') reveal(true);
  });


  const formatDateRange = (startStr: string, endStr: string): string => {
    const start = new Date(startStr);
    const end = new Date(endStr);
    const options: Intl.DateTimeFormatOptions = { day: '2-digit', month: '2-digit', year: 'numeric', timeZone: 'Europe/Helsinki' };
    
    const startDate = start.toLocaleDateString('fi-FI', options);
    const endDate = end.toLocaleDateString('fi-FI', options);

    return startDate === endDate ? startDate : `${startDate} – ${endDate}`;
  };

  const formatTimeRange = (startStr: string, endStr: string): string => {
    const start = new Date(startStr);
    const end = new Date(endStr);
    const options: Intl.DateTimeFormatOptions = { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Helsinki' };

    return `${start.toLocaleTimeString('fi-FI', options)} – ${end.toLocaleTimeString('fi-FI', options)}`;
  };

  const formatSingleTime = (timeStr: string): string => {
    const time = new Date(timeStr);
    const options: Intl.DateTimeFormatOptions = { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Helsinki' };

    return time.toLocaleTimeString('fi-FI', options);
  };

  const formatPrice = (cents: number): string => (cents / 100).toFixed(2).replace('.', ',');
</script>

<article class="event-card" class:expanded bind:this={cardEl} id={`event-${event.id}`}>
  <div
    class="card-toggle"
    role="button"
    tabindex="0"
    aria-expanded={expanded}
    onclick={toggle}
    onkeydown={onKey}
  >
    <div class="card-body">
    {#if event.mediaFilename}
      <figure class="card-media">
        <img src={event.mediaFilename} alt="" class="event-image" loading="lazy" />
      </figure>

    {:else}
      <figure class="card-media"></figure>
    {/if}
    
    <div class="card-info">
      <div class="card-header">
        <h2 class="card-title">{event.name}</h2>
      </div>

      <div class="category-container">
        
      </div>

      <div class="meta-row date">
        <svg class="icon" viewBox="0 0 20 20" fill="currentColor">
          <path fill-rule="evenodd" d="M5.75 2a.75.75 0 01.75.75V4h7V2.75a.75.75 0 011.5 0V4h.25A2.75 2.75 0 0118 6.75v8.5A2.75 2.75 0 0115.25 18H4.75A2.75 2.75 0 012 15.25v-8.5A2.75 2.75 0 014.75 4H5V2.75A.75.75 0 015.75 2zm-1 5.5c-.69 0-1.25.56-1.25 1.25v6.5c0 .69.56 1.25 1.25 1.25h10.5c.69 0 1.25-.56 1.25-1.25v-6.5c0-.69-.56-1.25-1.25-1.25H4.75z" clip-rule="evenodd" />
        </svg>
        <span class="info-text">{formatDateRange(event.dateActualFrom, event.dateActualUntil)}</span>
      </div>

      <div class="meta-row time">
        <svg class="icon" viewBox="0 0 20 20" fill="currentColor">
          <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm.75-13a.75.75 0 00-1.5 0v5c0 .2.08.39.22.53l3 3a.75.75 0 001.06-1.06l-2.78-2.78V5z" clip-rule="evenodd" />
        </svg>
        <span class="info-text">klo {formatTimeRange(event.dateActualFrom, event.dateActualUntil)}</span>
      </div>

      <div class="meta-row location">
        <svg class="icon" viewBox="0 0 20 20" fill="currentColor">
          <path fill-rule="evenodd" d="M9.69 18.933l.003.001C9.89 19.02 10 19 10 19s.11.02.307-.066l.003-.001.006-.003.018-.008a5.741 5.741 0 00.281-.14c.186-.096.446-.24.757-.433.62-.384 1.445-.966 2.274-1.765C15.302 14.988 17 12.493 17 9A7 7 0 103 9c0 3.492 1.698 5.988 3.355 7.584a13.731 13.731 0 003.03 2.198l.018.009.006.003zM10 11.25a2.25 2.25 0 100-4.5 2.25 2.25 0 000 4.5z" clip-rule="evenodd" />
        </svg>
        <address class="info-text">{event.city}, <span class="place">{event.place}</span></address>
      </div>

      <div class="price">
        {#if !event.hasInventoryItems}
          <span class="badge free">Vapaa pääsy</span>
        {:else if event.hasFreeInventoryItems}
          <span class="badge free">Ilmaislippuja</span>
        {:else if event.availability <= 0 && event.salesOngoing && !event.salesEnded && !event.salesPaused}
          <span class="badge sold-out">Loppuunmyyty</span>
        {:else if !event.salesStarted && event.dateSalesFrom}
          <span class="badge">Myynti alkaa {formatDateRange(event.dateSalesFrom, event.dateSalesFrom)} klo {formatSingleTime(event.dateSalesFrom)}</span>
        {:else if event.salesPaused}
          <span class="badge muted">Myynti keskeytetty</span>
        {:else if event.salesEnded}
          <span class="badge muted">Myynti päättynyt</span>
        {:else if event.minPrice === event.maxPrice}
          <span class="badge"> {formatPrice(event.minPrice)} €</span>
        {:else}
          <span class="badge"> {formatPrice(event.minPrice)} € – {formatPrice(event.maxPrice)} €</span>
        {/if}
      </div>
    </div>
  </div>
  </div>
  {#if expanded}
  <div
    class="card-details"
    bind:this={detailsEl}
    transition:slide={{ duration: mapState.selectionSource === 'map' ? 0 : 200 }}
    onintroend={() => {
      if (mapState.selectionSource === 'sidebar') reveal(false);
    }}
  >
    {#if event.descriptionFi}
      <p class="description">{event.descriptionFi}</p>
    {/if}
    <a class="kide-link" href={event.link} target="_blank" rel="noopener noreferrer">
      Avaa Kidessä →
    </a>
  </div>
  {/if}
</article>

<style>

  .badge {
    display: inline-block;
    padding: 0.25rem 0.5rem;
    border-radius: 16px;
    border: 1px solid var(--ink);
    background: var(--paper);
    color: var(--ink);
  }

  .badge.free {
    background: var(--light-green);
    color: var(--moss);
  }

  .badge.sold-out {
    background: var(--red);
    color: var(--white);
  }

  .badge.muted {
    background: var(--ink);
    color: var(--white);
  }

  .event-card {
    display: flex;
    flex-direction: column;
    background: var(--white);
    border-radius: 8px;
    border: 1px solid var(--ink);
    padding: 1rem;
    margin-bottom: 1rem;
    gap: 0.75rem;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
    text-decoration: none;
    color: inherit;
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
  }

  .event-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  }

  .event-card {
    scroll-margin-top: 0.5rem;
  }

  .event-card.expanded {
    border-color: var(--red);
  }

  .card-toggle {
    cursor: pointer;
  }

  .card-details {
    border-top: 1px solid var(--ink);
    padding-top: 0.75rem;
    margin-top: 0.75rem;
  }

  .description {
    margin: 0 0 0.75rem;
    font-size: 0.9rem;
    line-height: 1.4;
    color: var(--ink);
    white-space: pre-line; /* keeps paragraph breaks from the description */
  }

  .kide-link {
    display: inline-block;
    padding: 0.35rem 0.75rem;
    border-radius: 16px;
    background: var(--red);
    color: var(--white);
    text-decoration: none;
    font-weight: 600;
    font-size: 0.9rem;
  }

  .card-header {
    padding-bottom: 0.5rem;
  }

  .card-title {
    margin: 0;
    font-size: 1.1rem;
    font-weight: 600;
    color: #111827;
    line-height: 1.3;
    transition: color 0.15s ease;
  }

  .event-card:hover .card-title {
    color: var(--red);
  }

  .card-body {
    display: flex;
    justify-content: flex-start;
    align-items: flex-start;
    gap: 1rem;
  }

  .card-info {
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
    flex: 1;
    font-size: 0.9rem;
    color: var(--ink);
  }

  .meta-row {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    line-height: 1.25;
  }

  .meta-row.location {
    align-items: flex-start;
    min-height: calc(0.9rem * 1.25 * 2);
  }

  .icon {
    width: 1rem;
    height: 1rem;
    flex-shrink: 0;
    color: var(--ink);
    opacity: 0.75;
  }

  .info-text {
    color: var(--ink);
    opacity: 0.75;
    font-style: normal;
  }

  .price {
    font-weight: 600;
    width: fit-content;
    margin-top: 0.5rem;
  }

  .card-media {
    margin: 0;
    width: 220px;
    height: 160px;
    border-radius: 6px;
    overflow: hidden;
    background-color: var(--paper);
  }

  .card-media img {
    object-fit: fill;
    width: 100%;
    height: 100%;
  }

  

</style>