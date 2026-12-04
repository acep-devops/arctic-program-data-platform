-- Clean up removed view if it already exists
DROP VIEW IF EXISTS `acep-devops-2022.acep_arctic.a3_reports_clean`;

-- 1. Clean arctic_programs view (ARCTIC 1-3 only)
CREATE OR REPLACE VIEW `acep-devops-2022.acep_arctic.arctic_programs` AS
SELECT
  CASE `Proj Acronym`
    WHEN 'ARCTIC I' THEN 'a1'
    WHEN 'ARCTIC 1' THEN 'a1'
    WHEN 'ARCTIC 2' THEN 'a2'
    WHEN 'ARCTIC 3' THEN 'a3'
  END AS program_id,
  REPLACE(`Name`, 'ARCTIC I', 'ARCTIC 1') AS program_name,
  IF(`Proj Acronym` = 'ARCTIC I', 'ARCTIC 1', `Proj Acronym`) AS proj_acronym,
  `Category` AS category,
  `Projects` AS projects_subtasks_a1_a2,
  `Health check` AS health_check,
  `Grant ID` AS grant_id,
  `Funder` AS funder,
  `Principle Investigator` AS principal_investigator,
  `Program Manager` AS program_manager,
  `Kickoff date` AS kickoff_date_raw,
  `End date` AS end_date_raw,
  `Project website` AS project_website,
  `Notes` AS notes,
  `ARCTIC roadmap` AS arctic_roadmap
FROM `acep-devops-2022.acep_arctic.programs`
WHERE `Proj Acronym` IN ('ARCTIC I', 'ARCTIC 1', 'ARCTIC 2', 'ARCTIC 3');

-- 2. Clean status_updates view from status_updates table
CREATE OR REPLACE VIEW `acep-devops-2022.acep_arctic.status_updates_clean` AS
SELECT
  `Name` AS entry_name,
  `Email` AS email,
  `Month & Year` AS month_year,
  COALESCE(`ARCTIC Funding_`, FALSE) AS arctic_funding,
  `Subtask` AS subtask,
  `Main Activities` AS main_activities,
  `Complementary Activities` AS complementary_activities,
  `Publications` AS publications,
  `Publications in Progress` AS publications_in_progress,
  `Presentations` AS presentations,
  `Training Opportunities` AS training_opportunities,
  `Stakeholders` AS stakeholders,
  `Defense Community Partners` AS defense_community_partners,
  `Awards_Patents_Invention Disclosures` AS awards_patents_invention_disclosures,
  `Press & Blogs` AS press_blogs,
  `Anecdotes_Stories` AS anecdotes_stories,
  `Staffing Changes` AS staffing_changes,
  `Photos_Videos` AS photos_videos,
  `Anything Else_` AS anything_else
FROM `acep-devops-2022.acep_arctic.status_updates`;

-- 3. Clean publications view from publications table
CREATE OR REPLACE VIEW `acep-devops-2022.acep_arctic.publications_clean` AS
SELECT
  `Title` AS title,
  `Author_s_` AS authors_raw,
  `Author formatted name _from Author_s__` AS author_formatted_name,
  `Publication _ Journal name` AS publication_journal_name,
  `Volume _ Issue` AS volume_issue,
  SAFE_CAST(`Year _YYYY_` AS INT64) AS year_yyyy,
  `DOI _preferred_ or other link` AS doi_or_link,
  `Status` AS status,
  `Supported by ` AS supported_by,
  `Abstract` AS abstract,
  `Notes` AS notes,
  SAFE_CAST(`identifier` AS INT64) AS identifier,
  `Created` AS created_raw,
  `Type` AS pub_type,
  `Citation` AS citation
FROM `acep-devops-2022.acep_arctic.publications`;

-- 4. Dedicated table for ML extractions from official PDF reports
CREATE TABLE IF NOT EXISTS `acep-devops-2022.acep_arctic.pdf_report_ml_extractions` (
  extraction_id STRING NOT NULL,
  report_or_program_ref STRING,
  arctic_cohort STRING,
  source_pdf_name STRING NOT NULL,
  model_name STRING NOT NULL,
  extracted_at TIMESTAMP NOT NULL,
  summary_text STRING,
  key_activities_json STRING,
  accomplishments_json STRING,
  entities_json STRING,
  raw_response_json STRING
);
