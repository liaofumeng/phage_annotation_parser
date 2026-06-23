"""
网页版本：上传 GenBank / FASTA / DNA 文件，解析、预览、下载 CSV。

本地运行时，点击“下载 CSV”会同时尝试用 Windows 默认软件打开 CSV。
"""

import csv
import os
from io import StringIO
from pathlib import Path
from uuid import uuid4

from flask import Flask, abort, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

from parse_genbank import (
    CSV_FIELDS,
    GENBANK_EXTENSIONS,
    SEQUENCE_EXTENSIONS,
    parse_annotation_file,
)


app = Flask(__name__)

# 限制上传文件大小，避免误传特别大的文件。这里设置为 50 MB。
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
RESULT_DIR = BASE_DIR / "data" / "web_results"
ALLOWED_EXTENSIONS = GENBANK_EXTENSIONS | SEQUENCE_EXTENSIONS


def is_allowed_input_file(filename):
    """判断上传文件是否是支持的格式。"""
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def rows_to_csv_text(rows):
    """把解析结果列表转换成 CSV 字符串。"""
    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=CSV_FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def save_csv_result(rows, original_filename):
    """保存 CSV 结果，并返回下载所需的信息。"""
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    result_id = uuid4().hex
    output_name = f"{Path(original_filename).stem}_annotation_table.csv"
    output_path = RESULT_DIR / f"{result_id}.csv"

    # newline="" 避免 Windows 下出现多余空行；utf-8-sig 方便 Excel 打开。
    with output_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        csv_file.write(rows_to_csv_text(rows))

    return result_id, output_name


def open_csv_with_default_app(csv_path):
    """用本机默认软件打开 CSV；失败时不影响下载。"""
    # 测试环境不真的打开外部程序，避免自动弹窗。
    if app.config.get("TESTING"):
        return False

    try:
        if os.name == "nt":
            os.startfile(str(csv_path))  # type: ignore[attr-defined]
            return True
    except OSError as exc:
        app.logger.warning("无法自动打开 CSV：%s", exc)

    return False


def summarize_rows(rows):
    """统计解析结果，方便网页展示。"""
    summary = {
        "total": len(rows),
        "CDS": 0,
        "tRNA": 0,
        "rRNA": 0,
        "sequence_record": 0,
    }

    for row in rows:
        feature_type = row["feature_type"]
        if feature_type in summary:
            summary[feature_type] += 1

    return summary


@app.get("/")
def index():
    """显示上传页面。"""
    return render_template(
        "index.html",
        rows=None,
        summary=None,
        filename=None,
        error=None,
    )


@app.post("/parse")
def parse_uploaded_file():
    """接收上传文件，解析后返回预览页面。"""
    if "genbank_file" not in request.files:
        return render_template(
            "index.html",
            rows=None,
            summary=None,
            filename=None,
            error="没有收到上传文件，请选择 .gb、.gbk、.gbff、.fasta、.fa、.fna、.ffn 或 .dna 文件。",
        )

    uploaded_file = request.files["genbank_file"]

    if not uploaded_file.filename:
        return render_template(
            "index.html",
            rows=None,
            summary=None,
            filename=None,
            error="文件名为空，请重新选择文件。",
        )

    if not is_allowed_input_file(uploaded_file.filename):
        return render_template(
            "index.html",
            rows=None,
            summary=None,
            filename=None,
            error="目前支持 .gb、.gbk、.gbff、.fasta、.fa、.fna、.ffn 和 .dna 文件。",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    safe_name = secure_filename(uploaded_file.filename)
    upload_path = UPLOAD_DIR / safe_name
    uploaded_file.save(upload_path)

    try:
        rows = parse_annotation_file(upload_path)
    except Exception as exc:
        return render_template(
            "index.html",
            rows=None,
            summary=None,
            filename=safe_name,
            error=f"解析失败：{exc}",
        )

    result_id, output_name = save_csv_result(rows, safe_name)

    # open=1 表示下载时同时尝试用本机默认软件打开 CSV。
    download_url = url_for(
        "download_csv",
        result_id=result_id,
        name=output_name,
        open="1",
    )

    return render_template(
        "index.html",
        rows=rows[:30],
        summary=summarize_rows(rows),
        filename=safe_name,
        download_url=download_url,
        output_name=output_name,
        error=None,
    )


@app.get("/download/<result_id>")
def download_csv(result_id):
    """根据结果编号下载 CSV 文件，并可选地自动打开本机 CSV。"""
    if not result_id.isalnum():
        abort(404)

    csv_path = RESULT_DIR / f"{result_id}.csv"
    if not csv_path.exists():
        abort(404)

    output_name = request.args.get("name", "phage_annotation_table.csv")

    # 本地使用时，点击下载按钮会同时尝试弹出默认软件打开 CSV。
    if request.args.get("open") == "1":
        open_csv_with_default_app(csv_path)

    return send_file(
        csv_path,
        mimetype="text/csv",
        as_attachment=True,
        download_name=output_name,
        max_age=0,
    )


if __name__ == "__main__":
    # host=0.0.0.0 表示局域网内其他设备也可以访问。
    app.run(host="0.0.0.0", port=5000, debug=False)
