import webbrowser
from werkzeug.serving import make_server
from app import app

if __name__ == "__main__":
    server = make_server("127.0.0.1", 5053, app, threaded=True)
    url = "http://127.0.0.1:5053"
    print("Open", url, "and press Ctrl+C in this window to stop FitLens.")
    webbrowser.open(url)
    server.serve_forever()
