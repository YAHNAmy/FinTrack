from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from app.database.database import Base

class Report(Base):
    __tablename__ = \"reports\"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    report_type = Column(String, nullable=False)  # monthly, yearly, custom
    data = Column(Text)  # JSON данные отчета
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user_id = Column(Integer)

    def __repr__(self):
        return f\"<Report(id={self.id}, name={self.name}, type={self.report_type})>\"
