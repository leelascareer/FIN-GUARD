def get_canonical_name(query: str, fast_llm) -> str:
    """
    Uses the Fast LLM (Haiku) to normalize bank names to NSE tickers.
    This ensures consistency across S3 and Pinecone.
    """
    prompt = (
        f"Extract the bank/company name and return only the NSE acronym (e.g., SBI, HDFC). "
        f"If you cannot determine the bank name, return 'UNKNOWN'.\n"
        f"Query: {query}"
    )
    response = fast_llm.complete(prompt)
    nse_name = response.text.strip().split('\n')[0].replace('"', '').upper()
    print(f"✅ Normalization: '{query}' -> '{nse_name}'")
    return nse_name