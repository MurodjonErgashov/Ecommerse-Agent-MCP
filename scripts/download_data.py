"""Step 1: download the public Olist dataset (CC BY-NC-SA 4.0) into data/raw/olist."""
import io
import urllib.request
import zipfile

from olist_agent.config import RAW_DIR

URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"

if len(list(RAW_DIR.glob("*.csv"))) == 9:
    print("Data already present:", RAW_DIR)
else:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(URL) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))
    archive.extractall(RAW_DIR)
    print(f"Downloaded {len(archive.namelist())} files to {RAW_DIR}")
