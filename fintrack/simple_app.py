from fastapi import FastAPI, Request, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
import uvicorn
import os

app = FastAPI(title="FinTrack", version="1.0.0")

# Create directories
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Simple in-memory storage
users = {"admin@fintrack.ru": {"password": "admin123", "name": "Администратор"}}
sessions = {}
transactions = []

@app.get("/")
async def root(request: Request):
    session_token = request.cookies.get("session_token")
    if not session_token or session_token not in sessions:
        return RedirectResponse("/login")
    
    user_email = sessions[session_token]
    user_data = {
        "email": user_email,
        "name": users[user_email]["name"]
    }
    
    return templates.TemplateResponse("simple_index.html", {
        "request": request,
        "user": user_data,
        "transactions": transactions[-10:][::-1]  # last 10 transactions
    })

@app.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("simple_login.html", {"request": request})

@app.post("/login")
async def login(email: str = Form(...), password: str = Form(...)):
    if email in users and users[email]["password"] == password:
        import secrets
        session_token = secrets.token_urlsafe(32)
        sessions[session_token] = email
        
        response = RedirectResponse("/", status_code=303)
        response.set_cookie(key="session_token", value=session_token, httponly=True)
        return response
    else:
        return RedirectResponse("/login?error=1", status_code=303)

@app.post("/logout")
async def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(key="session_token")
    return response

@app.post("/add_transaction")
async def add_transaction(
    amount: float = Form(...),
    type: str = Form(...),
    description: str = Form(...),
    category: str = Form(...)
):
    transactions.append({
        "amount": amount,
        "type": type,
        "description": description,
        "category": category
    })
    return RedirectResponse("/", status_code=303)

if __name__ == "__main__":
    print("🚀 Простой FinTrack запущен на http://127.0.0.1:8000")
    print("📊 Откройте: http://127.0.0.1:8000")
    print("🔐 Логин: admin@fintrack.ru / Пароль: admin123")
    uvicorn.run(app, host="127.0.0.1", port=8000)
