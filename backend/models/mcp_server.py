import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, JSON, DateTime
from pydantic import BaseModel, ConfigDict
from core.database import Base


class MCPServerConfigORM(Base):
    __tablename__ = "mcp_server_configs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(50), unique=True, nullable=False)
    display_name = Column(String(100))
    server_type = Column(String(30))
    is_enabled = Column(Boolean, default=False)
    connection_params = Column(JSON, default=dict)
    capabilities = Column(JSON, default=list)
    health_status = Column(String(20), default="stopped")
    last_health_check = Column(DateTime, nullable=True)
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class MCPServerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    display_name: str
    server_type: str
    is_enabled: bool
    capabilities: list
    health_status: str
    error_message: str | None
