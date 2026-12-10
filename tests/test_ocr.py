import socket

import pytest

from app.intake.ocr import OcrLine, extract_document


class FakeOcrEngine:
    def __init__(self, lines=None):
        self.lines = lines or [OcrLine(text="Synthetic wage 3500", confidence=0.99, page=1, bbox=(0, 0, 10, 10))]
        self.calls = []

    def read(self, image_path_or_array, languages):
        self.calls.append((image_path_or_array, languages))
        return self.lines


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def blocked_socket(*args, **kwargs):
        raise AssertionError("network access is forbidden in intake tests")

    monkeypatch.setattr(socket, "socket", blocked_socket)


def _pdf_bytes(pages):
    """Create a tiny text PDF without reportlab or external files."""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        None,
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    page_ids = []
    for text in pages:
        page_id = len(objects) + 1
        content_id = page_id + 1
        page_ids.append(page_id)
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>".encode()
        )
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").encode("ascii")
        stream = b"BT /F1 12 Tf 20 250 Td (" + escaped + b") Tj ET"
        objects.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
    kids = b" ".join(f"{page_id} 0 R".encode() for page_id in page_ids)
    objects[1] = b"<< /Type /Pages /Kids [" + kids + b"] /Count " + str(len(page_ids)).encode() + b" >>"
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{index} 0 obj\n".encode() + body + b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode())
    return bytes(output)


def test_image_uses_fake_engine_and_reports_confidence(tmp_path, monkeypatch):
    image = tmp_path / "synthetic.png"
    image.write_bytes(b"synthetic image input for fake OCR")
    engine = FakeOcrEngine()
    result = extract_document(image, engine=engine)
    assert result.source == "ocr"
    assert result.pages == ["Synthetic wage 3500"]
    assert result.mean_confidence == pytest.approx(0.99)
    assert engine.calls and engine.calls[0][1] == ("en", "ar")


def test_low_ocr_confidence_adds_worker_confirmation_warning(tmp_path):
    image = tmp_path / "synthetic.png"
    image.write_bytes(b"synthetic image input")
    engine = FakeOcrEngine([OcrLine(text="Wage 3500", confidence=0.2, page=1, bbox=())])
    result = extract_document(image, engine=engine)
    assert "numbers may be misread; confirm with the worker" in result.warnings


def test_pdf_with_text_layer_is_read_without_ocr_or_network(tmp_path, monkeypatch):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(_pdf_bytes(["Synthetic contract wage 3500 and article 51"]))
    engine = FakeOcrEngine()
    result = extract_document(path, engine=engine)
    assert result.source == "text_layer"
    assert "Synthetic contract wage 3500" in result.pages[0]
    assert not engine.calls
    assert result.mean_confidence is None


def test_pdf_sparse_page_uses_fake_ocr_engine(tmp_path):
    path = tmp_path / "sparse.pdf"
    path.write_bytes(_pdf_bytes([""]))
    engine = FakeOcrEngine([OcrLine(text="Scanned text", confidence=0.95, page=1, bbox=())])
    result = extract_document(path, engine=engine)
    assert result.source == "ocr"
    assert result.pages == ["Scanned text"]
    assert engine.calls


def test_mixed_pdf_tracks_text_and_ocr_sources(tmp_path):
    path = tmp_path / "mixed.pdf"
    path.write_bytes(_pdf_bytes(["Synthetic searchable page with enough text", ""]))
    engine = FakeOcrEngine([OcrLine(text="Scanned second page", confidence=0.95, page=2, bbox=())])
    result = extract_document(path, engine=engine)
    assert result.source == "mixed"
    assert "Synthetic searchable page" in result.pages[0]
    assert result.pages[1] == "Scanned second page"


@pytest.mark.slow
def test_paddle_engine_can_be_imported_when_installed():
    pytest.importorskip("paddleocr")
    pytest.importorskip("paddle")
    from app.intake.ocr import PaddleOcrEngine

    engine = PaddleOcrEngine(use_gpu=False)
    assert engine._use_gpu is False


def test_paddle_v2_result_parser():
    from app.intake.ocr import PaddleOcrEngine

    result = [[[[[0, 0], [10, 0], [10, 5], [0, 5]], ("Synthetic OCR", 0.91)]]]
    lines = PaddleOcrEngine._parse_v2(result, page=1)
    assert len(lines) == 1
    assert lines[0].text == "Synthetic OCR"
    assert lines[0].confidence == 0.91


def test_paddle_v3_result_parser():
    from app.intake.ocr import PaddleOcrEngine

    result = [{"res": {"rec_texts": ["Synthetic OCR"], "rec_scores": [0.93], "rec_polys": [[[0, 0], [10, 0], [10, 5], [0, 5]]]}}]
    lines = PaddleOcrEngine._parse_v3(result, page=2)
    assert len(lines) == 1
    assert lines[0].text == "Synthetic OCR"
    assert lines[0].page == 2
    assert lines[0].confidence == 0.93


def test_duplicate_language_results_at_same_position_keep_best_confidence():
    from app.intake.ocr import _deduplicate_lines

    lines = [
        OcrLine("Monthly wage 3500", 0.91, 1, ((0, 0), (100, 0), (100, 20), (0, 20))),
        OcrLine("Monthly wage 3500", 0.97, 1, ((1, 1), (101, 1), (101, 21), (1, 21))),
    ]
    result = _deduplicate_lines(lines)
    assert len(result) == 1
    assert result[0].confidence == 0.97


def test_identical_text_at_different_positions_is_retained():
    from app.intake.ocr import _deduplicate_lines

    lines = [
        OcrLine("Monthly wage 3500", 0.91, 1, ((0, 0), (100, 0), (100, 20), (0, 20))),
        OcrLine("Monthly wage 3500", 0.97, 1, ((0, 100), (100, 100), (100, 120), (0, 120))),
    ]
    assert len(_deduplicate_lines(lines)) == 2
