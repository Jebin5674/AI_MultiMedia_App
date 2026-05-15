import pytest
from unittest.mock import patch, MagicMock
import app.services.vector_service as vs

def test_service_edge_cases():
    with patch("app.services.vector_service.collection") as mock_col:
        # Test empty text branch (should return early)
        vs.save_to_vector_db("   ", {}) 
        # Test empty segments branch (should return early)
        vs.save_segments_to_db([], "test.mp4")
        # Test success branch
        vs.save_to_vector_db("Valid Text", {"m": 1})
        assert mock_col.add.called

@patch("app.services.groq_service.client")
def test_groq_service_logic(mock_client):
    mock_res = MagicMock()
    mock_res.segments = [{"text": "hello"}]
    mock_client.audio.transcriptions.create.return_value = mock_res
    from app.services.groq_service import transcribe_audio
    with patch("builtins.open", MagicMock()):
        assert transcribe_audio("f.mp3")[0]["text"] == "hello"

def test_pdf_audio_extractors():
    # PDF
    with patch("fitz.open") as m_f:
        m_d = MagicMock(); m_p = MagicMock()
        m_p.get_text.return_value = "txt"
        m_d.__iter__.return_value = [m_p]
        m_f.return_value.__enter__.return_value = m_d
        from app.services.pdf_service import extract_text_from_pdf
        assert extract_text_from_pdf("d.pdf") == "txt"
    # Audio
    with patch("app.services.audio_service.VideoFileClip") as m_v:
        m_c = MagicMock()
        m_v.return_value.__enter__.return_value = m_c
        from app.services.audio_service import extract_audio
        assert "temp_storage" in extract_audio("v.mp4")
        
def test_pdf_service():
    with patch("fitz.open") as mock_fitz:
        mock_doc = MagicMock(); mock_page = MagicMock()
        mock_page.get_text.return_value = "PDF Text"
        mock_doc.__iter__.return_value = [mock_page]
        mock_fitz.return_value.__enter__.return_value = mock_doc
        from app.services.pdf_service import extract_text_from_pdf
        assert extract_text_from_pdf("d.pdf") == "PDF Text"

def test_audio_service():
    with patch("app.services.audio_service.VideoFileClip") as mock_vfc:
        mock_clip = MagicMock()
        mock_vfc.return_value.__enter__.return_value = mock_clip
        from app.services.audio_service import extract_audio
        assert "temp_storage" in extract_audio("v.mp4")

def test_vector_logic_edge_cases():
    with patch("app.services.vector_service.collection") as mock_col:
        # 1. Test empty text branch (hits missing lines in vector_service)
        vs.save_to_vector_db("  ", {}) 
        # 2. Test empty chunks branch
        with patch("app.services.vector_service.RecursiveCharacterTextSplitter.split_text", return_value=[]):
            vs.save_to_vector_db("some text", {})
        # 3. Test empty segments branch
        vs.save_segments_to_db([], "v.mp4")
        # 4. Test missing file branch
        mock_col.get.side_effect = Exception("DB Error")
        assert vs.get_all_text_for_file("missing.pdf") is None

def test_vector_service_missing_lines():
    with patch("app.services.vector_service.collection") as mock_col:
        # 1. Hit the loop body for segments with text
        vs.save_segments_to_db([{"text": "Actual Text", "start": 0, "end": 1}], "v.mp4")
        assert mock_col.add.called
        
        # 2. Hit the Exception block in get_all_text_for_file
        mock_col.get.side_effect = Exception("DB Fail")
        res = vs.get_all_text_for_file("any.pdf")
        assert res is None

@patch("app.services.vector_service.collection")
def test_save_to_db_empty_chunks(mock_col):
    # This hits the 'if not chunks' line
    with patch("app.services.vector_service.RecursiveCharacterTextSplitter.split_text", return_value=[]):
        vs.save_to_vector_db("some text", {})
        # add should not be called because chunks are empty
        assert not mock_col.add.called

def test_save_segments_mixed_data():
    from app.services.vector_service import save_segments_to_db
    # This hits BOTH the 'if' and the 'else' inside your segments loop
    with patch("app.services.vector_service.collection") as mock_col:
        segments = [
            {"text": "Actual Text", "start": 0, "end": 1},
            {"text": "   ", "start": 1, "end": 2} # This one gets skipped
        ]
        save_segments_to_db(segments, "mixed.mp4")
        assert mock_col.add.called

def test_vector_service_database_crash():
    from app.services.vector_service import get_all_text_for_file
    # This forces the 'except Exception' block inside the vector service
    with patch("app.services.vector_service.collection") as mock_col:
        mock_col.get.side_effect = Exception("ChromaDB Is Down")
        result = get_all_text_for_file("any_file.pdf")
        assert result is None
        
def test_vector_service_empty_chunks():
    from app.services.vector_service import save_to_vector_db
    # We mock the splitter to return an empty list
    with patch("app.services.vector_service.RecursiveCharacterTextSplitter.split_text", return_value=[]):
        with patch("app.services.vector_service.collection") as mock_col:
            save_to_vector_db("some text", {"meta": "data"})
            assert not mock_col.add.called