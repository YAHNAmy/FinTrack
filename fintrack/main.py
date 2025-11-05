from fastapi import FastAPI, Depends, HTTPException, Request, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Enum, ForeignKey
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from sqlalchemy.sql import func
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
import enum
import uvicorn
import os

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./fintrack.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Enums
class TransactionType(enum.Enum):
    INCOME = "income"
    EXPENSE = "expense"

# Models
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    full_name = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    color = Column(String, default="#3B82F6")

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    amount = Column(Float)
    type = Column(Enum(TransactionType))
    description = Column(String)
    date = Column(DateTime(timezone=True), server_default=func.now())
    category_id = Column(Integer, ForeignKey("categories.id"))

# Create tables
Base.metadata.create_all(bind=engine)

# FastAPI app
app = FastAPI(title="FinTrack", version="1.0.0")

# Create directories for static files
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Schemas
class UserCreate(BaseModel):
    email: str
    full_name: str

class TransactionCreate(BaseModel):
    amount: float
    type: str
    description: str
    category_id: int = 1

# API Routes
@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/health")
async def health():
    return {"status": "healthy"}

@app.post("/api/users")
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = User(email=user.email, full_name=user.full_name)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.get("/api/users")
async def get_users(db: Session = Depends(get_db)):
    return db.query(User).all()

@app.post("/api/transactions")
async def create_transaction(transaction: TransactionCreate, db: Session = Depends(get_db)):
    db_transaction = Transaction(
        amount=transaction.amount,
        type=TransactionType(transaction.type),
        description=transaction.description,
        category_id=transaction.category_id
    )
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction

@app.get("/api/transactions")
async def get_transactions(db: Session = Depends(get_db)):
    transactions = db.query(Transaction).all()
    result = []
    for t in transactions:
        category = db.query(Category).filter(Category.id == t.category_id).first()
        result.append({
            "id": t.id,
            "amount": t.amount,
            "type": t.type.value,
            "description": t.description,
            "date": t.date.isoformat() if t.date else datetime.now().isoformat(),
            "category": category.name if category else "Other"
        })
    return result

@app.get("/api/analytics")
async def get_analytics(db: Session = Depends(get_db)):
    transactions = db.query(Transaction).all()
    total_income = sum(t.amount for t in transactions if t.type == TransactionType.INCOME)
    total_expenses = sum(t.amount for t in transactions if t.type == TransactionType.EXPENSE)
    balance = total_income - total_expenses
    
    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "balance": balance,
        "transaction_count": len(transactions)
    }

# Initialize database with default data
def init_db():
    db = SessionLocal()
    try:
        if db.query(Category).count() == 0:
            categories = [
                Category(name="Еда", color="#EF4444"),
                Category(name="Транспорт", color="#3B82F6"),
                Category(name="Развлечения", color="#10B981"),
                Category(name="Покупки", color="#F59E0B"),
                Category(name="Зарплата", color="#8B5CF6"),
                Category(name="Другое", color="#6B7280")
            ]
            db.add_all(categories)
            db.commit()
            print("✓ Категории созданы")
        
        # Добавляем тестовые данные
        if db.query(Transaction).count() == 0:
            test_transactions = [
                Transaction(amount=50000, type=TransactionType.INCOME, description="Зарплата", category_id=5),
                Transaction(amount=1500, type=TransactionType.EXPENSE, description="Продукты", category_id=1),
                Transaction(amount=500, type=TransactionType.EXPENSE, description="Такси", category_id=2),
                Transaction(amount=2000, type=TransactionType.EXPENSE, description="Одежда", category_id=4),
            ]
            db.add_all(test_transactions)
            db.commit()
            print("✓ Тестовые данные добавлены")
    except Exception as e:
        print(f"Ошибка инициализации БД: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
    print("🚀 FinTrack запущен на http://127.0.0.1:8000")
    print("📊 Откройте в браузере: http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)
