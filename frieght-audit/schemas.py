from datetime import date
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class _Row(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("route", "vehicle_type", check_fields=False)
    @classmethod
    def upper(cls, v: str) -> str:
        return v.upper()


class RateCard(_Row):
    route: str = Field(min_length=1)
    vehicle_type: str = Field(min_length=1)
    base_rate: int = Field(ge=0)  # VND, số nguyên
    free_days: int = Field(ge=0)
    storage_rate_per_day: int = Field(ge=0)
    surcharge_caps: str = ""  # "TOLL:250000;FUEL:350000"
    contract_terms: str = ""


class ActualOp(_Row):
    shipment_id: str = Field(min_length=1)
    route: str = Field(min_length=1)
    vehicle_type: str = Field(min_length=1)
    arrival_date: Optional[date] = None
    departure_date: Optional[date] = None

    @field_validator("arrival_date", "departure_date", mode="before")
    @classmethod
    def blank(cls, v: object) -> object:
        return None if isinstance(v, str) and not v.strip() else v


class BillLine(_Row):
    invoice_id: str = Field(min_length=1)
    shipment_id: str = Field(min_length=1)
    route: str = Field(min_length=1)
    vehicle_type: str = Field(min_length=1)
    freight_amount: int = Field(ge=0)
    storage_amount: int = Field(ge=0)
    surcharge_code: str = ""
    surcharge_amount: int = Field(ge=0)
    total_amount: int = Field(ge=0)
    note: str = ""


class Status(str, Enum):
    MATCHED = "MATCHED"
    MISMATCH = "MISMATCH"
    REVIEW = "REVIEW"


class AuditResult(BaseModel):
    line_no: int
    invoice_id: str
    shipment_id: str
    status: Status
    flags: list[str] = []
    billed_total: Optional[int] = None
    standard_total: Optional[int] = None
    diff_amount: Optional[int] = None  # billed - standard; dương = bị tính thừa
    chargeable_days: Optional[int] = None
    standard_freight: Optional[int] = None
    standard_storage: Optional[int] = None
    standard_surcharge: Optional[int] = None
    note: str = ""
    contract_terms: str = ""


class Explanation(BaseModel):
    category: Literal["SAI_DON_GIA", "LUU_BAI", "SAI_TUYEN_XE", "PHU_PHI", "CHUNG_TU", "KHAC"]
    explanation: str = Field(min_length=1, max_length=1500)
    action: str = Field(min_length=1, max_length=600)
    source: str = "LLM"
