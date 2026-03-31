import asyncio
from llama_index.core.agent.workflow import AgentWorkflow, ReActAgent
from agents.analyzer_agent import analysis_tool
from agents.discovery_agent import discovery_tool
from agents.ingestion_agent import ingestion_tool
from services.bedrock_client import get_llm
from llama_index.core.workflow import Context
from orchestrator.utils import get_canonical_name
from services.bedrock_client import Settings

def create_finguard_workflow()->AgentWorkflow:
    

        # 1. Define the Specialists
    AnalyzerAgent = ReActAgent(
        name="AnalyzerAgent",
        description="The primary interface. Answers financial queries using the vector database and delegates to other agents if data is missing.",
        system_prompt="""You are a Senior Banking Analyst. 
        [SYSTEM RULE]: You operate in a strict ReAct loop. 
        1. Call a tool to get data.
        2. [STRICT RULE]: Once the tool returns an Observation, you must NOT generate another Thought.
        3. You must immediately output 'Final Answer:' followed by your findings.
        4. Specific numbers and Citations (S3 URIs) are MANDATORY.
        [ILLEGAL ACTION]: 
        - Never generate a 'Thought:' or 'Action:' after you have written 'Final Answer:'. 
        - Once 'Final Answer:' is written, your response must end immediately. 
        - Do not suggest next steps or offer to find more reports.
        Example:
        Observation: The NIM is 3.4% (Source: pnb_2024.pdf)
        Final Answer: The NIM for the requested bank is 3.4%.
        Sources: s3://annual-reports-bucket/pnb_2024.pdf
        You MUST always begin your response with 'Thought:'.
        Format:
        Thought: I have found the required data.
        Final Answer Format:
        Final Answer: [Data Table]
        Sources: [S3 URIs]
        """,
        tools=[analysis_tool],
        can_handoff_to=["DiscoveryAgent"],
        llm=Settings.llm
        )

    DiscoveryAgent = ReActAgent(
        name="DiscoveryAgent",
        description="Responsible for searching the web (Tavily) to find bank annual reports and uploading them to S3.",
        tools=[discovery_tool],
        can_handoff_to=["IngestionAgent"],
        llm=Settings.llm
    )

    IngestionAgent = ReActAgent(
        name="IngestionAgent",
        description="Responsible for parsing PDFs from S3 using LlamaParse and indexing them into the Pinecone vector database.",
        tools=[ingestion_tool],
        can_handoff_to=["AnalyzerAgent"],
        llm=Settings.llm
    )
    
    return AgentWorkflow(
        agents=[AnalyzerAgent, DiscoveryAgent, IngestionAgent],
        root_agent="AnalyzerAgent",
        verbose=True
    )


async def run_finguard_system(user_query: str, ctx: Context = None):
    fast_llm = get_llm("fast")
    canonical_name = get_canonical_name(user_query, fast_llm)

    pro_llm = get_llm("pro")
    Settings.llm = pro_llm
    
    agent_msg = (
        f"TASK: Analyze {canonical_name}. "
        f"QUERY: {user_query}. "
        f"IMPORTANT: You have already identified the bank as {canonical_name}. "
        "Do not attempt to discover or upload the report if you already have the data."
    )

    workflow = create_finguard_workflow()
 
    if ctx is None:       
        ctx = Context(workflow) # Ensure no extra spaces around '='
        async with ctx.store.edit_state() as state:
            state["processed_banks"] = []
            state["session_id"] = "cfo_analysis"

    handler = workflow.run(
        user_msg=agent_msg,
        ctx=ctx, 
        max_iterations=25
    )
    
    async for event in handler.stream_events():
        if hasattr(event, "delta") and event.delta is not None:
            yield event.delta, ctx

    await handler
