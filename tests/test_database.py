"""Portable smoke checks; PostgreSQL integration still requires a running server."""
import os
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database.models import User, Project, FundingOpportunity
from database.queries import list_opportunities, save_application


class DatabaseTest(unittest.TestCase):
    def test_migrations_and_queries(self):
        with tempfile.TemporaryDirectory() as tmp:
            url = 'sqlite:///' + tmp + '/test.db'
            with patch.dict(os.environ, {'DATABASE_URL': url}):
                config = Config('alembic.ini')
                command.upgrade(config, 'head')
                engine = create_engine(url)
                @event.listens_for(engine, 'connect')
                def foreign_keys(connection, _):
                    connection.execute('PRAGMA foreign_keys=ON')
                try:
                    with Session(engine) as session, session.begin():
                        user = User(email='demo@example.com', name='Demo')
                        session.add(user)
                        session.flush()
                        project = Project(user_id=user.id, name='Project', description='Energy')
                        session.add(project)
                        offers = [FundingOpportunity(title=title, funder='ADEME', aid_type='Grant',
                                  source_url='https://example.org/' + title, deadline=deadline)
                                  for title, deadline in [('open', date(2030, 1, 1)),
                                                          ('expired', date(2020, 1, 1)),
                                                          ('unknown', None)]]
                        session.add_all(offers)
                        session.flush()
                        self.assertEqual([o.title for o in list_opportunities(
                            session, today=date(2026, 11, 17))], ['open', 'unknown'])
                        args = dict(user_id=user.id, project_id=project.id, opportunity_id=offers[0].id)
                        first = save_application(session, **args)
                        self.assertEqual(save_application(session, **args).id, first.id)
                        with self.assertRaises(ValueError):
                            save_application(session, **{**args, 'user_id': 999})
                    with Session(engine) as session:
                        session.add(User(email='demo@example.com', name='Duplicate'))
                        with self.assertRaises(IntegrityError):
                            session.commit()
                        session.rollback()
                    command.check(config)
                    command.downgrade(config, 'base')
                    self.assertEqual(inspect(engine).get_table_names(), ['alembic_version'])
                    command.upgrade(config, 'head')
                finally:
                    engine.dispose()


if __name__ == '__main__':
    unittest.main()
