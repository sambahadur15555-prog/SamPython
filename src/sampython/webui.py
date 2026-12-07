
"""SamPython local browser-based graphical interface."""

import json
import subprocess
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SamPython IDE</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    background: #10141f;
    color: #e8edf7;
    font-family: system-ui, sans-serif;
}
header {
    padding: 16px;
    background: #192235;
    border-bottom: 1px solid #34415b;
}
h1 { margin: 0; font-size: 23px; }
header p { color: #9eacc5; margin: 5px 0 0; }
main { padding: 15px; max-width: 900px; margin: auto; }
.toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 9px;
    margin-bottom: 12px;
}
button {
    border: 0;
    border-radius: 7px;
    padding: 11px 17px;
    font-weight: bold;
    background: #356de5;
    color: white;
}
button.secondary { background: #34415b; }
textarea {
    width: 100%;
    min-height: 330px;
    resize: vertical;
    padding: 14px;
    background: #090d16;
    color: #b8e6ca;
    border: 1px solid #34415b;
    border-radius: 9px;
    font-family: monospace;
    font-size: 14px;
    line-height: 1.6;
}
h3 { margin-bottom: 8px; }
pre {
    min-height: 100px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    padding: 14px;
    background: #090d16;
    border: 1px solid #34415b;
    border-radius: 9px;
    color: #b8e6ca;
}
.status { color: #9eacc5; font-size: 13px; }
footer {
    padding: 20px;
    text-align: center;
    color: #8997af;
}
</style>
</head>
<body>
<header>
    <h1>SamPython</h1>
    <p>Python Development Environment · Version 1.0.0</p>
</header>

<main>
    <h3>Python Code Editor</h3>

    <div class="toolbar">
        <button onclick="runCode()">▶ Run Code</button>
        <button class="secondary" onclick="clearOutput()">
            Clear Output
        </button>
        <button class="secondary" onclick="resetCode()">
            Reset
        </button>
    </div>

    <textarea id="editor" spellcheck="false">print("Hello from SamPython!")

for number in range(1, 6):
    print("Number:", number)
</textarea>

    <h3>Output</h3>
    <pre id="output">Ready to run Python code.</pre>

    <p class="status" id="status">SamPython is ready.</p>
</main>

<footer>
    SamPython · Created by Sam Bahadur Thapa
</footer>

<script>
const editor = document.getElementById("editor");
const output = document.getElementById("output");
const statusText = document.getElementById("status");

async function runCode() {
    statusText.textContent = "Running Python...";
    output.textContent = "";

    try {
        const response = await fetch("/run", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                code: editor.value
            })
        });

        const data = await response.json();

        output.textContent =
            (data.stdout || "") +
            (data.stderr ? "\n" + data.stderr : "");

        if (!output.textContent) {
            output.textContent = "Program finished without output.";
        }

        statusText.textContent =
            data.timed_out ? "Execution timed out." :
            "Exit code: " + data.returncode;

    } catch (error) {
        output.textContent = String(error);
        statusText.textContent = "Connection error.";
    }
}

function clearOutput() {
    output.textContent = "";
    statusText.textContent = "Output cleared.";
}

function resetCode() {
    editor.value =
        'print("Hello from SamPython!")\n\n' +
        'for number in range(1, 6):\n' +
        '    print("Number:", number)';
    statusText.textContent = "Editor reset.";
}
</script>
</body>
</html>
"""


class SamPythonHandler(BaseHTTPRequestHandler):
    """HTTP handler for SamPython GUI."""

    server_version = "SamPython/1.0"

    def send_json(self, data, status=200):
        payload = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/":
            body = PAGE.encode("utf-8")

            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
            )
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        elif self.path == "/health":
            self.send_json({
                "name": "SamPython",
                "version": "1.0.0",
                "python": sys.version.split()[0],
                "status": "running"
            })

        else:
            self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        if urlparse(self.path).path != "/run":
            self.send_json({"error": "Not found"}, 404)
            return

        origin = self.headers.get("Origin")

        if origin:
            parsed = urlparse(origin)

            if (
                parsed.hostname not in ("127.0.0.1", "localhost")
                or parsed.port != self.server.server_port
            ):
                self.send_json({"error": "Invalid origin"}, 403)
                return

        try:
            length = int(self.headers.get("Content-Length", "0"))

            if length < 1 or length > 20000:
                self.send_json({"error": "Invalid request size"}, 413)
                return

            request = json.loads(self.rfile.read(length))
            source = request.get("code")

            if not isinstance(source, str):
                self.send_json({"error": "Code must be text"}, 400)
                return

            if len(source) > 20000:
                self.send_json({"error": "Code is too long"}, 413)
                return

            with tempfile.TemporaryDirectory(
                prefix="sampython_"
            ) as directory:

                script = directory + "/main.py"

                with open(
                    script, "w", encoding="utf-8"
                ) as file:
                    file.write(source)

                try:
                    result = subprocess.run(
                        [sys.executable, "-I", script],
                        cwd=directory,
                        capture_output=True,
                        text=True,
                        timeout=5,
                        check=False
                    )

                    self.send_json({
                        "stdout": result.stdout,
                        "stderr": result.stderr,
                        "returncode": result.returncode,
                        "timed_out": False
                    })

                except subprocess.TimeoutExpired as error:
                    stdout = error.stdout or ""
                    stderr = error.stderr or ""

                    if isinstance(stdout, bytes):
                        stdout = stdout.decode(
                            "utf-8", errors="replace"
                        )

                    if isinstance(stderr, bytes):
                        stderr = stderr.decode(
                            "utf-8", errors="replace"
                        )

                    self.send_json({
                        "stdout": stdout,
                        "stderr": stderr,
                        "returncode": None,
                        "timed_out": True
                    })

        except (ValueError, json.JSONDecodeError):
            self.send_json({"error": "Invalid request"}, 400)

        except Exception as error:
            self.send_json({
                "error": str(error)
            }, 500)

    def log_message(self, format, *args):
        print("[SamPython]", format % args)


def start_server(port=8765):
    """Start the local SamPython web interface."""

    if not 1024 <= port <= 65535:
        raise ValueError("Port must be between 1024 and 65535.")

    server = HTTPServer(
        ("127.0.0.1", port),
        SamPythonHandler
    )

    print("\n================================")
    print("       SAM PYTHON GUI")
    print("================================")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Address: http://127.0.0.1:{port}")
    print("Press CTRL+C to stop.")
    print("================================\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSamPython stopped.")
    finally:
        server.server_close()
