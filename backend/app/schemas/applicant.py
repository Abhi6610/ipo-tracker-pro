from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class BrokerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    code: str
    default_depository: str
    website: Optional[str] = None
    supports_asba: bool
    supports_upi: bool


class DematAccountCreate(BaseModel):
    applicant_profile_id: str
    broker_id: Optional[str] = None
    broker_name: str = Field(..., min_length=2, max_length=120)
    depository_type: str = Field(..., pattern="^(CDSL|NSDL)$")
    dp_id: Optional[str] = Field(None, max_length=20)
    demat_number: str = Field(..., min_length=8, max_length=24)
    upi_id: Optional[str] = Field(None, max_length=120)
    is_primary: bool = False


class DematAccountUpdate(BaseModel):
    broker_id: Optional[str] = None
    broker_name: Optional[str] = Field(None, min_length=2, max_length=120)
    depository_type: Optional[str] = Field(None, pattern="^(CDSL|NSDL)$")
    dp_id: Optional[str] = Field(None, max_length=20)
    demat_number: Optional[str] = Field(None, min_length=8, max_length=24)
    upi_id: Optional[str] = Field(None, max_length=120)
    is_primary: Optional[bool] = None
    is_active: Optional[bool] = None


class DematAccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    applicant_profile_id: str
    broker_id: Optional[str] = None
    broker_name: str
    depository_type: str
    dp_id: Optional[str] = None
    demat_masked: str
    upi_id_masked: Optional[str] = None
    is_primary: bool
    is_active: bool
    created_at: datetime


class ApplicantProfileCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    relationship_label: str = Field("Self", min_length=2, max_length=40)
    pan: str = Field(..., min_length=10, max_length=12)
    notes: Optional[str] = None


class ApplicantProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    relationship_label: Optional[str] = Field(None, min_length=2, max_length=40)
    pan: Optional[str] = Field(None, min_length=10, max_length=12)
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class ApplicantProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    relationship_label: str
    pan_masked: str
    notes: Optional[str] = None
    is_active: bool
    demat_accounts: List[DematAccountOut] = []
    application_count: int = 0
    created_at: datetime
