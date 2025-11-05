from fastapi import FastAPI, Request, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
import uvicorn
import os

app = FastAPI()

os.makedirs("templates", exist_ok=True)
templates = Jinja2Templates(directory="templates")

# Простое хранилище
users = {"admin@fintrack.ru": "admin123"}
sessions = {}
transactions = []

@app.get("/")
def home(request: Request):
    token = request.cookies.get("token")
    if token not in sessions:
        return RedirectResponse("/login")
    
    user_email = sessions[token]
    user_transactions = [t for t in transactions if t["user"] == user_email]
    
    # Статистика
    income = sum(t["amount"] for t in user_transactions if t["type"] == "income")
    expense = sum(t["amount"] for t in user_transactions if t["type"] == "expense")
    balance = income - expense
    
    return templates.TemplateResponse("home.html", {
        "request": request,
        "transactions": user_transactions[-10:][::-1],
        "income": income,
        "expense": expense,
        "balance": balance
    })

@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
def login(email: str = Form(...), password: str = Form(...)):
    if email in users and users[email] == password:
        import secrets
        token = secrets.token_hex(16)
        sessions[token] = email
        response = RedirectResponse("/", status_code=303)
        response.set_cookie(key="token", value=token)
        return response
    return RedirectResponse("/login")

@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register")
def register(email: str = Form(...), password: str = Form(...), name: str = Form(...)):
    users[email] = password
    import secrets
    token = secrets.token_hex(16)
    sessions[token] = email
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(key="token", value=token)
    return response

@app.post("/add")
def add_transaction(
    request: Request,
    amount: float = Form(...),
    type: str = Form(...),
    description: str = Form(...),
    category: str = Form(...)
):
    token = request.cookies.get("token")
    if token not in sessions:
        return RedirectResponse("/login")
    
    transactions.append({
        "amount": amount,
        "type": type,
        "description": description,
        "category": category,
        "user": sessions[token]
    })
    return RedirectResponse("/")

@app.post("/quick_income")
def quick_income(request: Request):
    token = request.cookies.get("token")
    if token not in sessions:
        return RedirectResponse("/login")
    
    transactions.append({
        "amount": 1000,
        "type": "income",
        "description": "Быстрый доход",
        "category": "Бонус",
        "user": sessions[token]
    })
    return RedirectResponse("/")

@app.post("/quick_expense")
def quick_expense(request: Request):
    token = request.cookies.get("token")
    if token not in sessions:
        return RedirectResponse("/login")
    
    transactions.append({
        "amount": 500,
        "type": "expense",
        "description": "Быстрый расход",
        "category": "Покупки",
        "user": sessions[token]
    })
    return RedirectResponse("/")

if __name__ == "__main__":
    print("🚀 FinTrack запущен на http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)
