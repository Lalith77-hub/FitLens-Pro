"""Start with py -3.13 run.py. Reuse compatible local environments."""
import os
import sys
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / 'FitLens-2'
BIN = Path('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def interpreter():
    if sys.version_info < (3,11):
        raise SystemExit("Use Python 3.11 to 3.13. Recommended command: py -3.13 run.py")
    for path in [ROOT/'.venv'/BIN, ROOT/'venv'/BIN, Path(sys.executable)]:
        if path.is_file() and subprocess.call([str(path), '-c',
                'import flask, sklearn, pypdf, reportlab, itsdangerous'],
                stderr=subprocess.DEVNULL) == 0:
            return path
    import venv
    print("Creating a private Python environment. First installation requires internet.")
    venv.create(ROOT/'.venv', with_pip=True)
    path = ROOT/'.venv'/BIN
    subprocess.check_call([str(path),'-m','pip','install','-r',str(ROOT/'requirements.txt')])
    return path


def migrate(old, new):
    from contextlib import closing
    if new.exists() or not old.is_file():
        return
    if input("Copy saved scores from the adjacent FitLens-2 folder? [y/N] ").strip().lower() != 'y':
        return
    new.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(old.resolve().as_uri()+'?mode=ro',uri=True)) as source:
        source.execute("SELECT id, at, summary FROM runs LIMIT 1")
        with closing(sqlite3.connect(new)) as target:
            source.backup(target)
    print("History copied. The older database is unchanged.")


if __name__ == '__main__':
    os.chdir(ROOT)
    python = interpreter()
    try:
        migrate(OLD/'instance/history.sqlite3',ROOT/'instance/history.sqlite3')
    except (sqlite3.Error,OSError,EOFError) as e:
        print("Skipped history import:",e)
    try:
        sys.exit(subprocess.call([str(python), 'launch.py']))
    except KeyboardInterrupt:
        pass
