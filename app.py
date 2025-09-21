from flask import Flask, request, jsonify, render_template, send_from_directory
import os, json, traceback, time
from werkzeug.utils import secure_filename
import requests
from PyPDF2 import PdfReader

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf"}

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# LM Studio / local LLM endpoint (OpenAI-compatible)
MODEL_ENDPOINT = os.environ.get("MODEL_ENDPOINT", "http://127.0.0.1:1234/v1")
MODEL_KEY = os.environ.get("MODEL_KEY", "")  # optional
TIMEOUT = int(os.environ.get("MODEL_TIMEOUT", "120"))  # seconds
RETRIES = int(os.environ.get("MODEL_RETRIES", "3"))

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/models", methods=["GET"])
def list_models():
    """Proxy to LM Studio /v1/models so the frontend can discover loaded models."""
    try:
        url = MODEL_ENDPOINT.rstrip("/") + "/models"
        headers = {}
        if MODEL_KEY:
            headers["Authorization"] = f"Bearer {MODEL_KEY}"
        resp = requests.get(url, headers=headers, timeout=5)
        return (resp.content, resp.status_code, resp.headers.items())
    except Exception as e:
        return jsonify({"error":"could not reach model server","detail":str(e)}), 502

@app.route("/analyze", methods=["POST"])
def analyze():
    """Upload PDF, extract text, and send to LM Studio for analysis."""
    try:
        if "file" not in request.files:
            return jsonify({"error":"no file part"}), 400
        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error":"no selected file"}), 400
        if not allowed_file(file.filename):
            return jsonify({"error":"file type not allowed"}), 400

        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(save_path)

        # Extract text from PDF (basic)
        reader = PdfReader(save_path)
        texts = []
        for p in reader.pages:
            try:
                texts.append(p.extract_text() or "")
            except Exception:
                continue
        full_text = "\n\n".join(texts).strip()

        if not full_text:
            return jsonify({"error":"could not extract text from PDF"}), 400

        # Build a concise prompt for analysis
        prompt = f"""
You are a helpful analyzer. Given the following PDF text, extract:
1) A short (1-2 sentence) summary.
2) Up to 8 key bullet points (concise).
3) Any suggested tags (comma-separated).
Return output as JSON with keys: summary, key_points (array), tags (array).

PDF_TEXT:
\"\"\"{full_text[:40000]}\"\"\"
"""
        # Prepare completion request (Chat completion preferred)
        model = request.form.get("model") or request.json.get("model") if request.is_json else request.form.get("model") or "gpt-4o-mini"
        payload = {
            "model": model,
            "messages": [{"role":"system","content":"You are an assistant that replies with JSON only."},
                         {"role":"user","content":prompt}],
            "max_tokens": 512,
            "temperature": 0.2,
            "stream": False
        }

        url = MODEL_ENDPOINT.rstrip("/") + "/chat/completions"
        headers = {"Content-Type":"application/json"}
        if MODEL_KEY:
            headers["Authorization"] = f"Bearer {MODEL_KEY}"

        last_exc = None
        for attempt in range(RETRIES):
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT)
                # If LM Studio returns a JSON body similar to OpenAI, parse it
                if resp.status_code >= 500:
                    last_exc = Exception(f"upstream {resp.status_code}: {resp.text}")
                    time.sleep(1 + attempt*2)
                    continue
                data = resp.json()
                # Try to extract assistant content
                content = None
                if "choices" in data:
                    # openai-style
                    for ch in data.get("choices", []):
                        msg = ch.get("message") or ch.get("delta") or {}
                        if isinstance(msg, dict):
                            content = msg.get("content") or content
                        elif isinstance(ch, dict) and ch.get("text"):
                            content = ch.get("text") or content
                elif "result" in data:
                    content = data.get("result")
                # If content is JSON string, parse
                parsed = None
                if content:
                    try:
                        parsed = json.loads(content)
                    except Exception:
                        # sometimes assistant wraps JSON in backticks or text - try to extract {...}
                        import re
                        m = re.search(r'(\{.*\})', content, re.S)
                        if m:
                            try:
                                parsed = json.loads(m.group(1))
                            except Exception:
                                parsed = {"raw": content}
                        else:
                            parsed = {"raw": content}
                else:
                    parsed = {"raw_response": data}

                return jsonify({
                    "ok": True,
                    "model_response": data,
                    "parsed": parsed,
                    "full_text": full_text
                }), 200

            except Exception as e:
                last_exc = e
                time.sleep(0.5 + attempt*1.5)
                continue

        return jsonify({"error":"request failed after retries", "detail": str(last_exc)}), 502

    except Exception as e:
        tb = traceback.format_exc()
        return jsonify({"error": str(e), "traceback": tb}), 500

# Serve static files (safer for some setups)
@app.route('/static/<path:path>')
def send_static(path):
    return send_from_directory('static', path)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
