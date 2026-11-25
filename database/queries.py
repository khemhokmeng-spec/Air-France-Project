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


def save_project_document(session: Session, *, user_id: int, project_id: int,
                          filename: str, content: bytes, extracted_text: str,
                          content_type: str | None = None):
    """Keep the original upload and extracted text together for later analysis."""
    from database.models import ProjectDocument
    project = session.get(Project, project_id)
    if project is None or project.user_id != user_id:
        raise ValueError("Project does not belong to this user")
    if not filename.strip() or not content or not extracted_text.strip():
        raise ValueError("Filename, file content and extracted text are required")
    document = ProjectDocument(project_id=project_id, filename=filename,
                               content=content, extracted_text=extracted_text,
                               content_type=content_type)
    session.add(document)
    session.flush()
    return document


def save_project_analysis(session: Session, *, user_id: int, document_id: int,
                          results: list[dict], method: str = "keywords-v1"):
    """Save frontend results in their displayed order without duplicating scores."""
    from database.models import ProjectDocument, ProjectAnalysis, AnalysisResult
    document = session.get(ProjectDocument, document_id)
    if document is None:
        raise ValueError("Project document does not exist")
    project = session.get(Project, document.project_id)
    if project.user_id != user_id:
        raise ValueError("Project does not belong to this user")
    if not method.strip():
        raise ValueError("Analysis method is required")
    snapshots = []
    for position, result in enumerate(results):
        for field in ("trouves", "absents"):
            if not isinstance(result[field], list) or not all(isinstance(v, str) for v in result[field]):
                raise ValueError(f"{field} must be a list of strings")
        deadline = result["date_limite"]
        # pandas NaT (used by the frontend) compares unequal to itself.
        if deadline is not None:
            if deadline != deadline:
                deadline = None
            elif hasattr(deadline, "date"):
                deadline = deadline.date()
            elif isinstance(deadline, str):
                deadline = date.fromisoformat(deadline) if deadline else None
        snapshots.append(AnalysisResult(
            position=position, title=result["titre"], funder=result["financeur"],
            source_url=result["lien"], deadline=deadline,
            matched_keywords=list(result["trouves"]), missing_keywords=list(result["absents"])))
    analysis = ProjectAnalysis(document_id=document_id, method=method, results=snapshots)
    session.add(analysis)
    session.flush()
    return analysis


def load_analysis_results(session: Session, *, user_id: int, analysis_id: int):
    """Rebuild the dictionaries expected by afficher_resultats()."""
    from database.models import ProjectDocument, ProjectAnalysis, AnalysisResult
    analysis = session.get(ProjectAnalysis, analysis_id)
    if analysis is None:
        raise ValueError("Analysis does not exist")
    document = session.get(ProjectDocument, analysis.document_id)
    if session.get(Project, document.project_id).user_id != user_id:
        raise ValueError("Project does not belong to this user")
    rows = session.scalars(select(AnalysisResult).where(
        AnalysisResult.analysis_id == analysis_id).order_by(AnalysisResult.position))
    results = []
    for row in rows:
        total = len(row.matched_keywords) + len(row.missing_keywords)
        results.append(dict(titre=row.title, financeur=row.funder, lien=row.source_url,
                            date_limite=row.deadline, trouves=row.matched_keywords,
                            absents=row.missing_keywords, total=total,
                            part=len(row.matched_keywords) / total if total else 0))
    return results
