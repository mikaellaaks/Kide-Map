// Bridge between the sidebar's "back" button and the map, which owns the camera.
// Map.svelte installs the real handler while it is mounted.
export const mapActions = {
    /** Fly back to where the map was before the event zoom, then clear the selection. */
    back: (): void => {},
};