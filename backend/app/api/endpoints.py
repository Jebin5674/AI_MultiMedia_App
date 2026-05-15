from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.audio_service import extract_audio
from app.services.groq_service import transcribe_audio
from app.services.pdf_service import extract_text_from_pdf
from app.services.vector_service import save_to_vector_db, save_segments_to_db
import shutil
import os

from app.services.vector_service import search_vectors
from app.services.groq_service import client as groq_client

from pydantic import BaseModel

from app.services.vector_service import search_vectors, get_all_text_for_file

from app.core.config import settings

class ChatRequest(BaseModel):
    question: str

router = APIRouter()

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    temp_dir = "temp_storage"
    os.makedirs(temp_dir, exist_ok=True)
    file_path = os.path.join(temp_dir, file.filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        if file.filename.endswith(('.mp4', '.mkv', '.mov', '.mp3', '.wav', '.m4a')):
            # Multimedia processing
            if file.filename.endswith(('.mp4', '.mkv', '.mov')):
                audio_path = extract_audio(file_path)
                segments = transcribe_audio(audio_path)
                os.remove(audio_path)
            else:
                segments = transcribe_audio(file_path)
            
            # Save to Vector DB with timestamps
            save_segments_to_db(segments, file.filename)
            return {"message": "Multimedia processed and indexed", "filename": file.filename}

        elif file.filename.endswith('.pdf'):
            # PDF processing
            text = extract_text_from_pdf(file_path)
            save_to_vector_db(text, {"file_name": file.filename, "type": "pdf"})
            return {"message": "PDF processed and indexed", "filename": file.filename}

        else:
            raise HTTPException(status_code=400, detail="Unsupported file type")

    except HTTPException as e:
        raise e  # If it's already an HTTPException (like our 400), just let it go through
    except Exception as e:
        print(f"Upload Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
            
@router.post("/chat")
async def chat(request: ChatRequest):
    question = request.question
    
    # 1. Search DB for relevant context
    results = search_vectors(question)
    
    # Check if we actually found anything
    if not results or not results['documents'] or not results['documents'][0]:
        return {"answer": "I don't have enough information about that file yet. Please make sure the upload was successful."}

    # 2. Build formatted context
    formatted_context = ""
    for i, doc in enumerate(results['documents'][0]):
        meta = results['metadatas'][0][i]
        # Cleanly extract time for Video or Audio
        start_time = meta.get('start', 'N/A')
        time_tag = f"[Time: {start_time}] " if start_time != 'N/A' else ""
        formatted_context += f"{time_tag}{doc}\n"

    # 3. Call Groq
    try:
        completion = groq_client.chat.completions.create(
            model=settings.MODEL_NAME, # Should be llama-3.1-8b-instant
            messages=[
                {"role": "system", "content": "You are a helpful assistant. Use the context and any provided timestamps [MM:SS] to answer correctly."},
                {"role": "user", "content": f"Context:\n{formatted_context}\n\nQuestion: {question}"}
            ]
        )
        return {"answer": completion.choices[0].message.content}
    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Chat Error: {e}")
        # Change this to raise an HTTPException so the test can catch a 500
        raise HTTPException(status_code=500, detail=f"Groq Crash: {str(e)}")


@router.post("/summarize")
async def summarize(file_name: str):
    # Use the helper instead of collection.get
    results = get_all_text_for_file(file_name)
    
    if not results or not results['documents']:
        raise HTTPException(status_code=404, detail="File content not found in database.")

    # Combine text
    full_text = "\n".join(results['documents'][:15]) 

    try:
        completion = groq_client.chat.completions.create(
            model=settings.MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are an expert summarizer. Provide a clear, bulleted summary of the provided text."},
                {"role": "user", "content": f"Please summarize this content:\n{full_text}"}
            ]
        )
        return {"summary": completion.choices[0].message.content}
    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Summary Error: {e}")
        raise HTTPException(status_code=500, detail="AI failed to generate summary.")



@router.post("/extract-topics")
async def extract_topics(file_name: str):
    results = get_all_text_for_file(file_name)
    
    if not results or not results['documents']:
        raise HTTPException(status_code=404, detail="File content not found.")

    # Format transcript with timestamps
    content_with_time = ""
    for i, doc in enumerate(results['documents'][:20]):
        meta = results['metadatas'][i]
        start = meta.get('start', '0')
        content_with_time += f"[{start}] {doc}\n"

    try:
        completion = groq_client.chat.completions.create(
            model=settings.MODEL_NAME,
            messages=[
                {"role": "system", "content": "Analyze the transcript. List 3-5 main topics with their timestamps in [MM:SS] format."},
                {"role": "user", "content": f"Transcript:\n{content_with_time}"}
            ]
        )
        return {"topics": completion.choices[0].message.content}
    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Topics Error: {e}")
        raise HTTPException(status_code=500, detail="AI failed to extract topics.")
    