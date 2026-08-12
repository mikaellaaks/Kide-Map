<script lang="ts">

    let { button_type, button_name }: { button_type: string, button_name: string } = $props();

</script>

<button id={button_type}>{button_name}</button>


<style>
    button {
        font-weight: 600;
        font-weight: bold;
        font-size: 1rem;
        padding: 0.5rem 1rem;
        margin-left: 0.5rem;
        width: fit-content;
        height: 2.5rem;
        text-wrap: nowrap;
        border: none;
        border-radius: 8px;
        background-color: var(--red);
        color: white;
        cursor: pointer;

    }

    button:hover {
        background-color: var(--dark-red);
    }

</style>