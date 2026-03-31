
import os
from dotenv import load_dotenv
from llama_index.llms.bedrock_converse import BedrockConverse
from llama_index.core import Settings
from llama_index.embeddings.bedrock import BedrockEmbedding
from botocore.config import Config
from llama_index.core import set_global_handler


load_dotenv()

MODEL_ID = "us.anthropic.claude-sonnet-4-6" 
MODEL_ID_FAST = "us.anthropic.claude-haiku-4-5-20251001-v1:0"

#set_global_handler("langfuse") # Incompatible with Bedrock's streaming responsees


def get_llm(model_type)-> BedrockConverse:
    if model_type == "fast":
        llm = BedrockConverse(
        model=MODEL_ID_FAST, 
        region_name="us-east-1",
        temperature=0.1, # to encourage more factual responses
        max_tokens=4096,
        additional_kwargs={}
        )
    if model_type == "pro":
        llm = BedrockConverse(
        model=MODEL_ID, 
        region_name="us-east-1",
        temperature=0.1, # to encourage more factual responses
        max_tokens=4096,
        additional_kwargs={
            "inferenceConfig": {
                "stopSequences": ["Observation:"]
            }
        }
        )
    if model_type == "pro":
        Settings.llm = llm
    return llm

def get_embeddings() -> BedrockEmbedding:
    retry_config = Config(retries={"max_attempts": 10, "mode": "standard"})
    embed_model = BedrockEmbedding(
        model_name="amazon.titan-embed-text-v2:0",
        region_name="us-east-1",
        vector_dimension=1024,
        botocore_config=retry_config
    )
    Settings.embed_model = embed_model
    return embed_model


Settings.embed_model = get_embeddings()