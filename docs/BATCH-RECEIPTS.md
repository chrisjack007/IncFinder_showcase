# Directory receipts / 目录批次回执

These fields apply to the directory entry point in this source tree. The separate list script and earlier installations can have a different layout.

以下字段适用于本分支的目录入口。旧清单脚本和历史安装包的字段可能不同。

1. Check the current output directory. A completed traversal writes `batch_summary.json`. Inspect individual statuses even if this file exists. / 进入本次输出目录。遍历结束才有批次汇总，存在汇总文件仍须查看每个文件的状态。
2. Read `runs.tsv` by column name. Retain the original six columns and use `batch_id` and `index` together. Compare `input_sha256` to the stored bytes, including compression. / 按列名读取索引。原六列保留，批次号和序号一起定位本次输入。摘要按文件原字节计算，压缩文件使用压缩后的字节。
3. Resolve `receipt` relative to the batch directory. Verify `receipt_sha256` before following a child Run or reading a skip receipt. `RUN_ID_ONLY` indicates an older adapter without a bound child summary. / 回执路径相对批次目录。先核其摘要，再核子运行编号和输入摘要。跳过文件有单独回执。仅有运行编号时不能宣称已验证子摘要。
4. If interrupted, look for `batch_interrupted.json`. A caught keyboard interrupt can leave finished rows in the index, a cancelled entry and pending files. A hard stop can leave only a partial index. / 发生可捕获的键盘中断时，按中断回执核对已结束、取消和未开始的文件。强制终止或断电可能只留下部分索引。缺少摘要不能解释为文件为空。

A batch digest records identity. Establish trust independently before treating the files as authentic. / 批次摘要用于识别内容，可信来源须单独确认。
