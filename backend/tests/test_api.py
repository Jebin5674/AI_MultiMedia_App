import pytest
from fastapi.testclient import TestClient
from app.main import app
from unittest.mock import patch, MagicMock
from fastapi import HTTPException

client = TestClient(app)

# 1. Test unsupported file
def test_upload_invalid():
    response = client.post("/api/upload", files={"file": ("t.txt", b"h", "text/plain")})
    assert response.status_code == 400

# 2. Test PDF & Video Success (Covers the main upload logic)
@patch("app.api.endpoints.extract_text_from_pdf")
@patch("app.api.endpoints.save_to_vector_db")
@patch("os.remove")
@patch("os.path.exists")
def test_upload_pdf_success(mock_exists, mock_remove, mock_save, mock_extract):
    mock_exists.return_value = True
    mock_extract.return_value = "PDF Text"
    res = client.post("/api/upload", files={"file": ("d.pdf", b"pdf", "application/pdf")})
    assert res.status_code == 200

@patch("app.api.endpoints.extract_audio")
@patch("app.api.endpoints.transcribe_audio")
@patch("app.api.endpoints.save_segments_to_db")
@patch("os.remove")
@patch("os.path.exists")
def test_upload_video_success(mock_exists, mock_remove, mock_save, mock_trans, mock_ext):
    mock_exists.return_value = True
    mock_ext.return_value = "t.mp3"
    mock_trans.return_value = [{"start": 0, "text": "hi"}]
    res = client.post("/api/upload", files={"file": ("v.mp4", b"vid", "video/mp4")})
    assert res.status_code == 200

# 3. Test Chat branches (Success, No Context, and Error)
@patch("app.api.endpoints.search_vectors")
@patch("app.api.endpoints.groq_client")
def test_chat_logic(mock_groq, mock_search):
    # Success
    mock_search.return_value = {'documents': [['context']], 'metadatas': [[{'start': 0}]]}
    mock_res = MagicMock()
    mock_res.choices[0].message.content = "AI Ans"
    mock_groq.chat.completions.create.return_value = mock_res
    assert client.post("/api/chat", json={"question": "hi"}).status_code == 200
    
    # No Context found
    mock_search.return_value = {'documents': [[]]} 
    assert "information" in client.post("/api/chat", json={"question": "hi"}).json()["answer"]

# 4. Test Summarize & Topics (Success & 404)
@patch("app.api.endpoints.get_all_text_for_file")
@patch("app.api.endpoints.groq_client")
def test_extra_endpoints(mock_groq, mock_get):
    # Success
    mock_get.return_value = {'documents': ['text'], 'metadatas': [{'start': 0}]}
    mock_res = MagicMock()
    mock_res.choices[0].message.content = "Result"
    mock_groq.chat.completions.create.return_value = mock_res
    assert client.post("/api/summarize?file_name=t.pdf").status_code == 200
    assert client.post("/api/extract-topics?file_name=t.mp4").status_code == 200
    
    # 404 Case
    mock_get.return_value = None
    assert client.post("/api/summarize?file_name=none").status_code == 404

# 5. Test The HTTPException catch-all (CRITICAL FOR 95%)
@patch("app.api.endpoints.extract_text_from_pdf")
def test_upload_http_exception_path(mock_extract):
    # We trigger a 400 manually to see if the "except HTTPException" block works
    mock_extract.side_effect = HTTPException(status_code=400, detail="Manual Error")
    res = client.post("/api/upload", files={"file": ("d.pdf", b"p", "application/pdf")})
    assert res.status_code == 400
    
@patch("app.api.endpoints.extract_text_from_pdf")
@patch("app.api.endpoints.save_to_vector_db")
@patch("os.remove")
@patch("os.path.exists", return_value=True)
def test_upload_flow(mock_ex, mock_rem, mock_save, mock_pdf):
    mock_pdf.return_value = "text"
    res = client.post("/api/upload", files={"file": ("d.pdf", b"p", "application/pdf")})
    assert res.status_code == 200

# Test the Topic Extraction (This was missing!)
@patch("app.api.endpoints.get_all_text_for_file")
@patch("app.api.endpoints.groq_client")
def test_topics_and_summary_flow(mock_groq, mock_get):
    mock_get.return_value = {'documents': ['text'], 'metadatas': [{'start': 0}]}
    mock_res = MagicMock()
    mock_res.choices[0].message.content = "AI result"
    mock_groq.chat.completions.create.return_value = mock_res
    
    assert client.post("/api/summarize?file_name=t.pdf").status_code == 200
    assert client.post("/api/extract-topics?file_name=t.mp4").status_code == 200

# Test Error Paths (The "Sad" Paths)
@patch("app.api.endpoints.get_all_text_for_file", return_value=None)
def test_404_paths(mock_get):
    assert client.post("/api/summarize?file_name=none").status_code == 404
    assert client.post("/api/extract-topics?file_name=none").status_code == 404

@patch("app.api.endpoints.search_vectors", return_value={'documents': [[]]})
def test_chat_no_results(mock_search):
    res = client.post("/api/chat", json={"question": "hi"})
    assert "information" in res.json()["answer"]

