from sqlalchemy import Column, String, Boolean, DateTime
from datetime import datetime
from ..database import Base

class APIKey(Base):
    __tablename__ = "security_api_keys"

    # Client ID (Public, e.g., "HR_SYSTEM")
    client_name = Column(String, primary_key=True, index=True)
    
    # Hashed Key (Private, SHA-256)
    key_hash = Column(String, nullable=False, index=True)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Permissions (Scope)
    # e.g., "read_only", "full_access", "vision_only"
    permissions = Column(String, default="read_only")

    def __repr__(self):
        return f"<APIKey(client={self.client_name}, active={self.is_active})>"
