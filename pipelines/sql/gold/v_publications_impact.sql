CREATE OR REPLACE VIEW `acep-devops-2022.acep_arctic.gold_publications_impact` AS
SELECT
  COALESCE(CAST(p.identifier AS STRING), TO_HEX(MD5(COALESCE(p.title, '')))) AS pub_id,
  p.title,
  COALESCE(p.author_formatted_name, p.authors_raw) AS authors,
  p.publication_journal_name AS journal,
  COALESCE(p.year_yyyy, oa.oa_publication_year) AS year,
  COALESCE(NULLIF(TRIM(p.pub_type), ''), 'Other') AS pub_type,
  COALESCE(
    NULLIF(TRIM(REGEXP_REPLACE(p.supported_by, r'[\[\]"]', '')), ''),
    'Unassigned'
  ) AS cohort,
  COALESCE(NULLIF(TRIM(p.doi_or_link), ''), oa.doi) AS doi_or_link,
  COALESCE(oa.oa_version, NULLIF(TRIM(p.status), ''), 'Unknown') AS status,
  CASE
    WHEN oa.oa_version = 'submittedVersion' THEN FALSE
    WHEN p.status IN ('1 - Submitted', '2 - In Review') THEN FALSE
    ELSE TRUE
  END AS is_published,
  COALESCE(oa.cited_by_count, 0) AS citations,
  ROUND(oa.fwci, 2) AS fwci,
  oa.primary_topic
FROM `acep-devops-2022.acep_arctic.publications_clean` p
LEFT JOIN `acep-devops-2022.acep_arctic.publications_openalex_metrics` oa
  ON COALESCE(CAST(p.identifier AS STRING), TO_HEX(MD5(COALESCE(p.title, '')))) = CAST(oa.pub_id AS STRING)
WHERE p.title IS NOT NULL;
