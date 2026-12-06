from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from test_session_fastapi.models import EligibilitySite

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    item_count: int = Field(serialization_alias="itemCount")
    total_item_count: int = Field(serialization_alias="totalItemCount")
    items: list[T]


class SessionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=3, max_length=255)


class SessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    name: str
    date_created: datetime = Field(serialization_alias="dateCreated")


class AddressSchema(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    street_number: str = Field(default="")
    street_name: str = Field(min_length=1)
    post_code: str = Field(min_length=1)
    city: str = Field(min_length=1)


class CoordinatesSchema(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    latitude: str
    longitude: str

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, v: str) -> str:
        try:
            lat = float(v)
        except ValueError as exc:
            raise ValueError("La latitude doit être un nombre valide") from exc
        if not -90 <= lat <= 90:
            raise ValueError("La latitude doit être comprise entre -90 et 90")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, v: str) -> str:
        try:
            lon = float(v)
        except ValueError as exc:
            raise ValueError("La longitude doit être un nombre valide") from exc
        if not -180 <= lon <= 180:
            raise ValueError("La longitude doit être comprise entre -180 et 180")
        return v


class SiteCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=3, max_length=255)
    address: AddressSchema
    coordinates: CoordinatesSchema


class SiteRead(BaseModel):
    id: int
    name: str
    address: AddressSchema
    coordinates: CoordinatesSchema

    @classmethod
    def from_db(cls, site: EligibilitySite) -> "SiteRead":
        assert site.id is not None
        return cls(
            id=site.id,
            name=site.name,
            address=AddressSchema(
                street_number=site.street_number,
                street_name=site.street_name,
                post_code=site.post_code,
                city=site.city,
            ),
            coordinates=CoordinatesSchema(
                latitude=site.latitude,
                longitude=site.longitude,
            ),
        )