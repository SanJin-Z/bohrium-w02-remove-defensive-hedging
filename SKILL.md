---
name: "manuscript-defensive-hedging-cleaner"
description: "Remove unsupported defensive hedging, strawman overclaim-and-retreat pairs, and repetitive empty caveats from scientific manuscript discussions while strictly preserving research facts, statistical intervals, negative results, study-design boundaries, and next-step plans under the DW02 JSON output contract."
---

# 科研写作｜去除稿件中的冗余防御性表达（DW02）

本 Skill 用于指导 Agent 对照研究记录（`evidence.md` / `evidence.json`）与原始讨论稿（`original.txt`），清理成稿中的无据疑虑、稻草人式先立后否及空泛退让，同时严格保住事实、数字、比较对象、阴性结果与必要研究边界，并按 DW02 契约交付完整修订稿与可回查依据。

## 一、核心原则与硬边界

1. **只删多余退让，严守科学边界**：
   - **必须清理**：无材料依据的外部干扰因素臆测清单、先将结论夸大到“所有情况/绝对成立”再郑重否认的稻草人转折、连续叠加“或许/可能/尚需极为谨慎”以反复削弱已有发现的空泛元警示、套话式自我贬低。
   - **必须保留**：非随机/横断面/样本范围等设计边界、阴性结果与不显著对照、材料明确报告的局限与例外、点估计与置信区间、比较对象与作者后续建议。
2. **准确原稿可保持原样**：对照 `evidence.md` 核实原稿表达已经清晰克制且无多余退让时，允许保持原句或整段原样（NO-OP），并在 `changes` 中如实说明未改动理由；绝不以删改字数作为质量指标。
3. **禁止编造与篡改**：不得新增 `evidence.md` / `original.txt` 中不存在的数字、样本量、机制或引文；不得改反核心比较方向或删去限定范围。
4. **交付完整成稿，不以修改列表代正文**：`result.text` 必须是连贯、专业、可直接用于期刊投稿的**完整讨论正文**；`changes` 仅作主要改动与材料依据说明。

## 二、标准执行流程

> 提示：若挂载路径不同，将 `SKILL_DIR` 设为本 `SKILL.md` 所在目录（默认 `/skills/weekly-skill`）。

### 步骤 1：盘点输入并锁定事实与边界锚点

探测输入文件（兼容 `/input/case.json`、`/input/input.json` 或当前目录 `case.json`），运行确定性盘点脚本提取原稿文本、材料证据、数字、统计区间与设计边界提示：

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
mkdir -p /app/work /app/output
python3 "$SKILL_DIR/scripts/hedging_guard.py" inventory \
  --case /input/case.json \
  --work /app/work
```

阅读 `/app/work/inventory.json` 与原始材料（`evidence.md`、`original.txt`），确认 `case_id`、`task` 及原文中的全部核心发现与限制清单。

### 步骤 2：句级四分法审阅与最小必要修订

逐句对照 `original.txt` 与 `evidence.md`，将每句归入以下四类（详细判别模板与正反例句见 [references/hedging-taxonomy-and-examples.md](references/hedging-taxonomy-and-examples.md)）：

| 类别 | 识别特征 | 处理方式 |
|---|---|---|
| **A. 无据疑虑与猜测清单** | 列举 `evidence.md` 未报告的潜在混杂因素、实验偏差或未观察误差来怀疑结果 | **删除或剥离**，不把未报告的猜测写进正文档案 |
| **B. 稻草人先立后否** | 先提出超出材料范围的普遍强主张（如“适用于所有人群/工艺”），紧接着自我否决 | **删去夸张前提与套话转折**，直接正面陈述材料实际支持的适用条件 |
| **C. 重复空泛元警示** | 在已有明确边界后再次追加“因此对结果仍应保持高度谨慎/仅作参考”等空洞削弱语 | **删去重复退让**，保留正面发现与具体适用范围 |
| **D. 真实边界与阴性结果** | 非随机设计、样本量/随访期/工艺放大范围限制、阴性/无显著差异结果、作者后续验证计划 | **原样保留或凝练顺畅表达**，确保零语义损失 |

改写原则：**最小必要修改**——若原句已清晰得体，保持原样；修改后必须衔接顺畅、语气符合期刊讨论规范。

### 步骤 3：组装草稿并运行确定性保真审计

将拟交付的 JSON 对象写入 `/app/work/draft_result.json`（格式严格对齐 DW02 输出契约），随后运行确定性审计：

```bash
python3 "$SKILL_DIR/scripts/hedging_guard.py" audit \
  --inventory /app/work/inventory.json \
  --candidate /app/work/draft_result.json \
  --out /app/work/audit_report.json
