import secrets
from itsdangerous import URLSafeSerializer
from analyzer import enrich, compare_roles, priority_groups
from extras import register
from pdf_report import report
from io import BytesIO
from flask import Flask, request, render_template, send_file
from pypdf import PdfReader


from analyzer import analyze, metrics

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=6*1024*1024, TRUSTED_HOSTS=["localhost", "127.0.0.1"])


signer = URLSafeSerializer(secrets.token_bytes(32))
register(app, signer)


@app.after_request
def private(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(413)
def large(error):
    return "Please use a file under 5 MB and shorter text.", 413


@app.route("/", methods=["GET", "POST"])
def home():
    job = request.form.get("job", "").strip()
    resume = request.form.get("resume", "").strip()
    others = [request.form.get(k, "").strip() for k in ("second","third")]
    def page(error="", result=None):
        return render_template("index.html", job=job, resume=resume, others=others, error=error,
                               result=result, metrics=metrics, token=signer.dumps({k:result[k] for k in ("coverage","similarity","readiness","matched","missing")}) if result else "")
    if request.method == "GET":
        return page()
    file = request.files.get("pdf")
    if file:
        raw = file.read()
        if len(raw) > 5*1024*1024 or not raw.startswith(b"%PDF-"):
            return page("Choose a valid PDF up to 5 MB or paste your text.")
        try:
            pdf = PdfReader(BytesIO(raw))
            if pdf.is_encrypted or len(pdf.pages) > 10:
                return page("Use an unlocked PDF of up to 10 pages.")
            resume = "\n".join(p.extract_text() or "" for p in pdf.pages).strip()
        except Exception:
            return page("Could not read that PDF. Try pasting the resume text.")
    if not 20 <= len(resume) <= 50000:
        return page("Use 20 to 50,000 characters of resume text. For scanned PDFs, paste the text.")
    if not 20 <= len(job) <= 20000:
        return page("Enter a job description of 20 to 20,000 characters.")
    if any(s and not 20 <= len(s) <= 20000 for s in others):
        return page("Each extra listing needs 20 to 20,000 characters. Leave unused boxes empty.")
    data = enrich(analyze(resume, job), resume, job)
    data["comparison"] = compare_roles(resume, [job]+others)
    data["optional"] = priority_groups(job, data["missing"])
    data["plan"].sort(key=lambda pair: pair[0] in data["optional"])
    if request.form.get("action") == "download":
        return report(data)
    return page(result=data)


if __name__ == "__main__":
    app.run(port=5053)
