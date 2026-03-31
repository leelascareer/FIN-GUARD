FIN-GUARD is an autonomous multi-agent system designed to parse, analyze, and discover insights from bank annual reports. Unlike standard RAG systems, FIN-GUARD features Autonomous Data Acquisition—if a requested fiscal year is missing from the database, the system automatically triggers a discovery and ingestion pipeline to fetch it.
****The Orchestration Logic****
Entity Normalization (Haiku): Uses Claude 3 Haiku for high-speed, low-cost extraction of NSE tickers (e.g., "PNB", "HDFC") to ensure data consistency across S3 and Pinecone.
Reasoning Engine (Sonnet 3.5): Employs a ReAct-based agent for complex financial reasoning and tool selection.

****The Agentic Loop****
AnalyzerAgent: High-level reasoning; queries the Vector DB for existing fiscal data.
DiscoveryAgent: Triggered on a "Database Miss." Uses Tavily AI to search the web for missing PDF reports.
IngestionAgent: Orchestrates LlamaParse for high-fidelity table extraction and updates the Pinecone vector store in real-time.

****Tech Stack****
LLMs: Anthropic Claude 3.5 Sonnet & Haiku (via AWS Bedrock)
Orchestration: LlamaIndex Workflows
Vector Database: Pinecone (Serverless)
Data Parsing: LlamaParse (Optimized for financial tables)
Search: Tavily AI
Frontend: Streamlit (with Async Streaming)
Observability: Arize Phoenix (OpenTelemetry)

Getting Started
****Prerequisites****
Python 3.11+
AWS Bedrock Access (Sonnet & Haiku enabled)
Pinecone, LlamaCloud, and Tavily API Keys

****Installation****
git clone https://github.com/your-username/FIN-GUARD.git
cd FIN-GUARD
pip install -r requirements.txt

****CONFIGURATION****
AWS_REGION=us-east-1
PINECONE_API_KEY=your_key
LLAMA_CLOUD_API_KEY=your_key
TAVILY_API_KEY=your_key

****EXECUTION****
streamlit run app.py
