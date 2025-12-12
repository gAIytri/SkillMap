"""
Tailoring Proposal Model - Stores structured proposals for resume tailoring
"""
from sqlalchemy import Column, Integer, ForeignKey, JSON, Boolean, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from config.database import Base


class TailoringProposal(Base):
    """
    Stores structured proposals for resume tailoring.

    Each proposal contains:
    - Role analysis (target role, seniority, tone)
    - Structured changes (what will be modified)
    - Section reordering
    - New project suggestions

    Allows user to review and approve before applying changes.
    """
    __tablename__ = "tailoring_proposals"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Job description that triggered this proposal
    job_description = Column(Text, nullable=False)

    # The structured proposal (JSON)
    # Structure:
    # {
    #   "role_analysis": {
    #     "title": "Senior Backend Engineer",
    #     "seniority": "senior",
    #     "focus_areas": ["scalability", "system design"],
    #     "required_tone": "technical expert with leadership"
    #   },
    #   "changes": [
    #     {
    #       "section": "language_alignment",
    #       "action": "enhance",
    #       "reason": "Align to senior role",
    #       "details": {...},
    #       "applied_to": ["professional_summary", "experience"]
    #     },
    #     ...
    #   ],
    #   "section_reordering": ["skills", "experience", "education"],
    #   "new_projects": [...]
    # }
    proposal = Column(JSON, nullable=False)

    # Approval status
    user_approved = Column(Boolean, default=False, nullable=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    project = relationship("Project", backref="tailoring_proposals")
    user = relationship("User", backref="tailoring_proposals")

    def __repr__(self):
        return f"<TailoringProposal(id={self.id}, project_id={self.project_id}, approved={self.user_approved})>"
