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
