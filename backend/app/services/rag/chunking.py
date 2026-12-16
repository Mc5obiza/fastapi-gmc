from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size = 800,
    chunk_overlap = 120
)

def chunk_pages(pages):
    chunks = []
    for page,text in pages:
        chunks+=splitter.create_documents([text],metadatas=[{"page":page}])
    return chunks