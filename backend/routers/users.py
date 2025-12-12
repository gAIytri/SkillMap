"""
Users API Router
Handles user profile and account management
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional
import logging

from config.database import get_db
from models.user import User
from middleware.auth_middleware import get_current_user, get_current_verified_user
from repositories.factory import RepositoryFactory

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/users", tags=["users"])


# Response schemas
class UserProfile(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    profile_picture_url: Optional[str]
    credits: float
    base_resume_id: Optional[int] = None  # ID of user's base resume
    email_verified: bool = False  # CRITICAL: Email verification status
    created_at: str
    last_login: Optional[str]
    google_id: Optional[str]

    class Config:
        from_attributes = True


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = None
    profile_picture_url: Optional[str] = None


@router.get("/me", response_model=UserProfile)
async def get_current_user_profile(
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's profile information

    Returns:
        UserProfile with all user details
    """
    try:
        # Get fresh user data from repository
        user_repo = RepositoryFactory.get_user_repository(db)
        fresh_user = await user_repo.get_by_id(current_user.id)

        if not fresh_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Explicitly access base_resume to ensure relationship is loaded
        _ = fresh_user.base_resume

        return UserProfile(
            id=fresh_user.id,
            email=fresh_user.email,
            full_name=fresh_user.full_name,
            profile_picture_url=fresh_user.profile_picture_url,
            credits=fresh_user.credits,
            base_resume_id=fresh_user.base_resume_id,  # Use the property from User model
            email_verified=fresh_user.email_verified,  # CRITICAL: Include verification status
            created_at=fresh_user.created_at.isoformat() if fresh_user.created_at else "",
            last_login=fresh_user.last_login.isoformat() if fresh_user.last_login else None,
            google_id=fresh_user.google_id
        )
    except Exception as e:
        logger.error(f"Failed to get user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user profile"
        )


@router.put("/me", response_model=UserProfile)
async def update_user_profile(
    update_request: UpdateProfileRequest,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """
    Update current user's profile information

    Args:
        update_request: Fields to update

    Returns:
        Updated UserProfile
    """
    try:
        # Build update dictionary with only provided fields
        user_repo = RepositoryFactory.get_user_repository(db)
        updates = {}

        if update_request.full_name is not None:
            updates["full_name"] = update_request.full_name

        if update_request.profile_picture_url is not None:
            updates["profile_picture_url"] = update_request.profile_picture_url

        # Update user using repository
        updated_user = await user_repo.update(current_user.id, updates)

        logger.info(f"✓ User {updated_user.id} profile updated")

        return UserProfile(
            id=updated_user.id,
            email=updated_user.email,
            full_name=updated_user.full_name,
            profile_picture_url=updated_user.profile_picture_url,
            credits=updated_user.credits,
            base_resume_id=updated_user.base_resume_id,  # Use the property from User model
            email_verified=updated_user.email_verified,  # CRITICAL: Include verification status
            created_at=updated_user.created_at.isoformat() if updated_user.created_at else "",
            last_login=updated_user.last_login.isoformat() if updated_user.last_login else None,
            google_id=updated_user.google_id
        )
    except Exception as e:
        logger.error(f"Failed to update user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user profile"
        )


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_account(
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db)
):
    """Delete current user account"""
    try:
        # Delete user using repository
        user_repo = RepositoryFactory.get_user_repository(db)
        deleted = await user_repo.delete(current_user.id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        logger.info(f"✓ User {current_user.id} account deleted")
        return None
    except Exception as e:
        logger.error(f"Failed to delete user account: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete user account"
        )

