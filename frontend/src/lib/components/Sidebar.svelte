<script lang="ts">
    import Card from '$lib/components/Card.svelte';
</script>

<aside class="sidebar">
    <Card />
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