from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class GoalBase(BaseModel):
    name: str
    target_amount: float
    deadline: Optional[datetime] = None

class GoalCreate(GoalBase):
    pass

class GoalResponse(GoalBase):
    id: int
    user_id: int
    current_amount: float
    is_completed: bool
    created_at: datetime

    class Config:
        from_attributes = True
