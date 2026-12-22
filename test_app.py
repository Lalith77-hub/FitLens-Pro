import unittest
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader
from app import app
from analyzer import skills, analyze

class TestFit(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.job = "Build models in Python and SQL."

    def test_skills(self):
        self.assertEqual(skills("JavaScript, sklearn, C++ and C#"), {"JavaScript","scikit-learn","C++","C#"})
        self.assertIsNone(analyze("the", "of")["coverage"])

    def test_upload(self):
        buf = BytesIO()
        c = Canvas(buf)
        c.drawString(50, 700, "Projects: Implemented a Python application")
        c.save()
        buf.seek(0)
        response = self.client.post("/",data=dict(job=self.job,pdf=(buf,"test.pdf")))
        self.assertIn(b"50%",response.data)
        self.assertIn(b"SQL",response.data)

    def test_bad_file(self):
        r = self.client.post("/",data=dict(job=self.job,pdf=(BytesIO(b"broken"),"x.pdf")))
        self.assertIn(b"valid PDF",r.data)

    def test_report(self):
        r = self.client.post("/",data=dict(job=self.job,resume="Created a Python application",action="download"))
        self.assertIn("Skill match 50%", PdfReader(BytesIO(r.data)).pages[0].extract_text())

    def test_internship(self):
        from analyzer import enrich
        resume = "Skills: Data visualization, Flask, Machine learning, Pandas, Problem solving, Python, REST API, SQL, scikit-learn, GitHub"
        job = resume.replace(", GitHub",", Data analysis, Git, NLP, NumPy")
        d = enrich(analyze(resume,job),resume,job)
        self.assertEqual(d["coverage"],69)
        self.assertEqual(set(d["missing"]),{"Data analysis","Git","NLP","NumPy"})
        self.assertEqual(len(d["plan"]),4)
        self.assertTrue(d["roles"])

    def test_history(self):
        from app import signer
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with TemporaryDirectory() as folder, patch.dict(app.config, DB=folder+"/temp.db"):
            def post(payload):
                return self.client.post("/history",json=payload,headers={"X-FitLens":"local"})
            self.assertEqual(post({"save":"fake"}).status_code,400)
            row = post({"save":signer.dumps({"coverage":69})}).json[0]
            self.assertEqual(row["coverage"],69)
            self.assertEqual(post({"delete":row["id"]}).json,[])

    def test_coach_response(self):
        import io
        from app import signer
        from unittest.mock import patch
        with patch("extras.installed", return_value=["llama3.2:3b"]), patch("extras.build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(b'{"response":"Test edit"}')
            r = self.client.post("/coach",json={"task":"practice","token":signer.dumps({"matched":["Git"]})},
                                 headers={"X-FitLens":"local"})
            self.assertEqual(r.json["text"],"Test edit")

if __name__ == "__main__":
    unittest.main()
