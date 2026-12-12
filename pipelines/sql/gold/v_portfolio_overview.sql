CREATE OR REPLACE VIEW `acep-devops-2022.acep_arctic.gold_portfolio_overview` AS
SELECT
  program_id,
  proj_acronym,
  program_name,
  category,
  health_check,
  funder,
  principal_investigator,
  program_manager,
  kickoff_date_raw,
  end_date_raw,
  project_website
FROM `acep-devops-2022.acep_arctic.arctic_programs`
ORDER BY program_id;
