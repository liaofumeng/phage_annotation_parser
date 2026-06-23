"""
读取 GenBank / FASTA / DNA 文件，提取噬菌体相关信息，并导出 CSV。

GenBank 文件会提取 CDS、tRNA、rRNA 等 feature。
FASTA / DNA 文件没有注释 feature，因此会作为原始序列记录导出。
"""

import argparse
import csv
from io import StringIO
from pathlib import Path

from Bio import SeqIO


CSV_FIELDS = [
    "feature_type",
    "locus_tag",
    "gene",
    "product",
    "function_category",
    "start",
    "end",
    "strand",
    "nt_length",
    "aa_length",
    "protein_id",
    "note",
    "cds_gene_length",
    "cds_gene_sequence",
]

TARGET_FEATURE_TYPES = {"CDS", "tRNA", "rRNA"}
GENBANK_EXTENSIONS = {".gb", ".gbk", ".gbff"}
SEQUENCE_EXTENSIONS = {".fasta", ".fa", ".fna", ".ffn", ".dna"}

# 纯 DNA 文本中允许保留的 IUPAC 核酸字符
DNA_LETTERS = set("ACGTURYSWKMBDHVNacgturyswkmbdhvn")


def read_text_safely(input_path):
    """宽容读取文本文件，避免非 UTF-8 字节导致程序中断。"""
    # 有些文件来自旧软件或网页下载，编码不一定完全是 UTF-8。
    # errors="replace" 会把坏字节替换成 �，让程序继续运行。
    return input_path.read_text(encoding="utf-8-sig", errors="replace")


def get_first_qualifier(feature, key):
    """从 feature 的 qualifiers 中取出某个字段的第一个值。"""
    values = feature.qualifiers.get(key, [])
    if not values:
        return ""
    return values[0]


def classify_function(product):
    """根据 product 字段中的关键词，粗略判断功能分类。"""
    if not product:
        return "other"

    product_lower = product.lower()
    category_rules = [
        ("structural_head", ["capsid", "head", "portal"]),
        ("structural_tail", ["tail", "fiber", "baseplate"]),
        ("DNA_packaging", ["terminase", "packaging"]),
        ("DNA_replication", ["polymerase", "helicase", "primase", "ligase"]),
        ("recombination", ["integrase", "recombinase", "transposase"]),
        ("lysis", ["holin", "endolysin", "lysin"]),
        ("hypothetical", ["hypothetical", "unknown", "uncharacterized"]),
    ]

    for category, keywords in category_rules:
        for keyword in keywords:
            if keyword in product_lower:
                return category

    return "other"


def get_strand_symbol(feature):
    """把 Biopython 的链方向数字转换成更容易阅读的符号。"""
    if feature.location.strand == 1:
        return "+"
    if feature.location.strand == -1:
        return "-"
    return ""


def calculate_aa_length(feature, nt_length):
    """计算氨基酸长度，主要用于 CDS feature。"""
    if feature.type != "CDS":
        return ""

    translation = get_first_qualifier(feature, "translation")
    if translation:
        return len(translation)

    return nt_length // 3


def get_cds_gene_sequence(feature, record):
    """提取 CDS 对应的核苷酸序列；非 CDS 返回空字符串。"""
    if feature.type != "CDS":
        return ""

    # feature.extract 会按 feature 位置提取序列；反链 CDS 会自动取反向互补。
    return str(feature.extract(record.seq)).upper()


def sequence_record_to_row(record, source_format):
    """把 FASTA/DNA 中的一条原始序列转换成一行 CSV。"""
    sequence = str(record.seq).upper()
    sequence_length = len(sequence)

    return {
        "feature_type": "sequence_record",
        "locus_tag": record.id,
        "gene": "",
        "product": "raw nucleotide sequence",
        "function_category": "other",
        "start": 1 if sequence_length else "",
        "end": sequence_length if sequence_length else "",
        "strand": "+",
        "nt_length": sequence_length,
        "aa_length": "",
        "protein_id": "",
        "note": f"{source_format} input; no GenBank feature annotation available",
        "cds_gene_length": "",
        "cds_gene_sequence": "",
    }


