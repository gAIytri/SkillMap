"""
Chat Message Repository - Data access layer for chat messages
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from models.chat_message import ChatMessage, MessageRole
import logging

logger = logging.getLogger(__name__)


class ChatRepository:
    """Repository for chat message operations"""

    def __init__(self, db: Session):
        self.db = db

    async def create_message(
        self,
        project_id: int,
        user_id: int,
        role: MessageRole,
        content: str
    ) -> ChatMessage:
        """
        Create a new chat message

        Args:
            project_id: Project ID
            user_id: User ID
            role: Message role (user/bot/system)
            content: Message content

        Returns:
            Created ChatMessage object
        """
        try:
            message = ChatMessage(
                project_id=project_id,
                user_id=user_id,
                role=role,
                content=content
            )
            self.db.add(message)
            self.db.commit()
            self.db.refresh(message)
            logger.info(f"Created chat message: project_id={project_id}, role={role}")
            return message
        except Exception as e:
            logger.error(f"Failed to create chat message: {e}")
            self.db.rollback()
            raise

    async def get_project_messages(
        self,
        project_id: int,
        limit: Optional[int] = 100
    ) -> List[ChatMessage]:
        """
        Get chat messages for a project

        Args:
            project_id: Project ID
            limit: Maximum number of messages to return (default 100)

        Returns:
            List of ChatMessage objects, ordered by creation time
        """
        try:
            query = self.db.query(ChatMessage).filter(
                ChatMessage.project_id == project_id
            ).order_by(ChatMessage.created_at)

            if limit:
                query = query.limit(limit)

            messages = query.all()
            logger.info(f"Retrieved {len(messages)} messages for project {project_id}")
            return messages
        except Exception as e:
            logger.error(f"Failed to retrieve chat messages: {e}")
            raise

    async def get_recent_messages(
        self,
        project_id: int,
        count: int = 10
    ) -> List[ChatMessage]:
        """
        Get most recent messages for a project

        Args:
            project_id: Project ID
            count: Number of recent messages to return (default 10)

        Returns:
            List of ChatMessage objects, ordered by creation time (newest first)
        """
        try:
            messages = self.db.query(ChatMessage).filter(
                ChatMessage.project_id == project_id
            ).order_by(desc(ChatMessage.created_at)).limit(count).all()

            # Reverse to get chronological order
            messages.reverse()
            logger.info(f"Retrieved {len(messages)} recent messages for project {project_id}")
            return messages
        except Exception as e:
            logger.error(f"Failed to retrieve recent messages: {e}")
            raise

    async def delete_project_messages(self, project_id: int) -> int:
        """
        Delete all messages for a project

        Args:
            project_id: Project ID

        Returns:
            Number of messages deleted
        """
        try:
            count = self.db.query(ChatMessage).filter(
                ChatMessage.project_id == project_id
            ).delete()
            self.db.commit()
            logger.info(f"Deleted {count} messages for project {project_id}")
            return count
        except Exception as e:
            logger.error(f"Failed to delete chat messages: {e}")
            self.db.rollback()
            raise

    async def delete_old_messages(self, project_id: int, keep_count: int = 50) -> int:
        """
        Delete old messages, keeping only the most recent ones

        Args:
            project_id: Project ID
            keep_count: Number of recent messages to keep (default 50)

        Returns:
            Number of messages deleted
        """
        try:
            # Get IDs of messages to keep
            messages_to_keep = self.db.query(ChatMessage.id).filter(
                ChatMessage.project_id == project_id
            ).order_by(desc(ChatMessage.created_at)).limit(keep_count).all()

            keep_ids = [msg.id for msg in messages_to_keep]

            # Delete messages not in keep list
            if keep_ids:
                count = self.db.query(ChatMessage).filter(
                    ChatMessage.project_id == project_id,
                    ChatMessage.id.notin_(keep_ids)
                ).delete(synchronize_session=False)
            else:
                # If no messages to keep, delete all
                count = self.db.query(ChatMessage).filter(
                    ChatMessage.project_id == project_id
                ).delete()

            self.db.commit()
            logger.info(f"Deleted {count} old messages for project {project_id}")
            return count
        except Exception as e:
            logger.error(f"Failed to delete old messages: {e}")
            self.db.rollback()
            raise
