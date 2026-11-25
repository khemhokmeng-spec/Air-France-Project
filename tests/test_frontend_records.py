"""Frontend persistence behavior; SQLite checks helpers, PostgreSQL checks migrations."""
import unittest
from datetime import date
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from database.models import Base, User, Project, ProjectDocument
from database.queries import save_project_document, save_project_analysis, load_analysis_results


class FrontendRecordsTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        @event.listens_for(self.engine, "connect")
        def enable_fk(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.session.close)
        user = User(email="owner@example.test", name="Owner")
        self.session.add(user)
        self.session.flush()
        project = Project(user_id=user.id, name="Project", description="Energy")
        self.session.add(project)
        self.session.flush()
        self.user_id, self.project_id = user.id, project.id

    def document(self):
        return save_project_document(self.session, user_id=self.user_id,
                                     project_id=self.project_id, filename="project.txt",
                                     content=b"energy", extracted_text="energy")

    def test_round_trip_history_and_ownership(self):
        document = self.document()
        result = dict(titre="Offer", financeur="ADEME", lien="https://example.test",
                      date_limite=date(2030, 1, 1), trouves=["energy"], absents=["industry"])
        analysis = save_project_analysis(self.session, user_id=self.user_id,
                                        document_id=document.id, results=[result])
        analysis_id = analysis.id
        self.session.commit()
        self.session.expire_all()
        restored = load_analysis_results(self.session, user_id=self.user_id, analysis_id=analysis_id)
        self.assertEqual(restored, [{**result, "total": 2, "part": 0.5}])
        self.assertEqual(self.session.get(ProjectDocument, document.id).content, b"energy")
        with self.assertRaises(ValueError):
            load_analysis_results(self.session, user_id=999, analysis_id=analysis_id)
        with self.assertRaises(ValueError):
            save_project_analysis(self.session, user_id=999, document_id=document.id, results=[])
        with self.assertRaises(ValueError):
            save_project_document(self.session, user_id=999, project_id=self.project_id,
                                  filename="p.txt", content=b"x", extracted_text="x")

    def test_empty_keywords_and_undated_offer(self):
        document = self.document()
        analysis = save_project_analysis(self.session, user_id=self.user_id, document_id=document.id,
            results=[dict(titre="Undated", financeur="F", lien="url", date_limite=None,
                          trouves=[], absents=[])])
        row = load_analysis_results(self.session, user_id=self.user_id, analysis_id=analysis.id)[0]
        self.assertEqual((row["total"], row["part"], row["date_limite"]), (0, 0, None))