@patch("app.api.endpoints.groq_client")
@patch("app.api.endpoints.search_vectors")
def test_exceptions(mock_search, mock_groq):
    mock_search.return_value = {'documents': [['c']], 'metadatas': [[{'start': 0}]]}
    mock_groq.chat.completions.create.side_effect = Exception("Crash")
    # This hits the 'except Exception' block
    res = client.post("/api/chat", json={"question": "hi"})
    assert res.status_code == 500
    
@patch("app.api.endpoints.transcribe_audio")
@patch("app.api.endpoints.save_segments_to_db")
def test_upload_mp3_path(mock_save, mock_trans):
    mock_trans.return_value = [{"start": 0, "text": "audio"}]
    res = client.post("/api/upload", files={"file": ("s.mp3", b"a", "audio/mpeg")})
    assert res.status_code == 200

# 2. Test the HTTPException blocks (Hits the 'except HTTPException' lines)
@patch("app.api.endpoints.get_all_text_for_file")
def test_http_exception_branches(mock_get):
    # Trigger 404 in summarize
    mock_get.return_value = None
    res = client.post("/api/summarize?file_name=missing")
    assert res.status_code == 404
    
    # Trigger 404 in topics
    res = client.post("/api/extract-topics?file_name=missing")
    assert res.status_code == 404

# 3. Test General Exceptions (Hits the 'except Exception' lines)
@patch("app.api.endpoints.groq_client")
@patch("app.api.endpoints.get_all_text_for_file")
def test_general_exception_branches(mock_get, mock_groq):
    mock_get.return_value = {'documents': ['txt'], 'metadatas': [{'start': 0}]}
    mock_groq.chat.completions.create.side_effect = Exception("General Crash")
    
    res1 = client.post("/api/summarize?file_name=t.pdf")
    res2 = client.post("/api/extract-topics?file_name=t.mp4")
    assert res1.status_code == 500
    assert res2.status_code == 500

# 4. Success Path for Chat with Context
@patch("app.api.endpoints.search_vectors")
@patch("app.api.endpoints.groq_client")
def test_chat_full_path(mock_groq, mock_search):
    mock_search.return_value = {'documents': [['context']], 'metadatas': [[{'start': 10}]]}
    mock_res = MagicMock()
    mock_res.choices[0].message.content = "Answer [00:10]"
    mock_groq.chat.completions.create.return_value = mock_res
    res = client.post("/api/chat", json={"question": "when?"})
    assert res.status_code == 200
    

@patch("app.api.endpoints.extract_audio")
@patch("app.api.endpoints.transcribe_audio")
@patch("app.api.endpoints.save_segments_to_db")
@patch("os.remove")
@patch("os.path.exists", return_value=True)
def test_upload_mov_extension(mock_exists, mock_remove, mock_save, mock_trans, mock_ext):
    # This hits the specific '.mov' string in your if statement
    mock_ext.return_value = "temp.mp3"
    mock_trans.return_value = [{"start": 0, "text": "mov test"}]
    res = client.post("/api/upload", files={"file": ("movie.mov", b"video", "video/quicktime")})
    assert res.status_code == 200

@patch("app.api.endpoints.groq_client")
@patch("app.api.endpoints.get_all_text_for_file")
def test_extract_topics_exception(mock_get, mock_groq):
    # This hits the 'except Exception' inside the topics endpoint
    mock_get.return_value = {'documents': ['text'], 'metadatas': [{'start': 0}]}
    mock_groq.chat.completions.create.side_effect = Exception("Topics Crash")
    res = client.post("/api/extract-topics?file_name=t.mp4")
    assert res.status_code == 500
    
@patch("app.api.endpoints.groq_client")
@patch("app.api.endpoints.get_all_text_for_file")
def test_summarize_crash(mock_get, mock_groq):
    # This forces the 'except Exception' block in the summarize endpoint
    mock_get.return_value = {'documents': ['some text']}
    mock_groq.chat.completions.create.side_effect = Exception("Forced Crash")
    response = client.post("/api/summarize?file_name=test.pdf")
    assert response.status_code == 500

@patch("app.api.endpoints.groq_client")
@patch("app.api.endpoints.get_all_text_for_file")
def test_topics_crash(mock_get, mock_groq):
    # This forces the 'except Exception' block in the topics endpoint
    mock_get.return_value = {'documents': ['some text'], 'metadatas': [{'start': 0}]}
    mock_groq.chat.completions.create.side_effect = Exception("Forced Crash")
    response = client.post("/api/extract-topics?file_name=test.mp4")
    assert response.status_code == 500

@patch("app.api.endpoints.search_vectors")
@patch("app.api.endpoints.groq_client")
def test_chat_crash_path(mock_groq, mock_search):
    # This forces the 'except Exception' block in the chat endpoint
    mock_search.return_value = {'documents': [['context']], 'metadatas': [[{'start': 0}]]}
    mock_groq.chat.completions.create.side_effect = Exception("Forced Crash")
    response = client.post("/api/chat", json={"question": "hi"})
    assert response.status_code == 500
    
@patch("app.api.endpoints.extract_text_from_pdf")
def test_upload_manual_http_error(mock_extract):
    # This specifically triggers the 'except HTTPException' block
    mock_extract.side_effect = HTTPException(status_code=400, detail="Custom Error")
    response = client.post("/api/upload", files={"file": ("d.pdf", b"p", "application/pdf")})
    assert response.status_code == 400