import os
from pinecone import Pinecone
from llama_index.vector_stores.pinecone import PineconeVectorStore
from dotenv import load_dotenv
from llama_index.core.vector_stores import MetadataFilter, ExactMatchFilter


load_dotenv()

def get_vector_store()->PineconeVectorStore:
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    pinecone_index = pc.Index("finguard-index") 
    vector_store = PineconeVectorStore(pinecone_index=pinecone_index)
    return vector_store

def get_metadata_filters(bank_name:str, fiscal_year:str, source: str)->MetadataFilter:
    filters = []
    if bank_name:
        filters.append(ExactMatchFilter(key="bank_name", value=bank_name))
    if fiscal_year:
        filters.append(ExactMatchFilter(key="fiscal_year", value=fiscal_year))  
    filters.append(ExactMatchFilter(key="source", value=source))  # Ensure source metadata exists
    return MetadataFilter(filters=filters)