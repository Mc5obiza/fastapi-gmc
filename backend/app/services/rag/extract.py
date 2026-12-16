from io import BytesIO
from pypdf import PdfReader

def extract_pages(data,filename:str):
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(BytesIO(data))
        pages = [(i+1,page.extract_text() or "") for i,page in enumerate(reader.pages)]
    else:
        pages = [(1,data.decode("utf-8",errors = "ignore"))]
    pages = [(number,text) for number,text in pages if text.strip()]
    if not pages:
        raise ValueError("No exctractable text")
    return pages