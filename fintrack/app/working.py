from fastapi import FastAPI
from datetime import datetime

app = FastAPI(
    title="FinTrack API",
    description="Personal Finance Management System", 
    version="1.0.0"
)

@app.get("/")
async def root():
    return {
        "message": "🎉 FinTrack API is working!",
        "timestamp": datetime.now().isoformat(),
        "endpoints": [
            "/docs - API documentation",
            "/health - Health check",
            "/users - User management", 
            "/transactions - Financial transactions"
        ]
    }

@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/users")
async def get_users():
    return {
        "users": [
            {"id": 1, "name": "John Doe", "email": "john@example.com"},
            {"id": 2, "name": "Jane Smith", "email": "jane@example.com"}
        ]
    }

@app.get("/transactions")
async def get_transactions():
    return {
        "transactions": [
            {"id": 1, "amount": 1000, "type": "income", "description": "Salary"},
            {"id": 2, "amount": 50, "type": "expense", "description": "Groceries"},
            {"id": 3, "amount": 30, "type": "expense", "description": "Transport"}
        ]
    }

@app.post("/transactions")
async def create_transaction(transaction: dict):
    return {"message": "Transaction created", "transaction": transaction}
