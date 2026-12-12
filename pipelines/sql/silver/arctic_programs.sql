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
