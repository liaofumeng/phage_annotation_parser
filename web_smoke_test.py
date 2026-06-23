from io import BytesIO
from pathlib import Path
import re

from app import app


gbk_path = Path("data/input/enterobacteria_phage_T6_NC_054907.gbk")
client = app.test_client()

with gbk_path.open("rb") as handle:
    response = client.post(
        "/parse",
        data={"genbank_file": (BytesIO(handle.read()), gbk_path.name)},
        content_type="multipart/form-data",
    )

html = response.get_data(as_text=True)
match = re.search(r"/download/([a-f0-9]+)\?name=([^\" ]+)", html)

print("parse_status", response.status_code)
print("has_total_272", "272" in html)
print("download_link", bool(match))

if not match:
    raise SystemExit("No download link found")

result_id = match.group(1)
download_name = match.group(2)
download = client.get(f"/download/{result_id}?name={download_name}")
csv_header = download.data.decode("utf-8-sig").splitlines()[0]

print("download_status", download.status_code)
print("csv_header", csv_header)
print("has_function_category", "function_category" in csv_header)
print("has_cds_gene_sequence", "cds_gene_sequence" in csv_header)
