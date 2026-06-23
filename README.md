# phage_annotation_parser

这是一个适合 Python 初学者的小项目，用来读取噬菌体基因组注释文件或序列文件，并导出为 CSV 表格。

支持的输入格式：

```text
.gb, .gbk, .gbff, .fasta, .fa, .fna, .ffn, .dna
```

其中 `.gb/.gbk/.gbff` 会提取 `CDS`、`tRNA`、`rRNA` 等 feature 注释；`.fasta/.fa/.fna/.ffn/.dna` 本身没有 feature 注释，所以会作为原始序列记录导出。

## 1. 项目功能

默认输入文件：

```text
data/input/example.gbk
```

默认输出文件：

```text
data/output/phage_annotation_table.csv
```

导出的字段包括：

```text
feature_type, locus_tag, gene, product, function_category,
start, end, strand, nt_length, aa_length, protein_id, note,
cds_gene_length, cds_gene_sequence
```

其中 `function_category` 是根据 `product` 字段中的关键词做的粗略功能分类。
其中 `cds_gene_length` 和 `cds_gene_sequence` 只针对 CDS 行填写；如果当前行是 `tRNA` 或 `rRNA`，这两列会留空。

## 2. 功能分类规则

当前脚本使用非常简单的关键词规则：

```text
capsid、head、portal -> structural_head
tail、fiber、baseplate -> structural_tail
terminase、packaging -> DNA_packaging
polymerase、helicase、primase、ligase -> DNA_replication
integrase、recombinase、transposase -> recombination
holin、endolysin、lysin -> lysis
hypothetical、unknown、uncharacterized -> hypothetical
其他 -> other
```

注意：这个分类只是为了帮助初步整理注释表，属于粗略规则，不代表严格的生物学结论。真实功能判断还需要结合数据库比对、结构域分析、文献和人工复核。

## 3. 安装依赖

建议在 Windows 的 PowerShell 中进入项目目录：

```powershell
cd phage_annotation_parser
```

如果你已经配置好 Python，可以创建虚拟环境：

```powershell
python -m venv .venv313
```

激活虚拟环境：

```powershell
.\.venv313\Scripts\Activate.ps1
```

安装依赖：

```powershell
pip install -r requirements.txt
```

本项目当前依赖：

```text
biopython
debugpy
```

## 4. 运行脚本

使用默认输入和默认输出：

```powershell
python parse_genbank.py
```

如果想直接使用项目里已经配置好的 `.venv313`：

```powershell
.\.venv313\Scripts\python.exe parse_genbank.py
```

也可以直接双击：

```text
run_parser.bat
```

指定自己的输入和输出文件：

```powershell
python parse_genbank.py --input data/input/example.gbk --output data/output/phage_annotation_table.csv
```

运行成功后，会看到类似提示：

```text
解析完成：已导出 3 条 feature 到 data/output/phage_annotation_table.csv
```

## 5. 运行网页版本

网页版本适合给不熟悉命令行的游客使用。启动后，游客可以在浏览器中上传 `.gb`、`.gbk`、`.gbff`、`.fasta`、`.fa`、`.fna`、`.ffn` 或 `.dna` 文件，然后预览解析结果并下载 CSV。

启动网页：

```powershell
.\.venv313\Scripts\python.exe app.py
```

启动成功后，在浏览器打开：

```text
http://127.0.0.1:5000
```

解析完成后，点击网页中的“下载 CSV”按钮，浏览器会把结果文件下载到默认下载文件夹。Windows 上通常是：

```text
C:\Users\你的用户名\Downloads
```

如果同一局域网内其他电脑也要访问，可以使用本机局域网 IP，例如：

```text
http://你的局域网IP:5000
```

注意：这个网页版本是一个轻量本地工具，没有用户登录、权限管理和长期文件清理机制，适合学习、演示和局域网内部临时使用。如果要公开部署到互联网，还需要增加安全配置、反向代理、文件清理和访问控制。

## 6. 输入文件说明

项目里已经放了一个很小的 mock 示例文件：

```text
data/input/example.gbk
```

项目中也可以放真实的 NCBI GenBank 文件，例如：

```text
data/input/enterobacteria_phage_T6_NC_054907.gbk
```

你以后可以把自己的噬菌体 GenBank 文件替换成默认路径，或者运行脚本时通过 `--input` 指定新的文件路径。

## 7. 注意事项

- 本项目优先使用 Biopython 解析 GenBank 文件。
- GenBank 中有些 feature 可能没有 `gene`、`product` 或 `protein_id`，这种情况 CSV 中会留空。
- `start` 使用 1-based 坐标，也就是 GenBank 文件中常见的坐标习惯。
- `end` 是 feature 结束位置。
- `strand` 中 `+` 表示正链，`-` 表示反链，空白表示 GenBank 中没有明确链方向。
- `aa_length` 主要从 CDS 的 `/translation` 字段计算；如果没有 translation，则会尽量用核苷酸长度除以 3 估算。
- `function_category` 只是根据 `product` 关键词自动生成的初步分类，不应直接当作最终注释结论。
- `cds_gene_length` 是 CDS 核苷酸序列长度。
- `cds_gene_sequence` 是 Biopython 根据 CDS 位置从基因组中提取出来的核苷酸序列；如果 CDS 位于反链，Biopython 会自动返回反向互补后的 CDS 序列。
- FASTA/DNA 文件没有 GenBank feature 注释，因此输出中的 `feature_type` 会是 `sequence_record`，CDS 专属列会留空。
- 如果 `.dna` 或文本类文件中混入了非 UTF-8 字节，程序会进行容错读取；纯 DNA 模式下只保留 IUPAC 核酸字符，其他乱码、数字和空白会被忽略。

## 8. 项目结构

```text
phage_annotation_parser/
├── README.md
├── requirements.txt
├── run_parser.bat
├── app.py
├── parse_genbank.py
├── templates/
│   └── index.html
├── static/
│   └── styles.css
└── data/
    ├── input/
    │   ├── example.gbk
    │   └── enterobacteria_phage_T6_NC_054907.gbk
    └── output/
```

- `parse_genbank.py`：主脚本，读取 GenBank 文件并导出 CSV。
- `app.py`：网页版本入口，提供上传、解析、预览和下载 CSV 功能。
- `templates/index.html`：网页页面结构。
- `static/styles.css`：网页样式。
- `run_parser.bat`：Windows 运行脚本，使用 `.venv313` 里的 Python 执行主脚本。
- `requirements.txt`：项目依赖。
- `README.md`：安装、运行、分类规则和项目说明。
- `data/input/`：保存输入的 `.gb` 或 `.gbk` 文件。
- `data/output/`：默认保存输出 CSV 的文件夹。