def feature_to_row(feature, record):
    """把一个 Biopython feature 转换成一行 CSV 字典。"""
    start = int(feature.location.start) + 1
    end = int(feature.location.end)
    nt_length = len(feature.location)

    product = get_first_qualifier(feature, "product")
    cds_gene_sequence = get_cds_gene_sequence(feature, record)
    cds_gene_length = len(cds_gene_sequence) if cds_gene_sequence else ""

    return {
        "feature_type": feature.type,
        "locus_tag": get_first_qualifier(feature, "locus_tag"),
        "gene": get_first_qualifier(feature, "gene"),
        "product": product,
        "function_category": classify_function(product),
        "start": start,
        "end": end,
        "strand": get_strand_symbol(feature),
        "nt_length": nt_length,
        "aa_length": calculate_aa_length(feature, nt_length),
        "protein_id": get_first_qualifier(feature, "protein_id"),
        "note": get_first_qualifier(feature, "note"),
        "cds_gene_length": cds_gene_length,
        "cds_gene_sequence": cds_gene_sequence,
    }


def parse_genbank(input_path):
    """读取 GenBank 文件，并返回所有目标 feature 的表格行。"""
    rows = []
    text_handle = StringIO(read_text_safely(input_path))

    for record in SeqIO.parse(text_handle, "genbank"):
        for feature in record.features:
            if feature.type in TARGET_FEATURE_TYPES:
                rows.append(feature_to_row(feature, record))

    return rows


def parse_fasta(input_path):
    """读取 FASTA 文件，并把每条序列作为一行 sequence_record 输出。"""
    rows = []
    text_handle = StringIO(read_text_safely(input_path))

    for record in SeqIO.parse(text_handle, "fasta"):
        rows.append(sequence_record_to_row(record, "FASTA"))

    return rows


def parse_plain_dna(input_path):
    """读取纯 DNA 文本文件，并作为一条 sequence_record 输出。"""
    lines = read_text_safely(input_path).splitlines()
    sequence_parts = []

    for line in lines:
        clean_line = line.strip()
        if clean_line:
            # 只保留 IUPAC 核酸字符，自动丢弃空格、数字、乱码替换符等内容。
            sequence_parts.append("".join(base for base in clean_line if base in DNA_LETTERS))

    class PlainRecord:
        pass

    record = PlainRecord()
    record.id = input_path.stem
    record.seq = "".join(sequence_parts)

    return [sequence_record_to_row(record, "plain DNA")]


def parse_annotation_file(input_path):
    """根据文件后缀选择解析方式。"""
    suffix = input_path.suffix.lower()

    if suffix in GENBANK_EXTENSIONS:
        return parse_genbank(input_path)

    if suffix in {".fasta", ".fa", ".fna", ".ffn"}:
        return parse_fasta(input_path)

    if suffix == ".dna":
        first_text = read_text_safely(input_path).lstrip()
        if first_text.startswith(">"):
            return parse_fasta(input_path)
        return parse_plain_dna(input_path)

    supported = sorted(GENBANK_EXTENSIONS | SEQUENCE_EXTENSIONS)
    raise ValueError(f"不支持的文件格式：{suffix}。支持格式：{', '.join(supported)}")


def write_csv(rows, output_path):
    """把提取结果写入 CSV 文件。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    """主函数：读取参数、解析文件、导出 CSV。"""
    parser = argparse.ArgumentParser(
        description="从 GenBank / FASTA / DNA 文件中提取信息，并导出 CSV。"
    )

    parser.add_argument(
        "--input",
        default="data/input/example.gbk",
        help="输入文件路径，默认：data/input/example.gbk",
    )
    parser.add_argument(
        "--output",
        default="data/output/phage_annotation_table.csv",
        help="输出 CSV 文件路径，默认：data/output/phage_annotation_table.csv",
    )

    args = parser.parse_args()
    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"找不到输入文件：{input_path}")

    rows = parse_annotation_file(input_path)
    write_csv(rows, output_path)

    print(f"解析完成：已导出 {len(rows)} 条记录到 {output_path}")


if __name__ == "__main__":
    main()
