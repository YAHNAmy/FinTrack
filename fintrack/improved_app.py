from fastapi import FastAPI, Request, Form, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from sqlalchemy.sql import func
from datetime import datetime
import uvicorn
import os
import hashlib
import secrets

# Простая хеш-функция для паролей
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./fintrack_final.db"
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
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    amount = Column(Float)
    type = Column(String)
    description = Column(String)
    category = Column(String)
    date = Column(DateTime(timezone=True), server_default=func.now())
    user_id = Column(Integer)

class BalanceReset(Base):
    __tablename__ = "balance_resets"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer)
    reset_time = Column(DateTime(timezone=True), server_default=func.now())
    reset_type = Column(String)  # 'soft' или 'hard'

# Create tables
Base.metadata.create_all(bind=engine)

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

# Session management
active_sessions = {}

def get_current_user(request: Request, db: Session):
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
    
    # Get user's transactions
    transactions = db.query(Transaction).filter(Transaction.user_id == user.id).order_by(Transaction.date.desc()).limit(10).all()
    
    # Calculate analytics
    all_transactions = db.query(Transaction).filter(Transaction.user_id == user.id).all()
    total_income = sum(t.amount for t in all_transactions if t.type == "income")
    total_expenses = sum(t.amount for t in all_transactions if t.type == "expense")
    balance = total_income - total_expenses
    
    # Get last balance reset
    last_reset = db.query(BalanceReset).filter(
        BalanceReset.user_id == user.id
    ).order_by(BalanceReset.reset_time.desc()).first()
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "user": user,
        "transactions": transactions,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "balance": balance,
        "transaction_count": len(all_transactions),
        "last_reset": last_reset
    })

@app.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/register")
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register")
async def register(
    request: Request,
    email: str = Form(...),
    full_name: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    # Check if user exists
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Email уже зарегистрирован"
        })
    
    # Create user
    hashed_password = hash_password(password)
    user = User(
        email=email,
        full_name=full_name,
        hashed_password=hashed_password
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Create session
    session_token = secrets.token_urlsafe(32)
    active_sessions[session_token] = user.id
    
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(key="session_token", value=session_token, httponly=True)
    return response

@app.post("/login")
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == email).first()
    if not user or user.hashed_password != hash_password(password):
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Неверный email или пароль"
        })
    
    # Create session
    session_token = secrets.token_urlsafe(32)
    active_sessions[session_token] = user.id
    
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(key="session_token", value=session_token, httponly=True)
    return response

@app.post("/logout")
async def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(key="session_token")
    return response

@app.post("/add_transaction")
async def add_transaction(
    request: Request,
    amount: float = Form(...),
    type: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login")
    
    transaction = Transaction(
        amount=amount,
        type=type,
        description=description,
        category=category,
        user_id=user.id
    )
    db.add(transaction)
    db.commit()
    
    return RedirectResponse("/", status_code=303)

@app.post("/quick_income_1000")
async def quick_income_1000(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login")
    
    transaction = Transaction(
        amount=1000,
        type="income",
        description="Быстрый доход",
        category="Бонус",
        user_id=user.id
    )
    db.add(transaction)
    db.commit()
    return RedirectResponse("/", status_code=303)

@app.post("/quick_expense_500")
async def quick_expense_500(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login")
    
    transaction = Transaction(
        amount=500,
        type="expense",
        description="Продукты",
        category="Еда",
        user_id=user.id
    )
    db.add(transaction)
    db.commit()
    return RedirectResponse("/", status_code=303)

@app.post("/soft_reset_balance")
async def soft_reset_balance(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login")
    
    # Записываем факт сброса баланса
    reset_record = BalanceReset(
        user_id=user.id,
        reset_type="soft"
    )
    db.add(reset_record)
    db.commit()
    
    return RedirectResponse("/", status_code=303)

@app.post("/hard_reset_balance")
async def hard_reset_balance(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login")
    
    # Удаляем все транзакции пользователя
    db.query(Transaction).filter(Transaction.user_id == user.id).delete()
    
    # Записываем факт полного сброса
    reset_record = BalanceReset(
        user_id=user.id,
        reset_type="hard"
    )
    db.add(reset_record)
    db.commit()
    
    return RedirectResponse("/", status_code=303)

# Initialize with test data
def init_db():
    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            # Create admin user
            admin = User(
                email="admin@fintrack.ru",
                full_name="Администратор",
                hashed_password=hash_password("admin123")
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)
            
            # Add test transactions
            test_transactions = [
                Transaction(amount=50000, type="income", description="Зарплата", category="Зарплата", user_id=admin.id),
                Transaction(amount=1500, type="expense", description="Продукты", category="Еда", user_id=admin.id),
                Transaction(amount=500, type="expense", description="Такси", category="Транспорт", user_id=admin.id),
                Transaction(amount=2000, type="expense", description="Одежда", category="Покупки", user_id=admin.id),
            ]
            db.add_all(test_transactions)
            db.commit()
            print("✓ Тестовые данные созданы")
    except Exception as e:
        print(f"Ошибка инициализации: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
    print("🚀 FinTrack запущен на http://127.0.0.1:8000")
    print("📊 Откройте: http://127.0.0.1:8000")
    print("🔐 Логин: admin@fintrack.ru / Пароль: admin123")
    uvicorn.run(app, host="127.0.0.1", port=8000)
