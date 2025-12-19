"""
Chat Message Model - Stores conversation history between user and AI agent
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from config.database import Base


class MessageRole(str, enum.Enum):
    """Message role enum"""
    USER = "user"
    BOT = "bot"
    SYSTEM = "system"


class ChatMessage(Base):
    """
    Chat message model for storing conversation history.

    Each message belongs to a project and has a role (user/bot).
    Messages are stored chronologically to reconstruct conversations.
    """
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    role = Column(SQLEnum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    project = relationship("Project", back_populates="chat_messages")
    user = relationship("User", back_populates="chat_messages")

    def __repr__(self):
        return f"<ChatMessage(id={self.id}, project_id={self.project_id}, role={self.role})>"
