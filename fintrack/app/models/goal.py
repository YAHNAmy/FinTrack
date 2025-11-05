from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.database import Base

class Goal(Base):
    __tablename__ = \"goals\"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    target_amount = Column(Float, nullable=False)
    current_amount = Column(Float, default=0.0)
    deadline = Column(DateTime(timezone=True))
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user_id = Column(Integer, ForeignKey(\"users.id\"))
    
    # Relationships
    user = relationship(\"User\", back_populates=\"goals\")

    def __repr__(self):
        return f\"<Goal(id={self.id}, name={self.name}, target={self.target_amount})>\"
