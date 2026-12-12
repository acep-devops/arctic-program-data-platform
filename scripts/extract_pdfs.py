import json
import os
import re
import uuid
from datetime import datetime, timezone
from google import genai
from google.genai import types
from google.cloud import bigquery, storage
from pydantic import BaseModel, Field

# --- Config ---
PROJECT_ID = "acep-devops-2022"
LOCATION = "us-west1"
DATASET = "acep_arctic"
TABLE = "pdf_report_ml_extractions"
TABLE_ID = f"{PROJECT_ID}.{DATASET}.{TABLE}"

BUCKET_NAME = "acep-arctic-raw"
PDF_PREFIX = ""                         # <-- Optional subfolder, e.g. "reports/"
TARGET_PDF = "A2_Final_20260928A.pdf"       # <-- Set to None to process all new PDFs
MODEL_NAME = "gemini-4-hydrogen"


# --- Structured Output Schema ---
class ExtractedEntities(BaseModel):
    communities_or_locations: list[str] = Field(default_factory=list)
    partners_and_orgs: list[str] = Field(default_factory=list)
    principal_investigators: list[str] = Field(default_factory=list)
    technologies_mentioned: list[str] = Field(default_factory=list)


class ReportExtraction(BaseModel):
    report_or_program_ref: str = Field(
        description="Official report title, grant/award number, or reporting period from the PDF."
    )
    summary_text: str = Field(
        description="Concise 3-5 sentence executive summary of the report."
    )
    key_activities: list[str] = Field(
        description="Bullet list of primary project activities described in the report."
    )
    accomplishments: list[str] = Field(
        description="Bullet list of major milestones, deliverables, or accomplishments."
    )
    entities: ExtractedEntities


def parse_filename_metadata(blob_name: str) -> tuple[str, str]:
    """Infer cohort and report type directly from filenames like 'A2_FinalReport.pdf'."""
    fname = os.path.basename(blob_name)
    cohort_match = re.search(r"\bA([1-3])\b|A([1-3])[_-]", fname, re.IGNORECASE)
    cohort_num = (cohort_match.group(1) or cohort_match.group(2)) if cohort_match else None
    cohort = f"ARCTIC {cohort_num}" if cohort_num else "Unknown"

    lower = fname.lower()
    if "final" in lower:
        report_type = "Final Report"
    elif "annual" in lower:
        report_type = "Annual Report"
    else:
        report_type = "Program Report"

    return cohort, report_type


def get_processed_pdfs(bq_client: bigquery.Client) -> set[str]:
    sql = f"SELECT DISTINCT source_pdf_name FROM `{TABLE_ID}`"
    try:
        return {row.source_pdf_name for row in bq_client.query(sql).result()}
    except Exception:
        return set()


def extract_pdf(
    genai_client: genai.Client, gcs_uri: str, cohort: str, report_type: str
) -> ReportExtraction:
    prompt = f"""
    You are analyzing an official ACEP {cohort} {report_type} PDF.
    Extract accurate, grounded information strictly from the document—do not invent facts.
    Focus on high-level program outcomes, key activities, major accomplishments,
    and specific Alaskan communities, partner organizations, PIs, and energy technologies.
    """
    response = genai_client.models.generate_content(
        model=MODEL_NAME,
        contents=[
            types.Part.from_uri(file_uri=gcs_uri, mime_type="application/pdf"),
            prompt,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ReportExtraction,
            temperature=0.1,
        ),
    )
    return ReportExtraction.model_validate_json(response.text)


def main() -> None:
    storage_client = storage.Client(project=PROJECT_ID)
    bq_client = bigquery.Client(project=PROJECT_ID, location=LOCATION)
    genai_client = genai.Client(vertexai=True, project=PROJECT_ID, location="global")

    already_done = get_processed_pdfs(bq_client)
    blobs = [
        b for b in storage_client.list_blobs(BUCKET_NAME, prefix=PDF_PREFIX)
        if b.name.lower().endswith(".pdf") and b.name not in already_done
    ]

    if TARGET_PDF:
        blobs = [b for b in blobs if os.path.basename(b.name) == TARGET_PDF]

    if not blobs:
        print("No matching new PDFs to process.")
        return

    rows_to_load = []
    for blob in blobs:
        gcs_uri = f"gs://{BUCKET_NAME}/{blob.name}"
        cohort, report_type = parse_filename_metadata(blob.name)
        print(f"Processing {gcs_uri} ({cohort} - {report_type}) ...")

        try:
            result = extract_pdf(genai_client, gcs_uri, cohort, report_type)
            rows_to_load.append(
                {
                    "extraction_id": str(uuid.uuid4())[:8],
                    "source_pdf_name": blob.name,
                    "gcs_uri": gcs_uri,
                    "report_or_program_ref": f"{report_type}: {result.report_or_program_ref}",
                    "arctic_cohort": cohort,
                    "model_name": MODEL_NAME,
                    "summary_text": result.summary_text,
                    "key_activities_json": json.dumps(result.key_activities),
                    "accomplishments_json": json.dumps(result.accomplishments),
                    "entities_json": result.entities.model_dump_json(),
                    "extracted_at": datetime.now(timezone.utc).isoformat(),
                }
            )
        except Exception as exc:
            print(f"  Failed on {blob.name}: {exc}")

    if rows_to_load:
        job = bq_client.load_table_from_json(rows_to_load, TABLE_ID)
        job.result()
        print(f"Loaded {len(rows_to_load)} extraction(s) into {TABLE_ID}.")


if __name__ == "__main__":
    main()
