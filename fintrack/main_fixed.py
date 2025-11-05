from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from sqlalchemy.sql import func
from datetime import datetime
import uvicorn
import os
import hashlib
import secrets

# Простая система аутентификации через куки
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./fintrack_fixed.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    full_name = Column(String)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    amount = Column(Float)
    type = Column(String)  # 'income' or 'expense'
    description = Column(String)
    date = Column(DateTime(timezone=True), server_default=func.now())
    category = Column(String, default="Другое")
    user_id = Column(Integer, ForeignKey("users.id"))

# Create tables
Base.metadata.create_all(bind=engine)

# FastAPI app
app = FastAPI(title="FinTrack", version="1.0.0")

# Create directories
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

# Session management (in-memory для простоты)
active_sessions = {}

def get_current_user(request: Request, db: Session = Depends(get_db)):
    session_token = request.cookies.get("session_token")
    if not session_token or session_token not in active_sessions:
        return None
    
    user_id = active_sessions[session_token]
    user = db.query(User).filter(User.id == user_id).first()
    return user

# Routes
@app.get("/")
async def root(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login")
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "user": user
    })

@app.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/register")
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/api/register")
async def register(request: Request, db: Session = Depends(get_db)):
    form_data = await request.form()
    email = form_data.get("email")
    full_name = form_data.get("full_name")
    password = form_data.get("password")
    
    if not email or not full_name or not password:
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Все поля обязательны"
        })
    
    # Check if user exists
    db_user = db.query(User).filter(User.email == email).first()
    if db_user:
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Email уже зарегистрирован"
        })
    
    # Create user
    hashed_password = hash_password(password)
    db_user = User(
        email=email,
        full_name=full_name,
        hashed_password=hashed_password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # Create session
    session_token = secrets.token_urlsafe(32)
    active_sessions[session_token] = db_user.id
    
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(key="session_token", value=session_token, httponly=True, max_age=3600)
    return response

@app.post("/api/login")
async def login(request: Request, db: Session = Depends(get_db)):
    form_data = await request.form()
    email = form_data.get("email")
    password = form_data.get("password")
    
    if not email or not password:
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Email и пароль обязательны"
        })
    
    db_user = db.query(User).filter(User.email == email).first()
    if not db_user or not verify_password(password, db_user.hashed_password):
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Неверный email или пароль"
        })
    
    # Create session
    session_token = secrets.token_urlsafe(32)
    active_sessions[session_token] = db_user.id
    
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(key="session_token", value=session_token, httponly=True, max_age=3600)
    return response

@app.post("/api/logout")
async def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(key="session_token")
    return response

# API Routes (for AJAX calls)
@app.get("/api/me")
async def api_get_current_user(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name
    }

@app.post("/api/transactions")
async def api_create_transaction(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    data = await request.json()
    transaction = Transaction(
        amount=float(data.get("amount")),
        type=data.get("type"),
        description=data.get("description"),
        category=data.get("category", "Другое"),
        user_id=user.id
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return {"status": "success"}

@app.get("/api/transactions")
async def api_get_transactions(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    transactions = db.query(Transaction).filter(Transaction.user_id == user.id).order_by(Transaction.date.desc()).all()
    return [
        {
            "id": t.id,
            "amount": t.amount,
            "type": t.type,
            "description": t.description,
            "date": t.date.isoformat() if t.date else datetime.now().isoformat(),
            "category": t.category
        }
        for t in transactions
    ]

@app.get("/api/analytics")
async def api_get_analytics(
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    transactions = db.query(Transaction).filter(Transaction.user_id == user.id).all()
    total_income = sum(t.amount for t in transactions if t.type == "income")
    total_expenses = sum(t.amount for t in transactions if t.type == "expense")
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
        # Create default user
        if db.query(User).count() == 0:
            hashed_password = hash_password("admin123")
            admin_user = User(
                email="admin@fintrack.ru",
                full_name="Администратор",
                hashed_password=hashed_password
            )
            db.add(admin_user)
            db.commit()
            print("✓ Администратор создан (admin@fintrack.ru / admin123)")
        
        # Add some test transactions
        if db.query(Transaction).count() == 0:
            admin = db.query(User).filter(User.email == "admin@fintrack.ru").first()
            if admin:
                test_transactions = [
                    Transaction(amount=50000, type="income", description="Зарплата", category="Зарплата", user_id=admin.id),
                    Transaction(amount=1500, type="expense", description="Продукты", category="Еда", user_id=admin.id),
                    Transaction(amount=500, type="expense", description="Такси", category="Транспорт", user_id=admin.id),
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
    print("🚀 FinTrack с авторизацией запущен на http://127.0.0.1:8000")
    print("📊 Откройте в браузере: http://127.0.0.1:8000")
    print("🔐 Логин: admin@fintrack.ru / Пароль: admin123")
    uvicorn.run(app, host="127.0.0.1", port=8000)
