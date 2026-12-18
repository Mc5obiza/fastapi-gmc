from backend.app.services.db import crud
from backend.app.services.rag.store import search
from backend.app.routers.models import Sources
MAX_DISTANCE = 0.7

def owned_filenames(db,user_id,document_ids):
    filename = {}
    for document_id in document_ids:
        document = crud.get_document(db,user_id,document_id)
        if document is None:
            raise LookupError("Document not found")
        filename[document_id] = document.filename
    return filename

def retrieve(user_id,query,document_ids =None,k = 5):
    hits = search(user_id,query,k,document_ids)
    res = []
    for hit in hits:
        if hit["distance"]>=MAX_DISTANCE:
            res.append(hit)

    return res

def build_context(hits, filenames):
    return "\n\n".join(
        f"[{number}] ({filenames[hit['document_id']]}),pages{hit['page']}\n{hit['text']}"
        for number,hit in enumerate(hits,1)
    )
def build_sources(hits, filenames):
    unique = sorted({(hit["document_id"], hit["page"]) for hit in hits})
    return [
    Sources(
        filename=filenames[document_id],
        document_id=document_id,
        page = page
    )
    for document_id, page in unique
    ]
def grounding(context):
    if not context:
        return ""
    return f"Write ONLY from the following material and do not use outside facts\n{context}"