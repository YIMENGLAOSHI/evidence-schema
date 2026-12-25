---
title: "校验器使用说明"
author: "TOE-SYLVA"
date: "2026-12-25"
version: "v1.0"
status: DRAFT
keywords:
  - "安装"
  - "命令"
  - "1 校验单个或多个文件"
  - "2 扫描整个仓库"
---
# 校验器使用说明

规范版本：1.0.0　·　入口：[`tools/evidence_check.py`](../tools/evidence_check.py)

## 1. 安装

不需要安装任何第三方包。要求 Python 3.9+。

```bash
python3 tools/evidence_check.py --version
```

如果要把校验器复制到其他仓库，保持 `tools/` 与 `schemas/` 的相对结构，或设置：

```bash
export EVIDENCE_SCHEMA_DIR=/path/to/evidence-schema/schemas
```

## 2. 命令

### 2.1 校验单个或多个文件

```bash
python3 tools/evidence_check.py check examples/*.evidence.json
python3 tools/evidence_check.py check path/to/record.json --schema record
```

校验器根据 `$schema` 自动识别类型；也可用 `--schema` 强制指定：

| `--schema` | 对应 Schema |
|---|---|
| `record` | `evidence-record.schema.json` |
| `snapshot` | `evidence-snapshot.schema.json` |
| `upstream` | `upstream-registry.schema.json` |
| `policy` | `policy-block.schema.json` |
| `review` | `six-dimension-review.schema.json` |
| `mapping` | `format-mapping.schema.json` |
| `levels` | `evidence-level.schema.json` |

### 2.2 扫描整个仓库

```bash
python3 tools/evidence_check.py check-repo /path/to/any/repo
```

默认识别：

- `*.evidence.json`；
- `evidence/` 目录下的 JSON；
- `$schema` 指向 `evidence-schema` 的 JSON；
- 根目录或任意层级的 `UPSTREAM.md`。

可选：

```bash
--all-json    # 同时检查没有 $schema 但含 level/schemaVersion 的 JSON
--policy      # 同时扫描 .lean/.py/.ts/.js/.mjs 中的策略块
```

跳过目录：`.git`、`node_modules`、`.venv`、`.tools`、`.garden_tmp`、`dist`、`build` 等。

### 2.3 校验 GitHub 上的公开仓库

```bash
python3 tools/evidence_check.py check-github yimeng2026/garden-ecosystem@main --path evidence
```

使用 GitHub Contents API；未认证时受 60 次/小时限制。设置 `GITHUB_TOKEN` 可提高额度。只读取 `*.json` 与 `UPSTREAM.md`。

### 2.4 校验快照

```bash
python3 tools/evidence_check.py snapshot snapshots/law-packages.json
python3 tools/evidence_check.py snapshot snapshots/law-packages.json --no-files
```

`--no-files` 只验证 `payloadSha256`，不检查本地引用文件。

### 2.5 校验 UPSTREAM.md

```bash
python3 tools/evidence_check.py upstream UPSTREAM.md
python3 tools/evidence_check.py upstream UPSTREAM.md --json-file mappings/formats.json
```

### 2.6 校验策略块

```bash
python3 tools/evidence_check.py policy-block src/Example.lean
python3 tools/evidence_check.py policy-block src/module.py
```

### 2.7 查看量表与映射

```bash
python3 tools/evidence_check.py levels
python3 tools/evidence_check.py map garden-ecosystem
python3 tools/evidence_check.py map pfe 置信度
```

### 2.8 自检

```bash
python3 tools/evidence_check.py selftest
```

自检覆盖：7 个 schema 的解析与 `$ref` 解析、五级量表实例、2 份示例、五级正/负门槛、快照哈希与篡改检测、UPSTREAM 表、策略块、六维分评、七套格式映射（含「不可升级」负例）。

## 3. 退出码

| 退出码 | 含义 |
|---|---|
| 0 | 全部通过 |
| 1 | 存在校验失败 |
| 2 | 用法错误、文件不存在、schema 缺失、GitHub API 失败 |

CI 中可直接使用：

```yaml
- run: python3 tools/evidence_check.py selftest
- run: python3 tools/evidence_check.py check-repo .
```

