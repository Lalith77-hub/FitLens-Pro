# FitLens Pro

A local Flask resume analyzer and job comparison tool by Lalith G. Built with Python, scikit-learn, pypdf, SQLite and ReportLab. Optional local language-model coaching via Ollama.

## Start on Windows

1. Extract the ZIP. Keep the FitLens-Pro folder beside FitLens-2 if you want to import old history. Do not overwrite the old folder.
2. Open FitLens-Pro in VS Code. Choose Terminal > New Terminal.
3. Run the following command.

       py -3.13 run.py

If you already have the earlier FitLens environment activated, use python run.py. The launcher checks installed modules and creates .venv if necessary. The first installation requires an internet connection. If a previous history database is found beside this folder and the new database does not exist, type y to copy it or press Enter to skip. Run the launcher before opening History in the new app.

Your browser should open http://127.0.0.1:5053. Leave the terminal running. Press Ctrl+C to stop. Use the same command next time. A Windows batch launcher is also included. If your system blocks batch files, use the Python command above.

## Quick tour

- Click Try an AI internship example and Analyze match. Six of eight recognized skills match. Choose a score for its explanation. Open Edit inputs to make changes.
- Enter two extra listings under Compare two more jobs. Compare jobs sorts by coverage. A short listing can score highly with very few skills. Review the counts and the job requirements. Job 1 always drives the report, AI and learning plan.
- Career paths ranks three related sample roles from seven profiles. These are examples, not live vacancies.
- Learning plan offers exercises for missing keywords. Optional wording is estimated from headings and lines. Confirm it yourself. Checkmarks are stored per skill in this browser. Clear this site's browser data to reset them.
- Save analysis stores only the primary scores, matched and missing skills and time locally in instance/history.sqlite3. Anyone using the same local app can see those entries. Expand an entry in History to delete it. Themes and checkmarks use browser storage. Earlier versions used a different port, so their browser preferences do not transfer.
- Download PDF exports the current scores, comparison by job number, role suggestions, offline tips and learning plan. It excludes generated advice, original text and local checkmarks.

## Optional local model

Install Ollama from https://ollama.com/download/windows and open it. In another terminal run one of these commands. The first is the recommended model. The second is a smaller alternative. Each model requires a separate internet download.

    ollama pull llama3.2:3b
    ollama pull llama3.2:1b

Select AI setup > Check connection. After analysis, choose an installed model and a task under Resume coach. The app uses a fixed local endpoint and supported model names. Only matched and missing skill names are passed to the model. Verify any output. For slow responses, try the smaller model. If the service is unavailable, all core features work without it.

## How it works

Flask accepts pasted text or an unlocked text PDF up to 5 MB and 10 pages. PDF takes priority. For scans, paste text instead. Confirm the extraction in Edit inputs.

1. analyzer.py recognizes aliases and scores unique matched skills divided by recognized listing skills. Unknown skills are ignored. Negation and proficiency are not evaluated. Text similarity uses TF-IDF cosine similarity. Each of five basic checklist patterns is worth 20 points. None predicts hiring or replicates an employer's ATS.
2. app.py handles input, validation and report routes. extras.py provides history and optional model access. pdf_report.py builds the report. templates and static hold the interface.
3. Run python -m unittest -v from the active project environment. If run.py created the environment, use .venv\Scripts\python.exe -m unittest -v in Command Prompt. Model tests simulate responses. GitHub Actions configuration is included.

## Portfolio demo

Open docs/index.html for a standalone interactive sample with fictional data. It needs no Python server. To host this sample, publish only the docs directory as static files. The demo supports navigation, theme switching, score explanations and practice checkmarks. Live analysis, uploads, history and Ollama are local-app features.

The Flask app is intended for your own trusted files on localhost. Do not expose the development server or the local AI service to the internet. Keep your real resumes, reports, database, secrets and virtual environments out of Git. The included ignore file covers common local artifacts.

## Resume suggestions

For resume edits, the local model selects skills from the matched list. FitLens uses validated choices in fixed templates with blank fields for project details and evidence. If the model returns unrelated prose, the app falls back to matched skills. The other coaching modes provide generated practice material. Verify their output before use.
