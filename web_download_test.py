from io import BytesIO
from pathlib import Path
import re

from app import app


def run_download_test(input_path):
    """模拟网页上传并验证下载按钮对应的 CSV 响应。"""
    app.config["TESTING"] = True
    client = app.test_client()
    input_path = Path(input_path)

    with input_path.open("rb") as handle:
        parse_response = client.post(
            "/parse",
            data={"genbank_file": (BytesIO(handle.read()), input_path.name)},
            content_type="multipart/form-data",
        )

    html = parse_response.get_data(as_text=True)
    match = re.search(r'href="(?P<url>/download/[^"]+)"', html)

    print("parse_status", parse_response.status_code)
    print("download_button_found", bool(match))
    print("download_url_has_open", "open=1" in html)

    if not match:
        raise SystemExit("下载按钮链接没有生成")

    download_response = client.get(match.group("url"))
    disposition = download_response.headers.get("Content-Disposition", "")
    header = download_response.data.decode("utf-8-sig").splitlines()[0]

    print("download_status", download_response.status_code)
    print("content_disposition", disposition)
    print("csv_header", header)
    print("is_attachment", "attachment" in disposition.lower())
    print("has_csv_column", "cds_gene_sequence" in header)

    if download_response.status_code != 200:
        raise SystemExit("下载接口没有返回 200")

    if "attachment" not in disposition.lower():
        raise SystemExit("下载接口没有返回附件下载响应头")

    if "cds_gene_sequence" not in header:
        raise SystemExit("CSV 表头不完整")

    if "open=1" not in html:
        raise SystemExit("下载按钮没有启用自动打开参数")


if __name__ == "__main__":
    run_download_test("data/input/example.fasta")
