import { apiClient } from "./client";
import type { KideEvent, MapBoundingBox } from "../types/event";

// DTO interface for the API response
interface KideEventDTO {
  id: string;
  name: string;
  description: string | null;
  company_name: string | null;
  media_filename: string | null;
  link: string | null;
  place: string | null;
  street_address: string | null;
  city: string | null;
  latitude: number;
  longitude: number;
  date_actual_from: string;
  date_actual_until: string;
  min_price_eur: number;
  max_price_eur: number;
}


// Helper function to convert KideEventDTO to KideEvent
function convertToKideEvent(dto: KideEventDTO): KideEvent {
  return {
    id: dto.id,
    name: dto.name,
    description: dto.description,
    companyName: dto.company_name,
    mediaFilename: dto.media_filename,
    link: dto.link,
    place: dto.place,
    streetAddress: dto.street_address,
    city: dto.city,
    latitude: dto.latitude,
    longitude: dto.longitude,
    dateActualFrom: dto.date_actual_from,
    dateActualUntil: dto.date_actual_until,
    minPriceEur: dto.min_price_eur,
    maxPriceEur: dto.max_price_eur,
  };
}

export async function fetchEvents(): Promise<KideEvent[]> {
  const response = await apiClient.get<KideEventDTO[]>("/events");
  return response.data.map(convertToKideEvent);
}

export async function fetchEventsByCity(city: string): Promise<KideEvent[]> {
  const response = await apiClient.get<KideEventDTO[]>(`/events/${city}`);
  return response.data.map(convertToKideEvent);
}

export async function fetchEventsByBoundingBox(boundingBox: MapBoundingBox): Promise<KideEvent[]> {
    const { minLat, maxLat, minLng, maxLng } = boundingBox;
    const response = await apiClient.get<KideEventDTO[]>("/events/bounding-box", {
        params: {
            min_lat: minLat,
            max_lat: maxLat,
            min_lon: minLng,
            max_lon: maxLng
        }
    });
    return response.data.map(convertToKideEvent);
}
