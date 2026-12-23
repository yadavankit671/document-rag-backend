from app.services.document_service import DocumentService


def test_fixed_chunking_has_overlap():
    chunks = DocumentService.fixed_chunking("abcdefghij", chunk_size=6, overlap=2)
    assert chunks == ["abcdef", "efghij"]


def test_extract_text_from_txt():
    assert DocumentService.extract_text("notes.txt", b"hello\nworld") == "hello\nworld"


def test_rejects_unsupported_file_type():
    try:
        DocumentService.extract_text("notes.docx", b"content")
    except ValueError as exc:
        assert "PDF and TXT" in str(exc)
    else:
        raise AssertionError("unsupported file type was accepted")
