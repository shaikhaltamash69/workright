"""Local OCR and PDF text-layer reading. Document bytes are never sent to a service."""
from dataclasses import dataclass, replace
import inspect
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from statistics import mean
from typing import Any, List, Literal, Optional, Protocol, Sequence, Tuple, Union

from pydantic import BaseModel, Field


_MIN_TEXT_LAYER_CHARS = 20
_PDF_RENDER_SCALE = 2.0
_LOW_OCR_CONFIDENCE_THRESHOLD = 0.75
DEFAULT_LANGUAGES = ("en", "ar")


@dataclass(frozen=True)
class OcrLine:
    text: str
    confidence: float
    page: int
    bbox: Any


class OcrEngine(Protocol):
    def read(self, image_path_or_array: Any, languages: Sequence[str]) -> List[OcrLine]: ...


class ExtractedDocument(BaseModel):
    pages: List[str] = Field(default_factory=list)
    source: Literal["text_layer", "ocr", "mixed"]
    mean_confidence: Optional[float] = None
    warnings: List[str] = Field(default_factory=list)
    # Private geometry feeds local layout masking; it is excluded from serialization and repr.
    ocr_lines: List[List[Any]] = Field(default_factory=list, exclude=True, repr=False)
    page_sizes: List[Optional[Tuple[int, int]]] = Field(default_factory=list, exclude=True, repr=False)


class PaddleOcrEngine:
    """PaddleOCR adapter that isolates v2 ``ocr`` and v3 ``predict`` APIs."""

    def __init__(self, use_gpu: bool = True):
        # Heavy optional dependencies are imported only when OCR is actually needed.
        import paddle
        import paddleocr

        self._paddle = paddle
        self._paddleocr = paddleocr
        try:
            self._api_major = int(version("paddleocr").split(".", 1)[0])
        except (PackageNotFoundError, ValueError):
            self._api_major = int(str(getattr(paddleocr, "__version__", "2")).split(".", 1)[0])
        self._use_gpu = bool(use_gpu and self._gpu_is_available(paddle))
        self._models = {}

    @staticmethod
    def _gpu_is_available(paddle_module) -> bool:
        try:
            compiled = bool(paddle_module.is_compiled_with_cuda())
            devices = int(paddle_module.device.cuda.device_count())
            return compiled and devices > 0
        except Exception:
            return False

    def _model(self, language: str):
        if language not in ("en", "ar"):
            raise ValueError("PaddleOcrEngine supports only 'en' and 'ar' languages")
        if language not in self._models:
            constructor = self._paddleocr.PaddleOCR
            parameters = inspect.signature(constructor).parameters
            kwargs = {"lang": language}
            if "device" in parameters or self._api_major >= 3:
                kwargs["device"] = "gpu:0" if self._use_gpu else "cpu"
            elif "use_gpu" in parameters:
                kwargs["use_gpu"] = self._use_gpu
            if "show_log" in parameters:
                kwargs["show_log"] = False
            if "use_angle_cls" in parameters:
                kwargs["use_angle_cls"] = True
            self._models[language] = constructor(**kwargs)
        return self._models[language]

    @staticmethod
    def _as_dict(item):
        if isinstance(item, dict):
            return item.get("res", item)
        payload = getattr(item, "json", None)
        if callable(payload):
            payload = payload()
        if isinstance(payload, dict):
            return payload.get("res", payload)
        return None

    @classmethod
    def _parse_v3(cls, result, page: int) -> List[OcrLine]:
        lines = []
        for item in result or []:
            data = cls._as_dict(item)
            if data is None:
                continue
            texts = data.get("rec_texts", [])
            scores = data.get("rec_scores", [])
            boxes = data.get("rec_polys", data.get("dt_polys", []))
            for index, text in enumerate(texts):
                score = float(scores[index]) if index < len(scores) else 0.0
                box = boxes[index] if index < len(boxes) else ()
                lines.append(OcrLine(str(text), score, page, box))
        return lines

    @staticmethod
    def _parse_v2(result, page: int) -> List[OcrLine]:
        lines = []

        def visit(node):
            if node is None:
                return
            if hasattr(node, "tolist"):
                node = node.tolist()
            if isinstance(node, (list, tuple)):
                if len(node) >= 2 and isinstance(node[1], (list, tuple)) and len(node[1]) >= 2 and isinstance(node[1][0], str):
                    bbox, text_score = node[0], node[1]
                    lines.append(OcrLine(str(text_score[0]), float(text_score[1]), page, bbox))
                else:
                    for child in node:
                        visit(child)

        visit(result)
        return lines

    def read(self, image_path_or_array: Any, languages: Sequence[str] = DEFAULT_LANGUAGES) -> List[OcrLine]:
        lines = []
        input_value = str(image_path_or_array) if isinstance(image_path_or_array, Path) else image_path_or_array
        for language in dict.fromkeys(languages):
            model = self._model(language)
            if hasattr(model, "predict"):
                parsed = self._parse_v3(model.predict(input_value), 1)
            elif hasattr(model, "ocr"):
                try:
                    result = model.ocr(input_value, cls=True)
                except TypeError:
                    result = model.ocr(input_value)
                parsed = self._parse_v2(result, 1)
            else:
                raise RuntimeError("Installed PaddleOCR model exposes neither predict() nor ocr()")
            lines.extend(parsed)
        return _deduplicate_lines(lines)


