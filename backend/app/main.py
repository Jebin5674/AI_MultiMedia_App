from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import router
from dotenv import load_dotenv
import uvicorn  # Make sure this is imported

load_dotenv()

app = FastAPI(title="AI Multimedia Q&A")

# 1. Security Guard (CORS) - This MUST come before the router
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# 2. Rooms in the house (Router)
app.include_router(router, prefix="/api")

# 3. THE ENGINE (This starts the server and keeps it running)
if __name__ == "__main__":
    import uvicorn
    # CHANGE THIS LINE:
    print("Starting server on http://0.0.0.0:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)