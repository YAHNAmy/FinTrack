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
        "message": "Welcome to FinTrack API!",
        "timestamp": datetime.now().isoformat(),
        "docs": "/docs"
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/users")
async def get_users():
    return {"users": ["test_user_1", "test_user_2"]}

@app.get("/transactions")
async def get_transactions():
    return {
        "transactions": [
            {"id": 1, "amount": 100, "type": "income", "description": "Salary"},
            {"id": 2, "amount": 50, "type": "expense", "description": "Groceries"}
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
