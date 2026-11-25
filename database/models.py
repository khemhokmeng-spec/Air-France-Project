"""Minimal relational schema. Schema changes are managed with Alembic."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON, CheckConstraint, Date, DateTime, ForeignKey, LargeBinary, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp())


class User(TimestampMixin, Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    projects: Mapped[list["Project"]] = relationship(back_populates="owner")
    applications: Mapped[list["SavedApplication"]] = relationship(back_populates="user")


class Project(TimestampMixin, Base):
    __tablename__ = "projects"
    __table_args__ = (CheckConstraint("budget >= 0", name="ck_projects_budget"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(250))
    description: Mapped[str] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(250))
    budget: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="EUR", server_default="EUR")
    owner: Mapped["User"] = relationship(back_populates="projects")
    applications: Mapped[list["SavedApplication"]] = relationship(back_populates="project")


class FundingOpportunity(TimestampMixin, Base):
    __tablename__ = "funding_opportunities"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(500))
    funder: Mapped[str] = mapped_column(String(250), index=True)
    aid_type: Mapped[str] = mapped_column(String(100))
    deadline: Mapped[date | None] = mapped_column(Date, index=True)
    summary: Mapped[str | None] = mapped_column(Text)
    eligibility: Mapped[str | None] = mapped_column(Text)
    required_documents: Mapped[str | None] = mapped_column(Text)
    keywords: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text, unique=True)
    raw_text: Mapped[str | None] = mapped_column(Text)
    criteria: Mapped[list["Criterion"]] = relationship(back_populates="opportunity", cascade="all, delete-orphan")
    applications: Mapped[list["SavedApplication"]] = relationship(back_populates="opportunity")


class Criterion(Base):
    __tablename__ = "criteria"
    id: Mapped[int] = mapped_column(primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("funding_opportunities.id"), index=True)
    category: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    is_mandatory: Mapped[bool] = mapped_column(default=True)
    opportunity: Mapped["FundingOpportunity"] = relationship(back_populates="criteria")


class SavedApplication(TimestampMixin, Base):
    __tablename__ = "saved_applications"
    __table_args__ = (
        UniqueConstraint("user_id", "project_id", "opportunity_id", name="uq_saved_application"),
        CheckConstraint("status IN ('saved', 'draft', 'submitted', 'archived')", name="ck_application_status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("funding_opportunities.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="saved", server_default="saved")
    notes: Mapped[str | None] = mapped_column(Text)
    user: Mapped["User"] = relationship(back_populates="applications")
    project: Mapped["Project"] = relationship(back_populates="applications")
    opportunity: Mapped["FundingOpportunity"] = relationship(back_populates="applications")


class CollectedOffer(Base):
    """Normalized source records used by collectors and CSV export."""
    __tablename__ = "offers"
    date_ajout: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    __table_args__ = (UniqueConstraint("source", "titre", "financeur", "lien",
                                      name="uq_collected_offer"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    titre: Mapped[str] = mapped_column(Text)
    financeur: Mapped[str] = mapped_column(Text)
    type_aide: Mapped[str] = mapped_column(Text)
    date_limite: Mapped[str] = mapped_column(Text)
    resume: Mapped[str] = mapped_column(Text)
    eligibilite: Mapped[str] = mapped_column(Text)
    lien: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(Text)
    date_maj: Mapped[str] = mapped_column(Text)
    pieces_requises: Mapped[list[str]] = mapped_column(JSON)
    mots_cles: Mapped[list[str]] = mapped_column(JSON)


class ProjectDocument(TimestampMixin, Base):
    """One uploaded file and its extracted text; a new upload creates a new row."""
    __tablename__ = "project_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    filename: Mapped[str] = mapped_column(Text)
    content_type: Mapped[str | None] = mapped_column(String(255))
    content: Mapped[bytes] = mapped_column(LargeBinary)
    extracted_text: Mapped[str] = mapped_column(Text)


class ProjectAnalysis(TimestampMixin, Base):
    """A completed analysis of an immutable document, with its method version."""
    __tablename__ = "project_analyses"
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("project_documents.id"), index=True)
    method: Mapped[str] = mapped_column(String(100))
    results: Mapped[list["AnalysisResult"]] = relationship(
        cascade="all, delete-orphan", back_populates="analysis")


class AnalysisResult(Base):
    """Snapshot of one frontend result; keyword counts and ratio are derived."""
    __tablename__ = "analysis_results"
    __table_args__ = (
        UniqueConstraint("analysis_id", "position", name="uq_analysis_result_position"),
        CheckConstraint("position >= 0", name="ck_analysis_result_position"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey("project_analyses.id"), index=True)
    position: Mapped[int] = mapped_column()
    title: Mapped[str] = mapped_column(Text)
    funder: Mapped[str] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text)
    deadline: Mapped[date | None] = mapped_column(Date)
    matched_keywords: Mapped[list[str]] = mapped_column(JSON)
    missing_keywords: Mapped[list[str]] = mapped_column(JSON)
    analysis: Mapped["ProjectAnalysis"] = relationship(back_populates="results")
