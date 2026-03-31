from services.tavily_client import search_reports
from services.tavily_client import download_and_upload_to_s3
from llama_index.core.tools import FunctionTool
from langfuse.llama_index import LlamaIndexInstrumentor
import os
from dotenv import load_dotenv
import boto3
from botocore.exceptions import ClientError

load_dotenv()
BUCKET_NAME = os.getenv("S3_BUCKET_NAME")

#Langfuse
#instrumentor = LlamaIndexInstrumentor()
#instrumentor.start()


def report_exists_in_s3(bucket, key):
    s3 = boto3.client('s3', region_name=os.getenv("AWS_REGION"))
    try:
        s3.head_object(Bucket=bucket, Key=key)
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == "404":
            return False
        raise e


def get_annual_report(bank_name: str, year: int):
    s3_key = f"{bank_name.lower().replace(' ', '_')}_{year}.pdf"
    
    if report_exists_in_s3(BUCKET_NAME, s3_key):
            s3_path=f"s3://{BUCKET_NAME}/{s3_key}"
            print(f"Fetching exisitng report from cache{s3_path}")
            return s3_path
    
    print(f" DiscoveryAgent: Searching for {bank_name} {year} reports...")
    search_results = []
    search_results = search_reports(bank_name, year)
    if not search_results:
        return (f"CRITICAL ERROR: No annual report found for {bank_name} in {year}.")
            
    # Download and Upload found report
    s3_path = download_and_upload_to_s3(search_results[0], BUCKET_NAME, s3_key)
    if s3_path:
        return f"SUCCESS: Report uploaded to {s3_path}. Now hand off to IngestionAgent."
    else:
        return "FATAL ERROR: S3 Upload failed. Stop processing."
    
discovery_tool=FunctionTool.from_defaults(
        fn=get_annual_report,
        name="get_annual_report",
        description="Search for a bank's annual report PDF and upload it to S3."
    )
