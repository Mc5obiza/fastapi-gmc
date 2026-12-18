import chromadb
from chromadb.utils import embedding_functions

client = chromadb.PersistentClient(path="./chroma_data")
embed = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)
collection = client.get_or_create_collection(
    "documents",
    embedding_function = embed,
    metadata = {
        "hnsw:space":"cosine"
    }
)

def add_chunks(user_id,document_id,chunks):
    collection.add(
        ids = [
            f"{document_id}:{i}" for i in range(len(chunks))
        ],
        documents = [c.page_content for c in chunks],
        metadatas = [
            {
                "user_id":user_id,
                "document_id":document_id,
                "page":c.metadata["page"]
            }
            for c in chunks
        ]
    )

def where(user_id,document_ids):
    if not document_ids:
        return {"user_id":user_id}
    return {"$and":[
        {
            "user":user_id
        },{
            "document_id":{
                "$in":document_ids
            }
        }
    ]}

def search(user_id,query,k=5,document_ids = None):
    result = collection.query(
        query_texts = [query],
        n_results = k,
        where = where(user_id,document_ids)
    )
    return [
        {
            "text":text,
            "page":meta["page"],
            "document_id":meta["document_id"],
            "distance":dist
        }
        for text, meta, dist in zip(result["documents"][0],result["metadatas"][0],result["distances"][0])
    ]

def delete_document(user_id,document_id):
    collection.delete(where = where(user_id,[document_id]))

def get_document_chunks(user_id, document_id,limit = 12):
    result = collection.get(where=where(user_id,[document_id]),
                            include=['documents','metadatas'])
    chunks = [
        {
            "text":text,
            "page":meta["page"],
            "document_id":document_id
        }
        for text,meta in zip(result["documents"],result["metadatas"])
    ]
    step = max(1,len(chunks)//limit)
    return chunks[::step][:limit]