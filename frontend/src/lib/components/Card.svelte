<script lang="ts">
    import type { KideEvent } from '$lib/types';
    let { event }: { event: KideEvent } = $props();

    const formatDate = (dateString: string): string => {
        const date = new Date(dateString);
        return date.toLocaleDateString('fi-FI', { day: '2-digit', month: '2-digit', year: 'numeric' });
    };

    const formatTime = (dateString: string): string => {
        const date = new Date(dateString);
        return date.toLocaleTimeString('fi-FI', { hour: '2-digit', minute: '2-digit' });
    };

</script>



<a href={event.link} target="_blank" rel="noopener noreferrer" class="event-card">
  <header class="card-header">
    <h3 class="card-title">{event.name}</h3>
  </header>
  
  <div class="card-body">
    <div class="card-info">
      <time datetime={event.dateActualFrom}>

        {#if formatDate(event.dateActualFrom) === formatDate(event.dateActualUntil)}
          {formatDate(event.dateActualFrom)}
        {:else}
          {formatDate(event.dateActualFrom)} - {formatDate(event.dateActualUntil)}
        {/if}

      </time>
      <time datetime={event.dateActualFrom}>
        Klo {formatTime(event.dateActualFrom)} - {formatTime(event.dateActualUntil)}
      </time>
      <address class="location">{event.city}</address>
      
      {#if !event.hasInventoryItems}
        <span class="price">Vapaa pääsy</span>
      {:else if event.hasFreeInventoryItems}
        <span class="price">Ilmaislippuja</span>
      {:else if event.availability <= 0 && event.salesOngoing && !event.salesEnded && !event.salesPaused}
        <span class="price">Loppuunmyyty</span>
      {:else if !event.salesStarted && event.dateSalesFrom}
        <span class="price">Myynti alkaa {formatDate(event.dateSalesFrom)} klo {formatTime(event.dateSalesFrom)}</span>
      {:else if event.salesPaused}
        <span class="price">Myynti keskeytetty</span>
      {:else if event.salesEnded}
        <span class="price">Myynti päättynyt</span>
      {:else if event.minPriceEur === event.maxPriceEur}
        <span class="price">{(event.minPriceEur / 100).toFixed(2)} €</span>
      {:else}
        <span class="price">{(event.minPriceEur / 100).toFixed(2)} € - {(event.maxPriceEur / 100).toFixed(2)} €</span>
      {/if}
  
    </div>
    <figure class="card-media">
        {#if event.mediaFilename}
            <img src={event.mediaFilename} alt={event.name} class="event-image" loading="lazy" />
        {/if}
    </figure>
  </div>

  <footer class="card-footer">
    <span class="more-info-btn">Lisätietoja</span>
  </footer>
</a>




<style>
  .event-card {
    display: flex;
    flex-direction: column;
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    padding: 1rem;
    margin: 0.5rem;
    gap: 0.75rem;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
    text-decoration: none;
    color: inherit;
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
  }

  .event-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
    border-color: #cbd5e1;
  }

  .card-header {
    border-bottom: 1px solid #f3f4f6;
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
    color: #2563eb;
  }

  .card-body {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 1rem;
  }

  .card-info {
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
    flex: 1;
    font-size: 0.875rem;
    color: #4b5563;
  }

  address.location {
    font-style: normal;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .price {
    font-weight: 700;
    color: #059669;
    margin-top: 0.25rem;
  }

  .card-media {
    margin: 0;
    width: 350px;
    flex-shrink: 0;
    border-radius: 6px;
    overflow: hidden;
    background-color: #f3f4f6;
  }

  .card-media img {
    width: 100%;
    height: 100%;
    object-fit: fill;
  }

  .card-footer {
    display: flex;
    margin-top: auto;
  }

  .more-info-btn {
    width: 100%;
    text-align: center;
    padding: 0.5rem 1rem;
    background-color: #2563eb;
    color: #ffffff;
    font-weight: 500;
    font-size: 0.875rem;
    border-radius: 6px;
    transition: background-color 0.15s ease;
  }

  .event-card:hover .more-info-btn {
    background-color: #1d4ed8;
  }
</style>