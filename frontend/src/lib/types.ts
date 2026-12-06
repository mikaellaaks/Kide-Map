export interface KideEvent {
    id: string;
    name: string;
    descriptionFi: string | null;
    descriptionEn: string | null;
    companyName: string | null;
    mediaFilename: string | null;
    link: string | null;

    // Location
    place: string | null;
    streetAddress: string | null;
    city: string | null;
    latitude: number;
    longitude: number;

    // Timing
    dateActualFrom: string;
    dateActualUntil: string;
    dateSalesFrom: string | null;
    dateSalesUntil: string | null;

    // Pricing
    minPrice: number;
    maxPrice: number;

    // Sales status
    salesStarted: boolean;
    salesEnded: boolean;
    salesOngoing: boolean;
    salesPaused: boolean;

    // Ticket status
    hasFreeInventoryItems: boolean;
    hasInventoryItems: boolean;
    availability: number;
}

// Bounding box interface
export interface MapBoundingBox {
    minLat: number;
    maxLat: number;
    minLng: number;
    maxLng: number;
}