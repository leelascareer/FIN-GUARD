import os
import boto3
from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.tools import FunctionTool
from llama_index.core.node_parser import SentenceSplitter
from llama_parse import LlamaParse
from langfuse.decorators import observe
from services.pinecone_client import get_vector_store
from services.bedrock_client import get_embeddings
from dotenv import load_dotenv
from llama_index.core.vector_stores import VectorStoreQuery
from llama_index.core.vector_stores import VectorStoreQuery, MetadataFilters, ExactMatchFilter 

load_dotenv()

def is_already_ingested(bank_name: str, year: str) -> bool:
    vector_store = get_vector_store()
    filters = MetadataFilters(filters=[
        ExactMatchFilter(key="bank_name", value=bank_name),
        ExactMatchFilter(key="fiscal_year", value=str(year))
    ])
    query_obj = VectorStoreQuery(
        query_embedding=[0.0] * 1024, # Use 1536 if using Titan, 1024 if using others
        filters=filters,
        similarity_top_k=1
    )

    # Check if any vectors exist with these specific metadata filters
    results = vector_store.query(query_obj)
    return len(results.ids) > 0 if hasattr(results, 'ids') else False


@observe()
def process_s3_to_pinecone(s3_uri: str, bank_name: str, year: str) -> str:

    if is_already_ingested(bank_name, year):
        return f"✅ Success: Data for {bank_name} {year} is already indexed in Pinecone. No action taken."
    
    print(f"IngestionAgent: Processing {s3_uri} for {bank_name}...")

    bucket = s3_uri.replace("s3://", "").split("/")[0]
    key = "/".join(s3_uri.replace("s3://", "").split("/")[1:])
    local_file = f"/tmp/{key.split('/')[-1]}"

    s3 = boto3.client('s3', region_name='us-east-1')
    s3.download_file(bucket, key, local_file)

    parser = LlamaParse(
        result_type="markdown",  # Markdown preserves table structures best
        num_workers=4,
        verbose=True,
        language="en",
        job_timeout_in_seconds=600,
    )
    documents = parser.load_data(local_file)
    
    #CREATE NODES 
    splitter = SentenceSplitter(chunk_size=1024, chunk_overlap=100)
    nodes = splitter.get_nodes_from_documents(documents)

    # Enrich Metadata 
    for node in nodes:
        node.metadata.update({
            "bank_name": bank_name,
            "fiscal_year": str(year),
            "source": s3_uri
        })

    
    vector_store = get_vector_store()
    storage_context = StorageContext.from_defaults(vector_store=vector_store)
    
    index = VectorStoreIndex.from_vector_store(
        vector_store, 
        storage_context=storage_context,
        embed_model=get_embeddings()
    )
    index.insert_nodes(nodes)

    # Remove the temp file to keep the environment clean
    if os.path.exists(local_file):
        os.remove(local_file)

    return f"Successfully indexed {len(nodes)} chunks for {bank_name} {year} into Pinecone."
   
ingestion_tool = FunctionTool.from_defaults(
    fn=process_s3_to_pinecone,
    name="process_s3_to_pinecone",
    description="""Processes a financial report from an S3 URI and indexes it into Pinecone. 
    Requires:
    - s3_uri: The full S3 path (e.g., s3://bucket/report.pdf)
    - bank_name: The name of the bank (e.g., 'HDFC')
    - year: The fiscal year (e.g., '2024')"""
)