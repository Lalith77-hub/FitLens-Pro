from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import sqlite3
from contextlib import closing
from analyzer import compare_roles, priority_groups
from app import app
from run import migrate


class ProTests(TestCase):
    def test_comparison(self):
        rows = compare_roles('Python', ['Python and SQL','Python','No keywords'])
        self.assertEqual([x['coverage'] for x in rows],[100,50,None])

    def test_optional(self):
        self.assertEqual(priority_groups('Required: Flask\nBonus: Git\nOptional: Flask',['Git','Flask']),['Git'])

    def test_offline(self):
        with patch('extras.installed',side_effect=OSError()):
            result=app.test_client().post('/models',headers={'X-FitLens':'local'})
            self.assertEqual(result.json,{'online':False,'models':[]})

    def test_private(self):
        for path in ['/history','/coach','/models']:
            self.assertEqual(app.test_client().post(path).status_code,403)

    def test_copy(self):
        with TemporaryDirectory() as t,patch('builtins.input',return_value='y'):
            before,after=Path(t)/'old.db',Path(t)/'new.db'
            with closing(sqlite3.connect(before)) as db, db:
                db.execute('CREATE TABLE runs(id, at, summary)')
                db.execute("INSERT INTO runs VALUES(1, 'test', '{}')")
            migrate(before,after)
            with closing(sqlite3.connect(after)) as db:
                self.assertEqual(db.execute("SELECT id FROM runs").fetchone(),(1,))
            self.assertTrue(before.exists())

    def test_hallucinated_metrics(self):
        from extras import resume_templates
        text=resume_templates("**Sales** increased 57% and readiness 100%", ["Flask","Python"])
        self.assertIn("Flask",text)
        for bad in ["Sales","%","**"]:
            self.assertNotIn(bad,text)

    def test_model_selects_only_matched_skills(self):
        from extras import resume_templates
        text=resume_templates("**Python**\nSQL\nGit", ["Flask","Git","Python"])
        self.assertIn("Used Python",text)
        self.assertNotIn("SQL",text)

    def test_edits_endpoint(self):
        from app import signer
        import io
        with patch('extras.installed',return_value=['llama3.2:3b']),patch('extras.build_opener') as opener:
            opener.return_value.open.return_value=io.BytesIO(b'{"response":"**Invented project** 57%"}')
            result=app.test_client().post('/coach',headers={'X-FitLens':'local'},
                json={'token':signer.dumps(dict(matched=['Python'],coverage=57))})
            self.assertIn('Used Python',result.json['text'])
            self.assertNotIn('57',result.json['text'])
            self.assertNotIn(b'coverage',opener.return_value.open.call_args.args[0].data)
