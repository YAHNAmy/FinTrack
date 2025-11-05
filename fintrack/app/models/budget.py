from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.database import Base

class Budget(Base):
    __tablename__ = \"budgets\"

    id = Column(Integer, primary_key=True, index=True)
    amount = Column(Float, nullable=False)
    month = Column(Integer, nullable=False)  # 1-12
    year = Column(Integer, nullable=False)
    spent = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user_id = Column(Integer, ForeignKey(\"users.id\"))
    category_id = Column(Integer, ForeignKey(\"categories.id\"))
    
    # Relationships
    user = relationship(\"User\", back_populates=\"budgets\")
    category = relationship(\"Category\", back_populates=\"budgets\")

    def __repr__(self):
        return f\"<Budget(id={self.id}, amount={self.amount}, month={self.month})>\"
