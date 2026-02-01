import os
import httpx
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()  

ASAAS_URL = os.environ.get("ASAAS_API_URL", "https://sandbox.asaas.com/api/v3")
ASAAS_TOKEN = os.environ.get("ASAAS_API_KEY")

class FeeCalculator:
    FEES = {
        "pix": {"fixed": 30, "percent": Decimal("0.01")},
        "boleto": {"fixed": 350, "percent": Decimal("0.00")},
        "credit_card": {"fixed": 40, "percent": Decimal("0.0359")}
    }
    PAYOUT_FEE = 500

    @staticmethod
    def calculate_fee(method: str, gross_amount_cents: int) -> tuple[int, int]:
        method_key = "credit_card" if method == "credit_card" else method
        config = FeeCalculator.FEES.get(method_key, {"fixed": 0, "percent": Decimal("0")})
        
        variable = Decimal(gross_amount_cents) * config["percent"]
        total_fee = int(variable.to_integral_value(rounding=ROUND_HALF_UP)) + config["fixed"]
        net_amount = gross_amount_cents - total_fee
        return total_fee, max(0, net_amount)

class AsaasService:
    headers = {
        "access_token": ASAAS_TOKEN,
        "Content-Type": "application/json"
    }

    @staticmethod
    async def create_customer(name: str, email: str, cpf_cnpj: str):
        async with httpx.AsyncClient() as client:
            # Tenta achar cliente existente
            response = await client.get(
                f"{ASAAS_URL}/customers?email={email}", 
                headers=AsaasService.headers
            )
            data = response.json()
            if data.get("data"):
                return data["data"][0]["id"]
            
            # Cria novo
            payload = {"name": name, "email": email, "cpfCnpj": cpf_cnpj}
            response = await client.post(
                f"{ASAAS_URL}/customers", 
                json=payload, 
                headers=AsaasService.headers
            )
            
            # --- CÓDIGO NOVO DE DEBUG AQUI ---
            resposta_asaas = response.json()
            print(f"\n📢 RESPOSTA DO ASAAS (Criação Cliente): {resposta_asaas}\n")
            # ---------------------------------

            return resposta_asaas.get("id")

    @staticmethod
    async def create_charge(customer_id: str, billing_type: str, value_float: float, description: str, external_id: str):
        asaas_type = billing_type.upper()
        if asaas_type == "CREDIT_CARD": asaas_type = "CREDIT_CARD" 

        payload = {
            "customer": customer_id,
            "billingType": asaas_type,
            "value": value_float,
            "dueDate": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
            "description": description,
            "externalReference": external_id,
            "postalService": False
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{ASAAS_URL}/payments", 
                json=payload, 
                headers=AsaasService.headers
            )
            return response.json()

    @staticmethod
    async def get_pix_qrcode(payment_id: str):
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{ASAAS_URL}/payments/{payment_id}/pixQrCode", 
                headers=AsaasService.headers
            )
            return response.json()