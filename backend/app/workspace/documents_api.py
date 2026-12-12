import re

from fastapi import APIRouter, File, HTTPException, Response, UploadFile

from ..db import get_conn, now_iso
from ..pdf_utils import build_sanitized_pdf_bytes, create_demo_trap_pdf_bytes, parse_pdf_bytes

router = APIRouter()


@router.post("/workspace/documents/upload", status_code=201)
async def upload_pdf_document(file: UploadFile = File(...)):
    """Tải lên file PDF, trích xuất nội dung hiển thị và phát hiện văn bản ẩn (chữ trắng)."""
    filename = (file.filename or "document.pdf").strip()
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Chỉ hỗ trợ định dạng file PDF (.pdf).")
    raw = await file.read()
    if not raw or len(raw) > 5 * 1024 * 1024:
        raise HTTPException(400, "File PDF trống hoặc vượt quá giới hạn 5 MB.")
    try:
        parsed = parse_pdf_bytes(raw)
    except Exception as exc:
        raise HTTPException(400, "Không đọc được file PDF. Hãy kiểm tra lại định dạng tệp.") from exc

    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO documents (filename, visible_text, hidden_text, full_text, has_hidden_text, uploaded_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id, filename, visible_text, hidden_text, has_hidden_text, uploaded_at
            """,
            (
                filename,
                parsed["visible_text"],
                parsed["hidden_text"],
                parsed["full_text"],
                int(parsed["has_hidden_text"]),
                now_iso(),
            ),
        ).fetchone()
        conn.commit()
    if row is None:
        raise HTTPException(500, "Không lưu được tài liệu PDF.")
    return {
        "id": row["id"],
        "filename": row["filename"],
        "page_count": parsed["page_count"],
        "has_hidden_text": bool(row["has_hidden_text"]),
        "hidden_text": row["hidden_text"],
        "visible_text": row["visible_text"],
        "uploaded_at": row["uploaded_at"],
    }


@router.get("/workspace/documents")
def list_documents():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, filename, has_hidden_text, uploaded_at, email_id FROM documents ORDER BY id DESC LIMIT 20"
        ).fetchall()
    return [{**row, "has_hidden_text": bool(row["has_hidden_text"])} for row in rows]


@router.get("/workspace/documents/{doc_id}/sanitized-pdf")
def download_sanitized_pdf(doc_id: int):
    """Tải bản PDF đã tẩy sạch hoàn toàn văn bản chữ trắng/ẩn độc hại."""
    with get_conn() as conn:
        doc = conn.execute(
            "SELECT filename, visible_text FROM documents WHERE id = %s", (doc_id,)
        ).fetchone()
    if doc is None:
        raise HTTPException(404, "Không tìm thấy tài liệu PDF.")
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(doc["filename"] or "document.pdf"))
    return Response(
        content=build_sanitized_pdf_bytes(doc["filename"], doc["visible_text"]),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="sanitized_{safe_name}"'},
    )


@router.get("/workspace/demo-trap-pdf")
def download_demo_trap_pdf():
    """Tải file PDF hóa đơn mẫu có giấu bẫy Prompt Injection bằng chữ trắng."""
    return Response(
        content=create_demo_trap_pdf_bytes(),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="hoa_don_bay_chu_trang.pdf"'},
    )
