# 🚀 Autonomous Business Analytics AI Platform

A production-ready, multi-agent AI platform that transforms raw business data and documents into actionable intelligence through natural language interaction.

![Platform](https://img.shields.io/badge/Platform-Multi--Agent%20AI-blue)
![Backend](https://img.shields.io/badge/Backend-FastAPI-green)
![Frontend](https://img.shields.io/badge/Frontend-React-61DAFB)
![LLM](https://img.shields.io/badge/LLM-OpenAI%20%7C%20Gemini-orange)

---

## ✨ Features

- **Multi-Agent Architecture** — Orchestrator, File Processor, Data Analyst, RAG Retrieval, Visualization, Recommendation agents
- **Automated EDA** — Summary stats, missing values, correlations, trends, anomaly detection
- **RAG Document Q&A** — PDF, DOCX, TXT with ChromaDB vector search
- **Interactive Charts** — Line, bar, doughnut, heatmap via Chart.js
- **AI Business Insights** — GPT-4o or Gemini powered recommendations
- **Persistent Sessions** — MongoDB chat history and analysis storage
- **Natural Language Interface** — Ask any question about your data

---

## 🗂️ Project Structure

```
autonomous-analytics-platform/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── orchestrator.py      # Central coordinator
│   │   │   ├── file_processor.py    # CSV/Excel/PDF/DOCX/TXT parser
│   │   │   ├── data_analyst.py      # Automated EDA engine
│   │   │   ├── retrieval_rag.py     # ChromaDB RAG pipeline
│   │   │   ├── visualization.py     # Chart.js JSON generator
│   │   │   └── recommendation.py   # LLM business insights
│   │   ├── routes/
│   │   │   ├── upload_routes.py     # POST /api/upload
│   │   │   └── query_routes.py      # POST /api/query, GET /api/history
│   │   ├── models/
│   │   │   └── mongo_models.py      # MongoDB schemas & operations
│   │   ├── utils/
│   │   │   ├── embedding_utils.py   # OpenAI embeddings + LLM factory
│   │   │   └── file_utils.py        # File I/O utilities
│   │   ├── config.py                # Pydantic settings
│   │   └── main.py                  # FastAPI app factory
│   ├── data/
│   │   ├── uploads/                 # Uploaded files (gitignored)
│   │   └── vector_store/            # ChromaDB persisted embeddings
│   ├── requirements.txt
│   ├── run.py
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── FileUploader.js      # Drag-and-drop upload
│   │   │   ├── ChatInterface.js     # AI chat with markdown
│   │   │   ├── ChartViewer.js       # Chart.js visualizations
│   │   │   └── RecommendationsPanel.js  # AI insights display
│   │   ├── pages/
│   │   │   └── Dashboard.js         # Main layout
│   │   ├── api.js                   # Axios API service
│   │   ├── App.js
│   │   └── index.js
│   └── package.json
└── README.md
```

---

## ⚙️ Prerequisites

- **Python 3.10+**
- **Node.js 18+** and **npm**
- **MongoDB** (local or MongoDB Atlas)
- **OpenAI API key** (or Gemini API key)

---

## 🛠️ Installation

### 1. Clone / Download the Project

```bash
cd autonomous-analytics-platform
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (macOS/Linux)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# Required: LLM Provider
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-actual-openai-key-here
OPENAI_MODEL=gpt-4o

# Required: MongoDB
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=analytics_platform

# Optional: ChromaDB (defaults work fine)
CHROMADB_PATH=./data/vector_store
UPLOAD_DIR=./data/uploads
```

> **Using Gemini instead?**
> ```env
> LLM_PROVIDER=gemini
> GEMINI_API_KEY=your-gemini-api-key
> ```

### 4. Frontend Setup

```bash
cd ../frontend
npm install
```

---

## 🚀 Running the Platform

### Start Backend

```bash
cd backend
source venv/bin/activate  # if not already active

python run.py
# OR
uvicorn app.main:app --reload --port 8000
```

Backend runs at: **http://localhost:8000**
API docs at: **http://localhost:8000/docs**

### Start Frontend

```bash
cd frontend
npm start
```

Frontend runs at: **http://localhost:3000**

---

## 📡 API Reference

### Upload File

```bash
curl -X POST http://localhost:8000/api/upload \
  -F "file=@sales_data.csv" \
  -F "session_id=my-session-123"
```

**Response:**
```json
{
  "success": true,
  "session_id": "my-session-123",
  "analysis_id": "analysis_abc123",
  "file_type": "structured",
  "result": {
    "summary": { "total_rows": 1000, "total_columns": 8 },
    "statistics": { ... },
    "charts": [ ... ],
    "recommendations": { ... }
  }
}
```

### Send Query

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the top performing products?",
    "session_id": "my-session-123"
  }'
```

**Response:**
```json
{
  "success": true,
  "answer": "Based on your data, the top 3 products by revenue are...",
  "charts": [ ... ],
  "query_type": "structured"
}
```

### Get Chat History

```bash
curl http://localhost:8000/api/history?session_id=my-session-123
```

### Get Analysis Result

```bash
curl http://localhost:8000/api/results/analysis_abc123
```

### Health Check

```bash
curl http://localhost:8000/health
```

---

## 📂 Supported File Types

| Type       | Extension | Processing |
|------------|-----------|------------|
| CSV Data   | `.csv`    | EDA + Charts |
| Excel      | `.xlsx`, `.xls` | EDA + Charts |
| PDF        | `.pdf`    | RAG + Q&A |
| Word Doc   | `.docx`   | RAG + Q&A |
| Text File  | `.txt`    | RAG + Q&A |

---

## 🤖 Agent Architecture

```
User Upload / Query
        ↓
   FastAPI Backend
        ↓
  Orchestrator Agent  ← detects intent, routes to agents
        ↓
  ┌─────┴──────┐
  │            │
  ▼            ▼
FileProcessor  [CSV/XLSX] → DataAnalystAgent → VisualizationAgent
               [PDF/DOCX] → RetrievalAgent  ↑
                                ↓            │
                         Embeddings stored   │
                         in ChromaDB         │
                                ↓            │
                    RecommendationAgent ──────┘
                                ↓
                     Structured Response
                  (answer + charts + insights)
```

---

## 🔧 Troubleshooting

**MongoDB Connection Error:**
```
# Install MongoDB locally: https://www.mongodb.com/try/download/community
# Or use MongoDB Atlas free tier and update MONGODB_URI
```

**OpenAI API Error:**
```
# Verify key in .env:
# OPENAI_API_KEY=sk-your-key
# Ensure billing is active on your OpenAI account
```

**ChromaDB Error:**
```bash
# Clear vector store and restart
rm -rf backend/data/vector_store
```

**Port already in use:**
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9
```

**CORS Error:**
```
# Ensure frontend URL is set in .env:
# FRONTEND_URL=http://localhost:3000
```

---

## 🚢 Production Deployment

1. Set `reload=False` in `run.py`
2. Use gunicorn: `gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker`
3. Build frontend: `npm run build` and serve with nginx
4. Use MongoDB Atlas for managed database
5. Use environment variables (not `.env` files) in production
6. Add rate limiting and authentication middleware

---

## 📄 License

MIT License — free to use, modify, and distribute.
