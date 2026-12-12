CREATE TABLE IF NOT EXISTS `acep-devops-2022.acep_arctic.pdf_report_ml_extractions` (
  extraction_id STRING NOT NULL,
  report_or_program_ref STRING,
  arctic_cohort STRING,
  source_pdf_name STRING NOT NULL,
  gcs_uri STRING,
  model_name STRING NOT NULL,
  extracted_at TIMESTAMP NOT NULL,
  summary_text STRING,
  key_activities_json STRING,
  accomplishments_json STRING,
  entities_json STRING,
  raw_response_json STRING
);

ALTER TABLE `acep-devops-2022.acep_arctic.pdf_report_ml_extractions`
ADD COLUMN IF NOT EXISTS gcs_uri STRING;