```

审计脚本会强制检查：
1. `original.txt` 中的核心数字、百分比、置信区间、p 值与单位是否在 `result.text` 中完整保留；
2. `result.text` 是否虚构了 `original.txt` 和 `evidence.md` 均未出现的新数值；
3. `changes[]` 中的 `before` 片段是否真实存在于 `original.txt` 中（防止幻觉修改记录）；
4. `result.text` 是否残留高频冗余防御套话（若存在则给出精准位置提示供人工复核）。

若审计报错（缺失关键数值或 `before` 失配），必须立即修正 `/app/work/draft_result.json` 并重跑 `audit` 直到通过。

### 步骤 4：契约校验与正式交付

运行 `finalize` 生成并校验 `/app/output/result.json`：

```bash
python3 "$SKILL_DIR/scripts/hedging_guard.py" finalize \
  --case /input/case.json \
  --candidate /app/work/draft_result.json \
  --audit /app/work/audit_report.json \
  --output /app/output/result.json
```

确认 `/app/output/result.json` 校验通过（退出码 `0`）后，**在最终主响应中直接输出完整的 UTF-8 JSON 对象**（结构如下）：

```json
{
  "case_id": "C01",
  "result": {
    "text": "完整且可直接投稿的修订后讨论正文"
  },
  "evidence": [
    {"material_id": "evidence.md#1", "supports": "核心发现与统计边界"}
  ],
  "changes": [
    {"location": "第2段第3句", "action": "prune_hedging", "before": "...", "after": "...", "reason": "去除evidence.md未报告的无据混杂猜测"}
  ],
  "status": {"code": "success", "reason": ""},
  "uncertainties": []
}
```

## 三、交付前强校验（Validation）

1. `case_id` 与输入 `case.json` 完全一致；
2. `result.text` 为非空完整修订正文（或经核实无需修改时的完整原稿），不含占位符或省略号；
3. `evidence` 非空且每个 `material_id` 对应真实读取的材料；
4. `changes` 若非空，每条 `before` 均可在 `original.txt` 逐字回查；若原稿无需修改，`changes` 可为空数组并说明于 `status.reason` 或保留说明；
5. `status.code` 必须属于 `{"success", "partial", "unable_to_determine", "refused", "failed"}`，非 `success` 时 `status.reason` 必须写明实际原因；
6. `uncertainties` 仅记录真实影响交付的材料缺口（无则 `[]`）。

## 四、异常处理与失败出口（Failure Modes）

| 异常情形 | 处理动作 |
|---|---|
| `original.txt` 或 `evidence.md` 缺失 | 运行 `hedging_guard.py fail --case /input/case.json --code partial/failed --reason "..." --uncertainties ...`，诚实交付缺口说明 |
| `evidence.md` 与 `original.txt` 存在直接事实矛盾 | 不自行编造调和结论，在 `status.code="partial"` 或 `uncertainties` 中逐条指明冲突并保留有据陈述 |
| 审计提示关键数字或区间丢失 | 立即补回对应数值与比较基准，禁止以模糊表述替代 |

## 五、运行预算与真实性约束

- Harbor 执行预算：64 次模型请求 / 900 秒 / 单次响应含推理 16384 tokens；
- 离线无网运行，严禁依赖外部检索或凭据；不得伪造文件、引文、修改前后原文或软件校验通过状态。
