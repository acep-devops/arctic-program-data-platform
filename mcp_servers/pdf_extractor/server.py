"""
File: mcp_servers/pdf_extractor/server.py
Purpose: Primary Model Context Protocol (MCP) Server for ARCTIC BigQuery & Vertex AI RAG.
Context: Exposes pre-built, parameterized vector search tools via FastMCP to the local
         Antigravity (agy) agent. Prevents SQL hallucination and accidental full-table
         scans by locking queries behind validated parameters and byte-scan caps.
BigQuery / Vertex AI Connection:
- Connects to Google Cloud BigQuery in project `acep-devops-2022` (dataset `acep-arctic`).
- Executes native BigQuery ML `VECTOR_SEARCH` over `stg_pdf_embeddings`, which are
  indexed from GCS PDFs (`raw_pdf_reports`) using a Vertex AI remote connection
  backed by `text-embedding-005`.
- Enforces `maximum_bytes_billed` on every query job to prevent unexpected spend.
"""

import os
from google.cloud import bigquery
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("arctic-bigquery-rag")

PROJECT_ID = os.getenv("GCP_PROJECT", "acep-devops-2022")
DATASET_ID = "acep-arctic"

def get_bigquery_client() -> bigquery.Client:
    return bigquery.Client(project=PROJECT_ID)

@mcp.tool()
def run_vector_search(query_text: str, top_k: int = 5) -> list[dict]:
    """Searches ARCTIC PDF report embeddings in BigQuery using Vertex AI vector search."""
    client = get_bigquery_client()
    query = f"""
    SELECT
      base.chunk_id,
      base.source_pdf_uri,
      base.chunk_text,
      distance
    FROM
      VECTOR_SEARCH(
        TABLE `{PROJECT_ID}.{DATASET_ID}.stg_pdf_embeddings`,
        'text_embedding',
        (
          SELECT ml_generate_embedding_result AS query_embedding
          FROM ML.GENERATE_EMBEDDING(
            MODEL `{PROJECT_ID}.{DATASET_ID}.vertex_text_embedding_model`,
            (SELECT @query_text AS content),
            STRUCT(TRUE AS flatten_json_output)
          )
        ),
        top_k => @top_k,
        distance_type => 'COSINE'
      )
    ORDER BY distance ASC;
    """
    job_config = bigquery.QueryJobConfig(
        maximum_bytes_billed=100 * 1024 * 1024,  # Hard cap at 100 MB per search
        query_parameters=[
            bigquery.ScalarQueryParameter("query_text", "STRING", query_text),
            bigquery.ScalarQueryParameter("top_k", "INT64", top_k),
        ],
    )
    results = client.query(query, job_config=job_config).result()
    return [dict(row) for row in results]

if __name__ == "__main__":
    mcp.run(transport="stdio")