def _line_order(line: OcrLine):
    box = line.bbox
    try:
        points = box.tolist() if hasattr(box, "tolist") else box
        y = min(float(point[1]) for point in points)
        x = min(float(point[0]) for point in points)
        return (y, x)
    except (TypeError, ValueError, IndexError):
        return (float(line.page), 0.0)


def _box_bounds(box):
    try:
        points = box.tolist() if hasattr(box, "tolist") else box
        if points and isinstance(points[0], (int, float)):
            points = ((points[0], points[1]), (points[2], points[3]))
        xs = [float(point[0]) for point in points]
        ys = [float(point[1]) for point in points]
        return min(xs), min(ys), max(xs), max(ys)
    except (TypeError, ValueError, IndexError):
        return None


def _overlap_ratio(first, second) -> float:
    a, b = _box_bounds(first), _box_bounds(second)
    if a is None or b is None:
        return 0.0
    intersection = max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    smaller_area = min(area_a, area_b)
    return intersection / smaller_area if smaller_area else 0.0


def _deduplicate_lines(lines: Sequence[OcrLine]) -> List[OcrLine]:
    """Collapse same-language-model text at overlapping positions, retaining the best score."""
    ordered = sorted(lines, key=lambda line: (-line.confidence, _line_order(line)))
    kept = []
    for line in ordered:
        normalized = " ".join(line.text.casefold().split())
        duplicate = any(
            normalized == " ".join(other.text.casefold().split())
            and line.page == other.page
            and _overlap_ratio(line.bbox, other.bbox) >= 0.5
            for other in kept
        )
        if not duplicate:
            kept.append(line)
    return sorted(kept, key=_line_order)


def _get_engine(engine: Optional[OcrEngine]) -> OcrEngine:
    return engine if engine is not None else PaddleOcrEngine()


def _lines_text(lines: Sequence[OcrLine]) -> str:
    return "\n".join(line.text.strip() for line in sorted(lines, key=_line_order) if line.text.strip())


class TextLayerReader:
    """Read searchable PDF text and OCR pages with little or no text layer."""

    def __init__(self, min_text_chars: int = _MIN_TEXT_LAYER_CHARS, render_scale: float = _PDF_RENDER_SCALE):
        self.min_text_chars = min_text_chars
        self.render_scale = render_scale

    def read(self, path: Union[str, Path], engine: Optional[OcrEngine] = None,
             languages: Sequence[str] = DEFAULT_LANGUAGES) -> ExtractedDocument:
        from pypdf import PdfReader

        pdf_path = Path(path)
        reader = PdfReader(str(pdf_path))
        pdfium_document = None
        pages = []
        confidences = []
        used_text = False
        used_ocr = False
        warnings = []
        active_engine = engine
        ocr_lines_by_page = []
        page_sizes = []

        try:
            for page_index, pdf_page in enumerate(reader.pages):
                text = (pdf_page.extract_text() or "").strip()
                if len("".join(text.split())) >= self.min_text_chars:
                    pages.append(text)
                    used_text = True
                    ocr_lines_by_page.append([])
                    page_sizes.append(None)
                    continue

                used_ocr = True
                if active_engine is None:
                    active_engine = _get_engine(None)
                if pdfium_document is None:
                    import pypdfium2 as pdfium
                    pdfium_document = pdfium.PdfDocument(str(pdf_path))
                bitmap = pdfium_document[page_index].render(scale=self.render_scale)
                image = bitmap.to_numpy()
                if getattr(image, "ndim", 0) == 3 and image.shape[2] == 4:
                    image = image[:, :, :3]
                lines = active_engine.read(image, languages)
                lines = [replace(line, page=page_index + 1) for line in lines]
                pages.append(_lines_text(lines))
                confidences.extend(line.confidence for line in lines)
                ocr_lines_by_page.append(lines)
                page_sizes.append((int(image.shape[1]), int(image.shape[0])))
        finally:
            if pdfium_document is not None:
                pdfium_document.close()
        if used_text and used_ocr:
            source = "mixed"
        elif used_ocr:
            source = "ocr"
        else:
            source = "text_layer"
        return _document_result(pages, source, confidences, warnings, ocr_lines_by_page, page_sizes)


def _document_result(pages: List[str], source: str, confidences: List[float], warnings: List[str],
                     ocr_lines: Optional[List[List[OcrLine]]] = None,
                     page_sizes: Optional[List[Optional[Tuple[int, int]]]] = None) -> ExtractedDocument:
    average = mean(confidences) if confidences else None
    if average is not None and average < _LOW_OCR_CONFIDENCE_THRESHOLD:
        warnings.append("numbers may be misread; confirm with the worker")
    if not any(page.strip() for page in pages):
        warnings.append("No readable text was found in the document.")
    return ExtractedDocument(
        pages=pages, source=source, mean_confidence=average, warnings=warnings,
        ocr_lines=ocr_lines or [], page_sizes=page_sizes or [],
    )


def extract_document(path: Union[str, Path], engine: Optional[OcrEngine] = None) -> ExtractedDocument:
    """Extract local text from a PDF or run local OCR for an image."""
    source_path = Path(path)
    if source_path.suffix.lower() == ".pdf":
        return TextLayerReader().read(source_path, engine=engine)
    active_engine = _get_engine(engine)
    lines = active_engine.read(source_path, DEFAULT_LANGUAGES)
    size = None
    try:
        from PIL import Image
        with Image.open(source_path) as image:
            size = image.size
    except (OSError, ValueError):
        pass
    return _document_result([_lines_text(lines)], "ocr", [line.confidence for line in lines], [], [lines], [size])
