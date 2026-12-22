import re
from sklearn.feature_extraction.text import TfidfVectorizer

# Each group begins with the display name followed by optional spelling variants.
GROUPS = """Python|Java|C++|C#|JavaScript,JS|TypeScript|React,React.js|Node.js,NodeJS|HTML,HTML5|CSS,CSS3|Bootstrap|Flask|Django|FastAPI|SQL|MySQL|PostgreSQL,Postgres|MongoDB|SQLite|Git|GitHub|Docker|Linux|Kubernetes|AWS|Azure|Google Cloud,GCP|REST API,REST APIs,RESTful API,RESTful APIs|Pandas|NumPy|scikit-learn,sklearn,scikit learn|Matplotlib|Seaborn|TensorFlow|PyTorch|Keras|OpenCV|Excel|Power BI,PowerBI|Tableau|Machine learning,ML|Deep learning|Data analysis,Data analytics|Data visualization,Data visualisation|Data cleaning|Feature engineering|NLP,natural language processing|Computer vision|Generative AI,GenAI|LLM,LLMs,large language models|RAG,retrieval augmented generation|LangChain|Streamlit|Spark,PySpark|Hugging Face|Statistics|Communication|Teamwork|Problem solving""".split("|")


def skills(text):
    text = " ".join(text.lower().replace("-", " ").split())
    found = set()
    for group in GROUPS:
        names = group.split(",")
        for name in names:
            term = re.escape(name.lower().replace("-", " "))
            if re.search(r"(?<!\w)" + term + r"(?!\w)", text):
                found.add(names[0])
                break
    return found


def analyze(resume, job):
    known, target = skills(resume), skills(job)
    matched, missing = known & target, target - known
    coverage = round(100 * len(matched) / len(target)) if target else None
    try:
        vectors = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit_transform([resume, job])
        similarity = round(100 * float((vectors[0] @ vectors[1].T)[0, 0]))
    except ValueError:
        similarity = 0
    patterns = {
        "Email": r"[\w.+-]+@[\w.-]+\.\w+",
        "Phone": r"(?<!\d)(?:\+?\d[ ().-]*){9,14}\d(?!\d)",
        "Education": r"\b(education|academic qualifications|academics)\b",
        "Skills": r"\b(skills|technologies|competencies)\b",
        "Projects or experience": r"\b(projects?|experience|internships?|employment)\b",
    }
    checks = {k: bool(re.search(v, resume, re.I)) for k, v in patterns.items()}
    tips = []
    if missing:
        tips.append("Check " + ", ".join(sorted(missing)[:3]) +
                    ". If you have used these, describe where and what you built.")
    if not target:
        tips.append("No listed skills recognized. Include the job's technical requirements or review them manually.")
    for key, ok in checks.items():
        if not ok:
            tips.append(f"Check that {key.lower()} appears clearly in the extracted resume text.")
    if not re.search(r"\d+\s*(%|users|movies|records|rows|requests|samples|ms|seconds)", resume, re.I):
        tips.append("Quantify one result, such as the number of records processed or time saved.")
    if matched:
        tips.append("Connect " + sorted(matched)[0] + " to a specific project decision and explain its impact.")
    return dict(coverage=coverage, similarity=similarity, readiness=20 * sum(checks.values()),
                matched=sorted(matched), missing=sorted(missing), extra=sorted(known-target),
                checks=checks, tips=tips)


def metrics(data):
    return [("Skill match", data["coverage"]), ("Text similarity", data["similarity"]),
            ("ATS checklist", data["readiness"])]

