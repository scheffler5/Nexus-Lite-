from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from ..engines.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True)  # e.g., "gabriel"
    email = Column(String, nullable=True)
    full_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    habits = relationship("UserHabit", back_populates="user")

class UserHabit(Base):
    """
    Stores statistical preferences.
    Example: 
    - action_type: "generate_report"
    - preference_key: "format"
    - preference_value: "pdf"
    - frequency: 50
    """
    __tablename__ = "user_habits"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"))
    
    action_type = Column(String)     # Context: "report", "deploy", "code_style"
    preference_key = Column(String)  # Key: "format", "env", "language"
    preference_value = Column(String)# Value: "pdf", "staging", "python"
    frequency = Column(Integer, default=1)
    last_used = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="habits")
