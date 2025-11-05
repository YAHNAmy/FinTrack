from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.auth.auth import get_current_user
from app.models.user import User

router = APIRouter()

@router.get("/")
async def get_items(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return {"message": "categories.py CRUD operations - TODO: implement"}

@router.post("/")
async def create_item(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return {"message": "Create operation - TODO: implement"}
