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
