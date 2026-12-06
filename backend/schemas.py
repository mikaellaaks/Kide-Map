from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Union
from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class Company(BaseModel):
    id: str
    name: str


class Product(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    company_id: str = Field(..., alias="companyId")
    product_type: int = Field(..., alias="productType")
    name: str
    description: Optional[Union[str, dict]] = None
    media_filename: Optional[str] = Field(None, alias="mediaFilename")

    @field_validator("media_filename", mode="before")
    @classmethod
    def parse_media_filename(cls, value: Optional[str]) -> Optional[str]:
        if not value:
            return None
        if value.startswith(("http://", "https://")):
            return value
        base_url = "https://portalvhdsp62n0yt356llm.blob.core.windows.net/bailataan-mediaitems/"
        return f"{base_url}{value.lstrip('/')}"

    date_actual_from: datetime = Field(..., alias="dateActualFrom")
    date_actual_until: datetime = Field(..., alias="dateActualUntil")
    date_publish_from: Optional[datetime] = Field(None, alias="datePublishFrom")
    date_publish_until: Optional[datetime] = Field(None, alias="datePublishUntil")
    date_sales_from: Optional[datetime] = Field(None, alias="dateSalesFrom")
    date_sales_until: Optional[datetime] = Field(None, alias="dateSalesUntil")
    date_modified: Optional[datetime] = Field(None, alias="dateModified")

    place: Optional[str] = None
    street_address: Optional[str] = Field(None, alias="streetAddress")
    postal_code: Optional[str] = Field(None, alias="postalCode")
    city: Optional[str] = None
    country: Optional[str] = None
    time_zone: str = Field(..., alias="timeZone")
    latitude: float
    longitude: float
    favorited_times: int = Field(0, alias="favoritedTimes")
    is_favorited: bool = Field(False, alias="isFavorited")
    availability: int = Field(0)
    has_reservations: bool = Field(False, alias="hasReservations")

    min_price: int = Field(0, alias="minPrice")
    max_price: int = Field(0, alias="maxPrice")

    @field_validator("min_price", "max_price", mode="before")
    @classmethod
    def parse_price(cls, value):
        if isinstance(value, dict):
            return value.get("eur", 0)
        if value is None:
            return 0
        return value

    has_inventory_items: bool = Field(False, alias="hasInventoryItems")
    has_free_inventory_items: bool = Field(False, alias="hasFreeInventoryItems")
    is_long: bool = Field(False, alias="isLong")
    is_actual: bool = Field(False, alias="isActual")
    sales_started: bool = Field(False, alias="salesStarted")
    sales_ended: bool = Field(False, alias="salesEnded")
    sales_ongoing: bool = Field(False, alias="salesOngoing")
    sales_paused: bool = Field(False, alias="salesPaused")
    time: int = Field(0)
    time_until_sales_start: int = Field(0, alias="timeUntilSalesStart")


class Variant(BaseModel):
    id: str
    name: str
    inventory_id: Optional[str] = Field(None, alias="inventoryId")
    currency_code: Optional[str] = Field("EUR", alias="currencyCode")
    price_per_item: int = Field(0, alias="pricePerItem")
    vat: int = Field(0)
    availability: int = Field(0)
    has_reservations: bool = Field(False, alias="hasReservations")
    is_product_variant_haka_authentication_required: bool = Field(
        False, alias="isProductVariantHakaAuthenticationRequired"
    )
    is_product_variant_transferable: bool = Field(
        True, alias="isProductVariantTransferable"
    )
    product_variant_maximum_item_quantity_per_user: int = Field(
        0, alias="productVariantMaximumItemQuantityPerUser"
    )
    product_variant_maximum_reservable_quantity: int = Field(
        0, alias="productVariantMaximumReservableQuantity"
    )
    product_variant_minimum_reservable_quantity: int = Field(
        0, alias="productVariantMinimumReservableQuantity"
    )
    is_counted_towards_max_total_product_reservations_per_checkout: bool = Field(
        False, alias="isCountedTowardsMaxTotalProductReservationsPerCheckout"
    )
    is_counted_towards_min_total_product_reservations_per_checkout: bool = Field(
        False, alias="isCountedTowardsMinTotalProductReservationsPerCheckout"
    )
    access_control_membership_ids: Optional[List[str]] = Field(
        None, alias="accessControlMembershipIds"
    )
    product_id: Optional[str] = Field(None, alias="productId")
    product_type: Optional[int] = Field(None, alias="productType")
    product_date_sales_from: Optional[datetime] = Field(None, alias="productDateSalesFrom")
    is_product_variant_membership_required: bool = Field(
        False, alias="isProductVariantMembershipRequired"
    )
    is_product_variant_student_card_required: bool = Field(
        False, alias="isProductVariantStudentCardRequired"
    )
    sales_started: bool = Field(False, alias="salesStarted")
    sales_ended: bool = Field(False, alias="salesEnded")
    sales_ongoing: bool = Field(False, alias="salesOngoing")


class Category(BaseModel):
    id: str
    name: str
    ordering_number: int = Field(0, alias="orderingNumber")


class KideResponseModel(BaseModel):
    company: Company
    product: Product
    variants: Optional[List[Variant]] = Field(default_factory=list)
    categories: Optional[List[Category]] = Field(default_factory=list)


class EventResponse(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    id: str
    name: str
    description_fi: Optional[str] = None
    description_en: Optional[str] = None
    company_name: Optional[str] = None
    media_filename: Optional[str] = None
    link: Optional[str] = None
    place: Optional[str] = None
    street_address: Optional[str] = None
    city: Optional[str] = None
    latitude: float
    longitude: float
    date_actual_from: datetime
    date_actual_until: datetime
    date_sales_from: Optional[datetime] = None
    date_sales_until: Optional[datetime] = None
    date_modified: Optional[datetime] = None
    min_price: int
    max_price: int
    sales_started: bool
    sales_ended: bool
    sales_ongoing: bool
    sales_paused: bool
    has_free_inventory_items: bool
    has_inventory_items: bool
    availability: int


class EventDate(BaseModel):
    id: str
    date_modified: Optional[datetime] = None


class CategoryResponse(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )

    id: str
    name_fi: str
    name_en: str
    ordering_number: int