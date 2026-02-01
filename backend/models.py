from pydantic import BaseModel, Field, EmailStr, ConfigDict, field_validator
from typing import Optional, List, Literal
from datetime import datetime, timezone
import uuid

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    full_name: str
    hashed_password: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Banking info
    pix_key: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account: Optional[str] = None
    bank_agency: Optional[str] = None
    
    # Saldos em centavos (inteiros)
    available_balance: int = 0
    pending_balance: int = 0
    
class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    pix_key: Optional[str] = None
    bank_name: Optional[str] = None
    available_balance: int
    pending_balance: int
    created_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    type: Literal["payment", "payout"]
    method: Literal["pix", "boleto", "credit_card"]
    
    # Valores em centavos
    gross_amount: int
    fee_amount: int
    net_amount: int
    
    status: Literal["pending", "processing", "completed", "failed", "cancelled"] = "pending"
    
    description: Optional[str] = None
    external_id: Optional[str] = None  # ID do Asaas
    
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Campos extras para QR Code na resposta
    qr_code: Optional[str] = None
    copy_paste: Optional[str] = None

class PaymentCreate(BaseModel):
    method: Literal["pix", "boleto", "credit_card"]
    amount: float  # Em Reais (R$)
    description: Optional[str] = None
    external_id: Optional[str] = None
    
    @field_validator('amount')
    @classmethod
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be greater than 0')
        return v

class TransactionResponse(BaseModel):
    id: str
    type: str
    method: str
    gross_amount: int
    fee_amount: int
    net_amount: int
    status: str
    description: Optional[str]
    external_id: Optional[str]
    created_at: datetime
    updated_at: datetime
    qr_code: Optional[str] = None
    copy_paste: Optional[str] = None

class PayoutCreate(BaseModel):
    amount: float
    pix_key: str
    description: Optional[str] = None

class APIKeyCreate(BaseModel):
    name: str

class APIKeyResponse(BaseModel):
    id: str
    name: str
    prefix: str
    is_active: bool
    created_at: datetime
    key: Optional[str] = None

class WebhookCreate(BaseModel):
    url: str
    events: List[str]

class WebhookResponse(BaseModel):
    id: str
    url: str
    events: List[str]
    is_active: bool
    created_at: datetime
    secret: Optional[str] = None

class DashboardStats(BaseModel):
    available_balance: float
    pending_balance: float
    total_revenue: float
    total_transactions: int
    total_payouts: int
    pending_transactions: int