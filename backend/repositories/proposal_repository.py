"""
Tailoring Proposal Repository - Clean data access layer for proposals
"""
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc
from models.tailoring_proposal import TailoringProposal
import logging

logger = logging.getLogger(__name__)


class ProposalRepository:
    """Repository for tailoring proposal operations"""

    def __init__(self, db: Session):
        self.db = db

    async def create_proposal(
        self,
        project_id: int,
        user_id: int,
        job_description: str,
        proposal: Dict[str, Any]
    ) -> TailoringProposal:
        """
        Create a new tailoring proposal

        Args:
            project_id: Project ID
            user_id: User ID
            job_description: Job description that triggered proposal
            proposal: Structured proposal dict

        Returns:
            Created TailoringProposal object
        """
        try:
            new_proposal = TailoringProposal(
                project_id=project_id,
                user_id=user_id,
                job_description=job_description,
                proposal=proposal,
                user_approved=False
            )
            self.db.add(new_proposal)
            self.db.commit()
            self.db.refresh(new_proposal)
            logger.info(f"Created tailoring proposal for project {project_id}")
            return new_proposal
        except Exception as e:
            logger.error(f"Failed to create proposal: {e}")
            self.db.rollback()
            raise

    async def get_latest_proposal(
        self,
        project_id: int
    ) -> Optional[TailoringProposal]:
        """
        Get the most recent proposal for a project

        Args:
            project_id: Project ID

        Returns:
            Latest TailoringProposal or None
        """
        try:
            proposal = self.db.query(TailoringProposal).filter(
                TailoringProposal.project_id == project_id
            ).order_by(desc(TailoringProposal.created_at)).first()

            if proposal:
                logger.info(f"Retrieved latest proposal for project {project_id}")
            return proposal
        except Exception as e:
            logger.error(f"Failed to get latest proposal: {e}")
            raise

    async def update_proposal(
        self,
        proposal_id: int,
        updated_proposal: Dict[str, Any]
    ) -> TailoringProposal:
        """
        Update an existing proposal (when user requests modifications)

        Args:
            proposal_id: Proposal ID
            updated_proposal: Updated proposal dict

        Returns:
            Updated TailoringProposal object
        """
        try:
            proposal = self.db.query(TailoringProposal).filter(
                TailoringProposal.id == proposal_id
            ).first()

            if not proposal:
                raise ValueError(f"Proposal {proposal_id} not found")

            proposal.proposal = updated_proposal
            self.db.commit()
            self.db.refresh(proposal)
            logger.info(f"Updated proposal {proposal_id}")
            return proposal
        except Exception as e:
            logger.error(f"Failed to update proposal: {e}")
            self.db.rollback()
            raise

    async def approve_proposal(
        self,
        proposal_id: int
    ) -> TailoringProposal:
        """
        Mark proposal as approved by user

        Args:
            proposal_id: Proposal ID

        Returns:
            Approved TailoringProposal object
        """
        try:
            proposal = self.db.query(TailoringProposal).filter(
                TailoringProposal.id == proposal_id
            ).first()

            if not proposal:
                raise ValueError(f"Proposal {proposal_id} not found")

            proposal.user_approved = True
            self.db.commit()
            self.db.refresh(proposal)
            logger.info(f"Approved proposal {proposal_id}")
            return proposal
        except Exception as e:
            logger.error(f"Failed to approve proposal: {e}")
            self.db.rollback()
            raise

    async def delete_project_proposals(
        self,
        project_id: int
    ) -> int:
        """
        Delete all proposals for a project (cleanup)

        Args:
            project_id: Project ID

        Returns:
            Number of proposals deleted
        """
        try:
            count = self.db.query(TailoringProposal).filter(
                TailoringProposal.project_id == project_id
            ).delete()
            self.db.commit()
            logger.info(f"Deleted {count} proposals for project {project_id}")
            return count
        except Exception as e:
            logger.error(f"Failed to delete proposals: {e}")
            self.db.rollback()
            raise
