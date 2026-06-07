# Dataset License Auditor

离线 AI/数据集许可证审计 CLI。它读取 `datasets.csv` 或 `datasets.jsonl` 清单，再根据 `rules.json` 检查许可证、来源 URL、商业用途、再分发、署名证据、owner/team/project 归属，输出 Markdown/JSON/CSV 风险报告，并为 CI 提供阈值退出码。

它不会联网，不调用外部 API，也不需要任何 token。所有判断都来自你提交的清单和规则文件，适合在模型训练、RAG 数据集、评测集、数据采购和内部数据治理流程里做离线预审。

## 快速开始

```bash
python -m pip install -e .
dla inspect --inventory examples/datasets.csv
dla audit --inventory examples/datasets.csv --rules examples/rules.json --format markdown
dla check --inventory examples/datasets.csv --rules examples/rules.json
```

`check` 在任一数据集风险分数达到失败阈值时返回退出码 `2`，适合 CI gate：

```bash
dla check --inventory datasets.csv --rules rules.json --fail-score 60
```

初始化规则文件：

```bash
dla init-rules --output rules.json
```

## CLI

```bash
dla inspect --inventory datasets.csv
dla audit --inventory datasets.csv --rules rules.json --format markdown --output audit.md
dla audit --inventory datasets.jsonl --rules rules.json --format json --output audit.json
dla audit --inventory datasets.csv --inventory extra.jsonl --rules rules.json --format csv
dla check --inventory datasets.csv --rules rules.json --fail-score 60
dla init-rules --output rules.json --force
```

命令：

- `inspect`: 只读取清单，输出许可证、团队、缺失来源等概览。
- `audit`: 生成 Markdown/JSON/CSV 报告，默认输出到 stdout。
- `check`: 与 `audit` 相同，但风险达到阈值时返回 `2`。
- `init-rules`: 写入 starter `rules.json`。

## 输入格式

支持 CSV 和 JSONL。字段：

- `dataset_id`: 必填，稳定数据集 ID。
- `name`: 必填，数据集名称。
- `license`: 必填，SPDX-like 或内部许可证标识。
- `source_url`: 来源或采购/登记页面 URL。
- `intended_use`: 训练、评测、RAG、分析等用途。
- `commercial_use`: `true/false`，是否用于商业产品或商业场景。
- `redistribution`: `true/false`，是否计划再分发、打包或公开。
- `attribution_present`: `true/false`，是否已有署名证据。
- `owner`, `team`, `project`: 治理归属维度。
- `notes`: 备注。

CSV 示例：

```csv
dataset_id,name,license,source_url,commercial_use,redistribution,attribution_present,owner,team,project
open_text_v1,Open Text Sample,CC-BY-4.0,https://datasets.local/open-text,true,false,true,Ada,platform,assistant-eval
```

JSONL 示例：

```json
{"dataset_id":"open_text_v1","name":"Open Text Sample","license":"CC-BY-4.0","source_url":"https://datasets.local/open-text","commercial_use":true,"redistribution":false,"attribution_present":true,"owner":"Ada","team":"platform","project":"assistant-eval"}
```

## 规则格式

`rules.json` 包含：

- `allowed_licenses`: 允许列表。非空时，不在列表中的许可证会被标为高风险。
- `denied_licenses`: 禁止列表。命中后是 critical finding。
- `license_aliases`: 把内部写法映射到规范写法。
- `policies.require_source_url`: 是否要求来源 URL。
- `policies.require_attribution_for`: 哪些许可证需要署名证据。
- `policies.commercial_denied`: 哪些许可证不能商业使用。
- `policies.redistribution_denied`: 哪些许可证不能再分发。
- `thresholds.fail`: `check` 的默认失败阈值。

示例见 `examples/rules.json`。

## 报告和退出码

风险分数来自 findings 累加，最高 100：

- `pass`: 0-24
- `warn`: 25-59
- `fail`: 60+

退出码：

- `0`: 成功，且 `check` 未触发阈值。
- `1`: 输入、规则、格式或运行错误。
- `2`: `check` 发现风险分数达到阈值。

Markdown 报告适合人工审阅；JSON 适合自动化；CSV 适合表格工具和数据治理台账。

## CI 用法

```yaml
- run: python -m pip install -e .
- run: dla check --inventory governance/datasets.csv --rules governance/rules.json --format markdown --output audit.md
```

你也可以先用 `audit` 生成报告，再用 `check` 做阻断。

## 隐私

本工具只读取本地文件，不联网、不上传数据、不调用 API。请不要把敏感原始数据塞进 `notes` 或 `source_url`；清单本身仍可能包含内部项目名、owner 和采购信息。

## 限制

- 这不是法律意见，也不能替代法务审查。
- SPDX-like 匹配是字符串规则，不解析复杂 license expression。
- 商业用途、再分发和署名证据依赖清单字段准确性。
- URL 只检查是否存在，不联网验证可访问性。
- 规则文件需要由你的组织维护和审批。

## 测试

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

CI 会运行同样的命令。

## English

Dataset License Auditor is an offline CLI for auditing AI and dataset inventories. It reads `datasets.csv` or `datasets.jsonl`, applies a local `rules.json`, and reports license, source, commercial-use, redistribution, attribution, owner, team, and project risks as Markdown, JSON, or CSV.

It never connects to the network, never calls external APIs, and does not require tokens. All decisions come from your inventory and rules file, making it useful for training data, RAG corpora, eval datasets, procurement reviews, and internal data governance.

### Quick Start

```bash
python -m pip install -e .
dla inspect --inventory examples/datasets.csv
dla audit --inventory examples/datasets.csv --rules examples/rules.json --format markdown
dla check --inventory examples/datasets.csv --rules examples/rules.json
```

`check` returns exit code `2` when any dataset reaches the failure threshold.

### Input Format

CSV and JSONL are supported. Important fields are `dataset_id`, `name`, `license`, `source_url`, `intended_use`, `commercial_use`, `redistribution`, `attribution_present`, `owner`, `team`, `project`, and `notes`.

### Rules

The rules file defines allowed and denied licenses, aliases, source URL requirements, attribution requirements, commercial-use denials, redistribution denials, and risk thresholds. See `examples/rules.json`.

### Reports and CI

Use Markdown for human review, JSON for automation, and CSV for spreadsheet workflows. Exit codes are:

- `0`: success.
- `1`: input, rules, format, or runtime error.
- `2`: `check` found a dataset at or above the failure threshold.

### Privacy and Limits

The tool is local-only. It does not upload data or validate URLs online. It is not legal advice, does not parse complex license expressions, and depends on the accuracy of your inventory and organization-specific rules.

### Tests

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

## License

MIT
