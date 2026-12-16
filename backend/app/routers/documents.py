from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from backend.app.routers.models import DocumentOut
from sqlalchemy.orm import Session
from backend.app.dependencies import get_current_user
from backend.app.services.db import crud
from backend.app.services.db.database import get_db
from backend.app.services.db import models
from backend.app.services.rag.chunking import chunk_pages
from backend.app.services.rag.extract import extract_pages
from backend.app.services.rate_limit import enforce
from backend.app.services.rag import store

router = APIRouter(prefix="/documents", tags=["Document"])

ALLOWED_EXTENSTIONS = (".pdf", ".txt", ".md")
MAX_BYTES = 10 * 1024 * 1024


@router.post("/", response_model=DocumentOut, status_code=201)
async def upload_doc(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user), file: UploadFile = File(...)):
    enforce(f"documents:{current_user.id}", 5, 60)
    name = file.filename or ""
    if not name.lower().endswith(ALLOWED_EXTENSTIONS):
        raise HTTPException(status_code=415,detail="ONLY PDF TEXT OR MARKDOWN ALLOWED")
    data = await file.read()
    if len(data)>MAX_BYTES:
        raise HTTPException(status_code=413, detail="File is too large")
    try:
        chunks = chunk_pages(extract_pages(data, name))
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    document_id = crud.add_document(db, current_user.id, name)
    document_id = crud.finish_documents(db, document_id, current_user.id, len(chunks))
    store.add_chunks(current_user.id,document_id,chunks)
    document = crud.get_document(db,current_user.id,document_id)
    return DocumentOut(
        id = document_id,
        filename=document.filename,
        status=document.status,
        num_chunks=document.num_chunks
    )
