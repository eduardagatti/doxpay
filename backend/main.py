from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, Header, Request
from fastapi.security import HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from typing import List, Optional
from datetime import datetime
import secrets

from models import (
    User, UserCreate, UserLogin, UserResponse, Token,
    Transaction, PaymentCreate, TransactionResponse,
    PayoutCreate, APIKeyCreate, APIKeyResponse,
    WebhookCreate, WebhookResponse, DashboardStats
)
from auth import (
    get_password_hash, verify_password, create_access_token,
    get_current_user, security
)
from services import FeeCalculator, AsaasService

# Carrega variáveis de ambiente
load_dotenv()

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'doxpay_db')]

app = FastAPI(title="DOXPAY Gateway", version="1.0.0")

# Routers
api_router = APIRouter(prefix="/api")
v1_router = APIRouter(prefix="/v1")

# ==================== AUTH ====================

@api_router.post("/auth/register", response_model=Token, status_code=201)
async def register(user_data: UserCreate):
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=get_password_hash(user_data.password)
    )
    
    await db.users.insert_one(user.model_dump())
    access_token = create_access_token(data={"sub": user.id})
    return Token(access_token=access_token, user=UserResponse(**user.model_dump()))

@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin):
    user_doc = await db.users.find_one({"email": credentials.email})
    if not user_doc or not verify_password(credentials.password, user_doc['hashed_password']):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    user = User(**user_doc)
    access_token = create_access_token(data={"sub": user.id})
    return Token(access_token=access_token, user=UserResponse(**user.model_dump()))

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(credentials: HTTPAuthorizationCredentials = Depends(security)):
    current_user = await get_current_user(credentials)
    user_doc = await db.users.find_one({"id": current_user['user_id']})
    return UserResponse(**user_doc)

# ==================== PAYMENTS (ASAAS) ====================

@v1_router.post("/payments", response_model=TransactionResponse, status_code=201)
async def create_payment(
    payment: PaymentCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    current_user = await get_current_user(credentials)
    user_id = current_user['user_id']
    
    # 1. Busca usuário para pegar dados
    user_doc = await db.users.find_one({"id": user_id})
    
    # 2. Cria cliente no Asaas (Simplificado: usa CPF dummy para teste sandbox)
    asaas_customer_id = await AsaasService.create_customer(
        name=user_doc['full_name'],
        email=user_doc['email'],
        cpf_cnpj="13581880091" 
    )

    # 3. Cria cobrança no Asaas
    # Gera um ID externo temporário
    temp_id = secrets.token_hex(12)
    
    try:
        asaas_response = await AsaasService.create_charge(
            customer_id=asaas_customer_id,
            billing_type=payment.method,
            value_float=payment.amount,
            description=payment.description or "Doxpay Charge",
            external_id=temp_id
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro no Gateway: {str(e)}")

    if "id" not in asaas_response:
        raise HTTPException(status_code=400, detail=f"Erro Asaas: {asaas_response}")

    # 4. Salva no Banco Local
    gross_cents = int(payment.amount * 100)
    fee_cents, net_cents = FeeCalculator.calculate_fee(payment.method, gross_cents)
    
    transaction = Transaction(
        id=asaas_response["id"], # Usa o ID do Asaas como nosso ID principal
        user_id=user_id,
        type="payment",
        method=payment.method,
        gross_amount=gross_cents,
        fee_amount=fee_cents,
        net_amount=net_cents,
        status="pending",
        description=payment.description,
        external_id=asaas_response["id"]
    )
    
    await db.transactions.insert_one(transaction.model_dump())
    
    # 5. Se for PIX, pega o QR Code
    response_data = transaction.model_dump()
    if payment.method == "pix":
        qr_data = await AsaasService.get_pix_qrcode(asaas_response["id"])
        response_data["qr_code"] = qr_data.get("encodedImage")
        response_data["copy_paste"] = qr_data.get("payload")
        
    return TransactionResponse(**response_data)

@v1_router.get("/payments", response_model=List[TransactionResponse])
async def list_payments(credentials: HTTPAuthorizationCredentials = Depends(security)):
    current_user = await get_current_user(credentials)
    transactions = await db.transactions.find(
        {"user_id": current_user['user_id'], "type": "payment"}
    ).sort("created_at", -1).to_list(50)
    return [TransactionResponse(**txn) for txn in transactions]

# ==================== WEBHOOK ====================

@api_router.post("/webhook/asaas")
async def asaas_webhook(request: Request):
    payload = await request.json()
    event = payload.get("event")
    payment = payload.get("payment", {})
    
    if event in ["PAYMENT_RECEIVED", "PAYMENT_CONFIRMED"]:
        txn_id = payment.get("id")
        
        # Busca transação
        transaction = await db.transactions.find_one({"id": txn_id})
        
        if transaction and transaction["status"] != "completed":
            # Atualiza status e saldo
            await db.transactions.update_one(
                {"id": txn_id}, 
                {"$set": {"status": "completed", "updated_at": datetime.now(timezone.utc)}}
            )
            
            await db.users.update_one(
                {"id": transaction["user_id"]},
                {"$inc": {"available_balance": transaction["net_amount"]}}
            )
            print(f"💰 Pagamento {txn_id} confirmado!")
            
    return {"received": True}

# ==================== DASHBOARD ====================

@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def dashboard_stats(credentials: HTTPAuthorizationCredentials = Depends(security)):
    current_user = await get_current_user(credentials)
    user_id = current_user['user_id']
    
    user_doc = await db.users.find_one({"id": user_id})
    total_txns = await db.transactions.count_documents({"user_id": user_id, "type": "payment"})
    
    pipeline = [
        {"$match": {"user_id": user_id, "type": "payment", "status": "completed"}},
        {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}
    ]
    revenue_res = await db.transactions.aggregate(pipeline).to_list(1)
    revenue = revenue_res[0]['total'] if revenue_res else 0
    
    return DashboardStats(
        available_balance=user_doc.get('available_balance', 0) / 100,
        pending_balance=user_doc.get('pending_balance', 0) / 100,
        total_revenue=revenue / 100,
        total_transactions=total_txns,
        total_payouts=0,
        pending_transactions=0
    )

app.include_router(api_router)
app.include_router(v1_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)