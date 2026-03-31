import streamlit as st
import asyncio
from orchestrator.supervisor import run_finguard_system
from phoenix.otel import register
from openinference.instrumentation.llama_index import LlamaIndexInstrumentor
import os
from dotenv import load_dotenv
import services.bedrock_client as bedrock_client

load_dotenv()

# Register Phoenix Cloud (The correct OTel way)
PHOENIX_API_KEY = os.getenv("PHOENIX_API_KEY")

SPACE_NAME = "finguard"
CLOUD_ENDPOINT = f"https://app.phoenix.arize.com/s/{SPACE_NAME}/v1/traces"

if "phoenix_synced" not in st.session_state:
    tracer_provider = register(
        project_name="finguard-prod", 
        endpoint=CLOUD_ENDPOINT, 
        headers={
            "Authorization": f"Bearer {os.getenv('PHOENIX_API_KEY')}"
        },
        auto_instrument=True
    )
    st.session_state.phoenix_synced = True
    LlamaIndexInstrumentor().instrument(tracer_provider=tracer_provider)
    print("Phoenix Tracing is Active.")


if "messages" not in st.session_state:
    st.session_state.messages = []

if "ctx" not in st.session_state:
    st.session_state.ctx = None

if "phoenix_initialized" not in st.session_state:
        st.session_state.phoenix_initialized = True
        st.success("✅ Trace Dashboard live at: https://app.phoenix.arize.com")

st.set_page_config(page_title="FinGuard AI", layout="wide")

# 2. Sidebar for Metadata & Context Status
with st.sidebar:
    st.title("🛡️ FinGuard Control")
    st.info("Observability: https://app.phoenix.arize.com")
    if st.button("Reset Session"):
        st.session_state.ctx = None
        st.rerun()

# Display Chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Compare NIM for HDFC and ICICI 2024"):
    fast_llm =bedrock_client.get_llm("fast")
    pro_llm = bedrock_client.get_llm("pro")
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.status("🛠️ FinGuard Orchestrator is running...") as status:
        # PHASE 1: Fast Normalization (Haiku)
        status.update(label="🔍 Normalizing bank names...")
        

    with st.chat_message("assistant"):
        placeholder = st.empty() 
        res_container = [""]

        #with st.status("Agents are collaborating...") as status:
            
        async def stream_logic():
                try:
                    generator = run_finguard_system(prompt, st.session_state.get("ctx"))
                    
                    async for chunk, updated_ctx in generator:
                        res_container[0] += chunk
                        placeholder.markdown(res_container[0] +" ") # Update the visible response with each chunk
                        st.session_state.ctx = updated_ctx # Update the session state with the latest context
                    status.update(label="Analysis Complete", state="complete")
                except Exception as e:
                        status.update(label="Workflow Halted", state="error")
                        st.error(f"Error: {e}")
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        loop.run_until_complete(stream_logic())

        final_text = res_container[0]
        placeholder.markdown(final_text) # Final update to ensure full response is shown
        st.session_state.messages.append({"role": "assistant", "content": final_text})