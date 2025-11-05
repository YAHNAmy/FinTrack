from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class BudgetBase(BaseModel):
    amount: float
    month: int
    year: int
    category_id: int

class BudgetCreate(BudgetBase):
    pass

class BudgetResponse(BudgetBase):
    id: int
    user_id: int
    spent: float
    created_at: datetime

    class Config:
        from_attributes = True