## 4. 输出格式

默认：

```text
[PASS] examples/01-lean-machine-checked.evidence.json    evidence-record         level=machine_checked
[FAIL] examples/bad.json                                   evidence-record         level=externally_validated
       - $.externalValidation.independent: must equal true
SUMMARY 1 passed, 1 failed, 2 total
```

`--json`：

```json
{
  "ok": false,
  "version": "1.0.0",
  "passed": 1,
  "failed": 1,
  "results": [
    {
      "path": "examples/bad.json",
      "kind": "record",
      "ok": false,
      "errors": [{"path": "$.externalValidation.independent", "keyword": "const", "message": "must equal true"}],
      "note": "level=externally_validated"
    }
  ]
}
```

`--quiet` 只输出汇总；`--color` 启用终端颜色。

## 5. 支持的 JSON Schema 关键字

校验器实现 draft 2020-12 的一个**实用子集**：

- 结构：`type`、`enum`、`const`、`required`、`properties`、`patternProperties`、`additionalProperties`、`minProperties`、`maxProperties`、`propertyNames`；
- 数组：`items`、`prefixItems`、`additionalItems`、`minItems`、`maxItems`、`uniqueItems`、`contains`、`minContains`、`maxContains`；
- 字符串：`minLength`、`maxLength`、`pattern`、`format`（`date-time`、`date`、`time`、`uri`、`uri-reference`、`email`、`uuid`、`sha256`、`semver`、`hex40`）；
- 数值：`minimum`、`maximum`、`exclusiveMinimum`、`exclusiveMaximum`、`multipleOf`；
- 组合：`allOf`、`anyOf`、`oneOf`、`not`、`if/then/else`、`dependentRequired`、`dependentSchemas`；
- 引用：`$ref`（本地 `#/$defs/...` 与相对文件引用）、`$defs`、`definitions`。

## 6. 语义校验

除 JSON Schema 外，校验器还检查：

- 记录中的 `claims[].evidenceRefs` 必须指向存在的 `MC-*` / `RP-*` / `EV-*` / `SRC-*`；
- `machineCheck.receiptSha256` 必须等于 `receiptPayload` 的 JCS 哈希；
- `attestation.kind = external_attestation` 时 `machineCheck.attested` 必须为 `true`；
- `externalValidation.party` 不得与 `attestation.attester` 相同；
- 撤销记录至少有一条 `refuted` claim；
- `history` 时间戳必须升序；
- 快照 `payloadSha256`、`records[].sha256`、`bytes` 与本地文件一致；
- `records[].path` 不得为绝对路径或包含 `..`；
- 六维分评的 `verdict` 必须与分数一致；
- 格式映射必须覆盖全部已知 `id`（当前 7 个，见 `FORMAT_IDS`），`id` / `repo` 不重复，目标值合法；`exact` 等级映射只允许同名枚举；含 `unmapped` 行的格式必须声明 `hardBoundaries` 与 `metadataGaps`；`FORBIDDEN_LEVEL_UPGRADES` / `NEVER_LEVEL_SOURCES` 列出的原生术语不得越级。

## 7. 已知限制

- 不是完整的 JSON Schema 实现；不支持远程 `$ref`、`$dynamicRef`、`unevaluatedProperties`、`contentSchema` 等。
- `format` 只做正则检查，不访问网络、不解析 DNS。
- JCS 实现覆盖常用数字格式；超出双精度范围的数字可能需要标准 JCS 库。
- `check-github` 只读取 Contents API 返回的第一层目录，不递归遍历。
- 校验器只判断**结构与语义约束**，不判断科学结论是否正确。

## 8. 建议的仓库接入方式

1. 在仓库根目录放 `UPSTREAM.md`；
2. 把证据记录放在 `evidence/` 或命名为 `*.evidence.json`；
3. 在 CI 中运行：

```yaml
- name: evidence schema
  run: |
    python3 tools/evidence_check.py selftest
    python3 tools/evidence_check.py check-repo .
```

4. 需要 GitHub 远程校验时：

```yaml
- run: python3 tools/evidence_check.py check-github owner/repo@main --path evidence
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```
