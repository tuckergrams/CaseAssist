# main.py
# CaseAssist entry point — launches the Flask web app.

import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, PROJECT_ROOT)

if __name__ == "__main__":
    # Defer to the real entry point inside webapp/
    from webapp.app import app, _open_browser
    import threading

    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(1.2, _open_browser).start()
    app.run(host="127.0.0.1", port=5000, debug=True)