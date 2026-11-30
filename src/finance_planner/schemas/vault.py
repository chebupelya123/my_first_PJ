from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SecretCreate(BaseModel):
    label: str = Field(min_length=1, max_length=128)
    value: str = Field(min_length=1)
    master_password: str = Field(min_length=1)

class SecretRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    label: str
    created_at: datetime

class SecretReveal(BaseModel):
    master_password: str

class UnlockRequest(BaseModel):
    master_password: str

class UnlockResponse(BaseModel):
    ok: bool
