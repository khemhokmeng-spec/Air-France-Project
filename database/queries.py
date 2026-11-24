"""Queries flush changes; the caller owns the transaction (session_scope)."""
from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from database.models import FundingOpportunity, Project, SavedApplication


def list_opportunities(session: Session, *, funder: str | None = None,
                       exclude_expired: bool = True, today: date | None = None,
                       limit: int = 100, offset: int = 0):
    if not 1 <= limit <= 1000 or offset < 0:
        raise ValueError("limit must be 1..1000 and offset must be non-negative")
    stmt = select(FundingOpportunity)
    if funder:
        stmt = stmt.where(FundingOpportunity.funder == funder)
    if exclude_expired:
        stmt = stmt.where(or_(FundingOpportunity.deadline.is_(None),
                              FundingOpportunity.deadline >= (today or date.today())))
    stmt = stmt.order_by(FundingOpportunity.deadline.asc().nulls_last(), FundingOpportunity.id)
    return list(session.scalars(stmt.limit(limit).offset(offset)))


def list_projects(session: Session, user_id: int):
    return list(session.scalars(select(Project).where(Project.user_id == user_id).order_by(Project.id)))


def save_application(session: Session, *, user_id: int, project_id: int,
                     opportunity_id: int) -> SavedApplication:
    project = session.get(Project, project_id)
    if project is None or project.user_id != user_id:
        raise ValueError("Project does not belong to this user")
    if session.get(FundingOpportunity, opportunity_id) is None:
        raise ValueError("Funding opportunity does not exist")
    existing = session.scalar(select(SavedApplication).where(
        SavedApplication.user_id == user_id,
        SavedApplication.project_id == project_id,
        SavedApplication.opportunity_id == opportunity_id,
    ))
    if existing:
        return existing
    application = SavedApplication(user_id=user_id, project_id=project_id,
                                   opportunity_id=opportunity_id)
    session.add(application)
    session.flush()
    return application
