# 🏦 DOXPAY - Gateway de Pagamentos

Sistema de pagamentos digitais integrado com Asaas (Pix e Boleto), desenvolvido com Python (FastAPI) e React.

## 🚀 Como rodar em uma nova máquina

### 1. Pré-requisitos
* Python 3.10+
* Node.js 18+
* MongoDB instalado e rodando (na porta 27017)

### 2. Configurando o Backend (Python)
1.  Entre na pasta raiz.
2.  Crie o ambiente virtual:
    ```bash
    python -m venv venv
    ```
3.  Ative o ambiente:
    * Windows: `.\venv\Scripts\activate`
    * Mac/Linux: `source venv/bin/activate`
4.  Instale as dependências:
    ```bash
    pip install -r backend/requirements.txt
    ```
5.  **Crie o arquivo `.env`** dentro da pasta `backend/` com suas chaves:
    ```env
    MONGO_URL="mongodb://localhost:27017"
    DB_NAME="doxpay_db"
    JWT_SECRET_KEY="sua_chave_secreta"
    ASAAS_API_URL="[https://sandbox.asaas.com/api/v3](https://sandbox.asaas.com/api/v3)"
    ASAAS_API_KEY="SUA_CHAVE_DO_ASAAS_AQUI"
    ```
6.  Rode o servidor:
    ```bash
    uvicorn backend.main:app --reload
    ```

### 3. Configurando o Frontend (React)
1.  Abra um novo terminal e entre na pasta frontend:
    ```bash
    cd frontend
    ```
2.  Instale as dependências:
    ```bash
    npm install
    ```
3.  **Crie o arquivo `.env`** dentro da pasta `frontend/`:
    ```env
    VITE_API_URL="[http://127.0.0.1:8000](http://127.0.0.1:8000)"
    ```
4.  Rode o site:
    ```bash
    npm run dev
    ```

### 🔗 Acessos
* Frontend: http://localhost:5173
* Documentação API (Swagger): http://localhost:8000/docs