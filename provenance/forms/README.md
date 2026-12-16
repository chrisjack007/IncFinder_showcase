# Metadata checks / 元数据表核对

These repository tools read one local UTF-8 TSV. They never follow references in cells. Run from the checkout root with Python 3.11 or later. Use the identifier shown by `--help`. Each form includes its own scope, a fictional example and rejected cases.

以下为包外工具。每次只读指定的 UTF-8 制表符表，不打开单元格里的路径。请在仓库根目录使用 Python 3.11 或更高版本。运行 `--help` 查看当前可用编号。示例均为虚构占位内容，不构成参考或许可证明。

```bash
python -B provenance/check_records.py B01 --describe
python -B provenance/check_records.py B01 --template
python -B provenance/check_records.py B01 --example
python -B provenance/check_records.py B01 "$table"
```

Preserve column order and exact spelling. Do not supply empty cells. Use the explicit missing states allowed by each form. The last command emits the exact file digest, row count and a metadata summary. Invalid tables exit with code 2. A valid table can still contain unresolved, excluded or failed entries.

保留表头和列序，禁止空字段。缺失值按该表允许的状态填写。最后一条命令返回原文件摘要、行数和登记汇总。格式或身份冲突时退出码为 2。通过只表示声明符合规则。失败、未决和排除项仍须单列。不要把私有记录、路径、凭据或实际数据提交到此仓库。

| Form | Scope / 用途 |
|---|---|
| [B01](b01.py) | Scope, prior use, reference eligibility and reasons / 范围、历史接触、参考资格及未纳入原因 |
| [B03](b03.py) | Raw fields, mapping and failures / 原值、映射与失败记录 |
| [B04](b04.py) | Denominators, paired IDs and uncertainty / 分母、配对和不确定性凭据 |
| [W01](w01.py) | Sample and row identity / 样本与原始行定位 |
| [W02](w02.py) | Stage dependencies and delivery / 阶段依赖和交付边界 |
| [W03](w03.py) | Declared reuse evidence and resources / 复用凭据与资源记录 |
| [E01](e01.py) | Sources, permissions and inclusion / 来源、用途许可和纳入 |
| [E02](e02.py) | Units and independent evidence / 计数、定量和功能证据 |
| [E03](e03.py) | Case records and failures / 案例汇总、失败与引用 |
