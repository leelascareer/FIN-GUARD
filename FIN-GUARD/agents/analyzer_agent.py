from llama_index.core import VectorStoreIndex
from llama_index.core.tools import FunctionTool
from llama_index.core.vector_stores import MetadataFilters, ExactMatchFilter
from services.pinecone_client import get_vector_store
from services.bedrock_client import Settings


def query_bank_data(bank_name: str, year: str, query: str) -> str:
    context_with_source = ""
    print(f"AnalyzerAgent: Fetching {query} for {bank_name} ({year})...")
    
    vector_store = get_vector_store()
    index = VectorStoreIndex.from_vector_store(vector_store,
                                               embed_model=Settings.embed_model)  # Use the global embed model from Bedrock
    
    # Prevent data leakage/ cross contamination
    filters = MetadataFilters(filters=[
        ExactMatchFilter(key="bank_name", value=bank_name),
        ExactMatchFilter(key="fiscal_year", value=str(year))
    ])

    query_engine = index.as_query_engine(embed_model=Settings.embed_model,
                                         filters=filters, 
                                         similarity_top_k=3)
    response = query_engine.query(f"Base your answer strictly on these sources: {context_with_source}\n\n"
                                  f"Question: {query}")
    final_text = str(response).strip()
    if not final_text or "Empty Response" in final_text:
        return ("Observation: No relevant data found in the database for this bank and year."
                "STOPSIG: Do not retry the query. Hand off to DiscoveryAgent to find the report.")
    
    # Extract sources automatically from the response object
    sources = set([n.node.metadata.get("source", "Unknown") for n in response.source_nodes])
    return f"Observation: {final_text} (Sources: {', '.join(sources)})"

# Wrap as a tool
analysis_tool = FunctionTool.from_defaults(
    fn=query_bank_data,
    name="query_bank_data",
    description="Retrieves financial data for a specific bank and year from the database."
)