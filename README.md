# AI-Powered Document & Multimedia Q&A Web Application

An advanced full-stack RAG (Retrieval-Augmented Generation) platform that allows users to interact with PDFs, Audio, and Video files using AI.

## 🚀 Features
- **Multimedia Processing:** Supports PDF, MP4, MOV, MP3, and WAV.
- **Automated Transcription:** Powered by Groq Whisper-large-v3.
- **Intelligent Q&A:** Llama 3.1 8B via Groq for lightning-fast responses.
- **Semantic Search:** Local embeddings using `all-MiniLM-L6-v2` and ChromaDB.
- **Interactive Multimedia:** One-click summarization and "Sync Player" functionality to jump to specific timestamps.

## 🛠️ Tech Stack
- **Frontend:** React, Tailwind CSS, Lucide-React, Axios.
- **Backend:** FastAPI (Python), MoviePy, PyMuPDF.
- **Database:** ChromaDB (Vector Store).
- **Infrastructure:** Docker, Docker Compose, GitHub Actions.

## ⚙️ Setup & Running

### 1. Environment Variables
Create a `.env` file in the root directory:
```env
GROQ_API_KEY=your_groq_api_key_here
2. Run with Docker (Recommended)
code
Bash
docker compose up --build
Access the UI at http://localhost:5173 and API at http://localhost:8000.
3. Running Tests
To verify the 94% coverage:
code
Bash
cd backend
pytest --cov=app tests/

📝 Assignment Requirements Checklist

PDF/Audio/Video Uploads

AI Chatbot Interaction

Content Summarization

Topic Timestamp Extraction

"Play" button for relevant portions

90%+ Automated Test Coverage

Dockerization & CI/CD Pipeline