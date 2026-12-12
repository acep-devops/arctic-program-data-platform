import sys
from google.cloud import bigquery

client = bigquery.Client(project="acep-devops-2022", location="us-west1")
df = client.query(
    "SELECT * FROM `acep-devops-2022.acep_arctic.gold_publications_impact`"
).to_dataframe()
df.to_csv(sys.stdout, index=False)
