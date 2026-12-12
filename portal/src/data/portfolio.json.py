import sys
from google.cloud import bigquery

client = bigquery.Client(project="acep-devops-2022", location="us-west1")
df = client.query(
    "SELECT * FROM `acep-devops-2022.acep_arctic.gold_portfolio_overview`"
).to_dataframe()
sys.stdout.write(df.to_json(orient="records", date_format="iso"))
