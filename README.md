# PDF Tool with Local LLM Integration

This project is a **PDF analysis tool** that allows users to upload a PDF, extract its text, and analyze it using a **local LLM model** running in LM Studio (or any OpenAI-compatible local model server).  
It supports **streaming token responses** and can work with both `/chat/completions` and `/completions` endpoints.

---

## 📂 File Structure

```
PDF_tool/
│
├── app.py                # Flask backend server (proxy + PDF analyzer)
├── requirements.txt      # Python dependencies
│
├── templates/
│   └── index.html        # Frontend HTML with file upload + UI
│
├── static/
│   ├── app.js            # Frontend JavaScript (handles streaming & UI logic)
│   └── style.css         # Basic styling
│
└── README.md             # Project documentation
```

---

## 🛠️ Technology & Software Used

- **Python 3.9+**
  - Flask (backend API server)
  - PyPDF2 (PDF text extraction)
  - Requests (for calling local LLM API)
- **JavaScript (Vanilla JS)** for frontend
  - Fetch API + ReadableStream for streaming tokens
- **HTML + CSS** (basic UI)
- **LM Studio** (or any OpenAI-compatible LLM server exposing `/v1` API)
  - Supports `.gguf` models like Zephyr, Deepseek, CodeLlama, OpenAI-20B, etc.

---

## 🚀 Deployment / Running Steps

### 1. Install dependencies
```bash
python -m venv venv
source venv/bin/activate   # (on Windows: venv\Scripts\activate)
pip install -r requirements.txt
```

### 2. Start LM Studio server
- Open LM Studio
- Go to **Developer → Server → Start Server**
- Default URL: `http://127.0.0.1:1234/v1`
- Verify it works:
```bash
curl http://127.0.0.1:1234/v1/models
```

### 3. Configure environment (optional)
You can override defaults using env vars:
```bash
export MODEL_ENDPOINT="http://127.0.0.1:1234/v1"
export MODEL_KEY="your_key_if_required"
export MODEL_MODE="chat"       # default: chat, options: chat | completion
export MODEL_TIMEOUT=120
export MODEL_RETRIES=3
```

### 4. Run Flask server
```bash
python app.py
```

By default it runs at:  
👉 `http://127.0.0.1:5000`

### 5. Open the UI
Go to `http://127.0.0.1:5000` in your browser.

- Upload a PDF
- Select a **model** (auto-fetched from LM Studio)
- Select **Mode** (`Chat` vs `Completion`)
- Click **Analyze** → tokens will stream live into the output box

---

## 🧪 Testing with curl

### Chat mode
```bash
curl http://127.0.0.1:1234/v1/chat/completions   -H "Content-Type: application/json"   -d '{
        "model": "zephyr-7b-beta",
        "messages": [{"role": "user", "content": "Hello from curl!"}],
        "stream": true
      }'
```

### Completion mode
```bash
curl http://127.0.0.1:1234/v1/completions   -H "Content-Type: application/json"   -d '{
        "model": "codellama-13b-instruct",
        "prompt": "Hello from curl!",
        "stream": true
      }'
```

---

## ✅ Features

- PDF upload + text extraction
- Model selection from LM Studio
- Streaming token output in browser
- Supports both **chat** and **completion** endpoints
- Error handling + retries for robustness

---

## 🔮 Future Improvements

- Add **chunked PDF summarization** for very large files
- Support **structured JSON outputs** from models
- Add **Dockerfile** for easy containerized deployment (optional)