ROLES = {
    "Machine learning intern": "Python,Pandas,NumPy,Machine learning,scikit-learn,Git",
    "Data analyst intern": "SQL,Excel,Data analysis,Data visualization,Pandas,Statistics",
    "Python backend intern": "Python,Flask,REST API,SQL,Git,FastAPI",
    "Frontend intern": "HTML,CSS,JavaScript,React,Git,TypeScript",
    "Applied AI intern": "Python,NLP,LLM,RAG,FastAPI,Git",
    "Data engineering intern": "SQL,Python,Spark,Docker,PostgreSQL,AWS",
    "Computer vision intern": "Python,OpenCV,PyTorch,NumPy,Deep learning,Git",
}
LABS = {
    "Git": "Create a feature branch, commit a change and merge it. Save the commit history.",
    "Data analysis": "Group a movie dataset by genre in Pandas. Compare median ratings and explain one difference.",
    "NumPy": "Normalize a ratings array and test how your function handles identical values.",
    "NLP": "Compare two job descriptions using TF-IDF. Explain why a synonym changes the score.",
    "SQL": "Join movies with ratings, group by genre and verify one average manually.",
    "Matplotlib": "Plot the five most common genres and write a caption explaining the result.",
    "Python": "Write a CSV validator and test three kinds of missing data.",
    "Pandas": "Clean duplicate movie rows and record how many remain.",
    "Machine learning": "Train a baseline classifier, hold out test data and discuss two errors.",
    "scikit-learn": "Build a train/test pipeline and compare its accuracy with a dummy classifier.",
    "Flask": "Build a JSON search route and test valid and empty queries.",
    "REST API": "Build a GET endpoint and document success and error responses.",
    "Data visualization": "Chart ratings by year and explain what the sample size hides.",
    "Communication": "Record a one-minute project walkthrough and ask a teammate for feedback.",
    "Problem solving": "Document a bug, its root cause and the regression test that catches it.",
    "Teamwork": "Review a teammate's change and document how you resolved feedback.",
}


def enrich(data, resume, job):
    known = set(data["matched"] + data["extra"])
    roles = []
    for name, terms in ROLES.items():
        required = set(terms.split(","))
        if known & required:
            roles.append(dict(name=name, score=round(100*len(known & required)/len(required)),
                              hits=sorted(known & required), gaps=sorted(required-known)))
    data["roles"] = sorted(roles, key=lambda r: -r["score"])[:3]
    order = ["Python", "Git", "NumPy", "Pandas", "SQL", "Data analysis", "Machine learning", "NLP"]
    gaps = sorted(data["missing"], key=lambda s: order.index(s) if s in order else len(order))
    data["plan"] = [(skill, LABS.get(skill, f"Complete a beginner exercise in {skill}. Save the output and describe one problem you solved."))
                    for skill in gaps]
    # Rank resume sentences against the job to identify useful project evidence.
    lines = [line.strip() for line in re.split(r"\n|(?<=[.!?])\s+", resume)
             if 30 <= len(line) <= 400 and "@" not in line and not re.search(r"\d{8}",line)]
    data["evidence"] = ""
    if lines and re.search(r"\w\w", job):
        mat = TfidfVectorizer(sublinear_tf=True, ngram_range=(1,2)).fit_transform([job]+lines)
        scores = (mat[1:] @ mat[0].T).toarray().ravel()
        if scores.max() > 0:
            line = lines[scores.argmax()]
            data["evidence"] = line
            tool = sorted(skills(line) & set(data["matched"]))
            if tool:
                data["tips"].insert(0, f"Try this structure for the highlighted line: Built [feature] using {tool[0]} to [task]. Verified it with [test or measured result]. Replace each bracket with evidence.")
    if "Git" in gaps and "GitHub" in known:
        data["tips"].insert(0,"GitHub appears in your resume. If you used Git, describe a specific branch, merge or version-control task.")
    return data

# Preserve the original equal-weight score. Show preference wording separately.
def compare_roles(resume, listings):
    known = skills(resume)
    rows = []
    for position, job in enumerate(listings,1):
        if not job.strip():
            continue
        target = skills(job)
        hits = target & known
        rows.append(dict(number=position, title=job.splitlines()[0][:60],
                         coverage=round(100*len(hits)/len(target)) if target else None,
                         count=len(target), matched=len(hits), gaps=sorted(target-known)))
    return sorted(rows,key=lambda row: -(row["coverage"] if row["coverage"] is not None else -1))


def priority_groups(job, missing):
    optional, core = set(), set()
    preference = False
    for line in job.splitlines():
        line = line.strip()
        if not line:
            preference = False
            continue
        if re.search(r"\b(required|must.have|mandatory|responsibilities|essential)\b",line,re.I):
            preference = False
        choice = bool(re.search(r"\b(optional|bonus|preferred|nice.to.have|a plus|desirable)\b",line,re.I))
        if choice and line.endswith(":"):
            preference = True
        (optional if preference or choice else core).update(skills(line))
    return sorted((optional-core) & set(missing))
