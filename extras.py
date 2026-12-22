import json
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
from flask import request, jsonify, current_app, abort
from itsdangerous import BadSignature


def register(app, signer):
    app.config["DB"] = Path(app.instance_path)/"history.sqlite3"

    @app.post("/history")
    def history():
        if request.headers.get("X-FitLens") != "local":
            abort(403)
        path = Path(current_app.config["DB"])
        path.parent.mkdir(exist_ok=True)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT DEFAULT (datetime('now','localtime')), summary TEXT)")
            payload = request.get_json()
            if "save" in payload:
                try:
                    summary = signer.loads(payload["save"])
                except BadSignature:
                    abort(400)
                db.execute("INSERT INTO runs(summary) VALUES(?)", (json.dumps(summary),))
            if "delete" in payload:
                db.execute("DELETE FROM runs WHERE id=?", (int(payload["delete"]),))
            return jsonify([dict(id=i, at=t, **json.loads(s)) for i,t,s in
                            db.execute("SELECT * FROM runs ORDER BY id DESC")])

    @app.post("/models")
    def models():
        if request.headers.get("X-FitLens") != "local":
            abort(403)
        try:
            return jsonify(online=True,models=installed())
        except (OSError, ValueError, KeyError, TypeError):
            return jsonify(online=False, models=[])

    @app.post("/coach")
    def coach():
        if request.headers.get("X-FitLens") != "local":
            abort(403)
        try:
            summary = signer.loads(request.json["token"])
        except (BadSignature,KeyError,TypeError):
            abort(400)
        task = request.json.get("task","edits")
        if task not in MODES:
            abort(400)
        try:
            available = installed()
            model = request.json.get("model") or next(iter(available), "")
            if model not in available:
                return jsonify(text="No supported model found. Follow the setup instructions and check again.")
            skills = {key: summary.get(key, []) for key in ("matched","missing")}
            prompt = MODES[task] + (
                " Use only the skill data below. Never invent employment, results or qualifications. "
                "Missing means absent from the document, not a proven lack of ability. "
                "Give concise plain text under 175 words. No generic introduction.\n" + json.dumps(skills))
            body = json.dumps(dict(model=model,prompt=prompt,stream=False,
                                   options=dict(num_predict=400,temperature=0.25))).encode()
            req = Request(BASE+"/generate",data=body,headers={"Content-Type":"application/json"})
            with build_opener(ProxyHandler({})).open(req,timeout=150) as reply:
                result = json.load(reply)["response"].strip()
            if task == "edits":
                result = resume_templates(result, skills["matched"])
            else:
                result = result.replace("**", "").replace("## ", "")
            return jsonify(text=result or "Model returned no text. Try another model.")
        except (OSError,ValueError,KeyError,TypeError):
            return jsonify(text="Could not finish generation. Open Ollama, check the installed model and retry. Your offline analysis is still available.")


BASE = "http://127.0.0.1:11434/api"
MODES = {
    "edits":"Choose up to two matched skills to highlight. Return exact skill names only, one per line.",
    "practice":"Ask three technical interview questions based on matched skills. Give one answer hint per question.",
    "project":"Design one weekend project using a matched skill and a missing skill. Give milestones and one test.",
    "study":"Give a five-day study plan prioritizing missing skills. If none are missing, focus on applied practice."
}


def installed():
    with build_opener(ProxyHandler({})).open(BASE+"/tags",timeout=3) as reply:
        names = [row["name"] for row in json.load(reply)["models"]
                 if not row.get("remote_host") and not row.get("remote_model")]
    return [name for name in ("llama3.2:3b","llama3.2:latest","llama3.2:1b","qwen2.5:3b","gemma3:1b") if name in names]


def resume_templates(answer, matched):
    """Use model choices, never the generated prose, for factual resume bullets."""
    if not matched:
        return "No matched skills found. Describe a real project and explain how you checked its results."
    names = {s.casefold(): s for s in matched}
    choices = []
    for line in answer.splitlines():
        key = line.strip(" -*#0123456789.\t").casefold()
        if key in names and names[key] not in choices:
            choices.append(names[key])
    source = "AI-selected skills" if choices else "Suggested starting points"
    choices.extend(s for s in matched if s not in choices)
    bullets = [f"Used {choices[0]} to [specific task] in [project]. Verified the result with [test or evidence]."]
    if len(choices)>1:
        bullets.append(f"Applied {choices[1]} to [problem]. Compared [baseline] with [verified outcome].")
    return source + " · Fill in only details you can verify.\n\n" + "\n\n".join(bullets)
