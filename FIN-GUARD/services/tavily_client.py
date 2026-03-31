import os
import boto3
from dotenv import load_dotenv
from tavily import TavilyClient
from services.pinecone_client import get_vector_store, get_metadata_filters
import requests

load_dotenv()




def search_reports(bank_name: str, year: int):
    tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    query = f"{bank_name} annual report {year} site:nseindia.com filetype:pdf"

    try:
        results = tavily_client.search(query,search_depth="advanced")
        pdf_urls = [r['url'] for r in results.get('results', []) if r['url'].lower().endswith(".pdf")]
        return pdf_urls
    except Exception as e:
        print(f"Error during Tavily search: {e}")
        return []
    

def download_and_upload_to_s3(url: str, bucket_name: str, s3_key: str):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }   
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()        
        # Uploading to S3
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.put_object(Bucket=bucket_name, 
                      Key=s3_key, 
                      Body=response.content)
        return f"s3://{bucket_name}/{s3_key}"
    except requests.exceptions.RequestException as e:
        print(f"Failed to download from {url}: {e}")
        return None