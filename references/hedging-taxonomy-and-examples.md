# 冗余防御性表达四分法与改写对照指南

## 1. 什么属于必须清理的“冗余防御性表达”

1. **无据干扰因素罗列**：研究记录（`evidence.md`）中根本没有测量、提及或报告某些干扰因素，但讨论稿中出现“然而，由于未测量的环境波动、操作人员差异或潜在未知混杂因素可能带来偏倚，该结果需谨慎解读”。
2. **稻草人先立后否（Overclaim-and-Retreat）**：先写“这一机制有望推广至所有工业体系/全人群”，紧接着又写“但必须指出当前仅在单一体系下观察到，切不可轻易外推”。正确做法是直接写清“在当前……体系与……条件下观察到……”。
3. **反复削弱已有发现的空泛退让**：在正面陈述结果和具体条件后，段尾再次重复“总体而言，鉴于上述种种局限，本研究的结论仍具有初步性，读者应保持高度警惕/尚待更多验证方能成立”。
4. **与数据力度不符的过度弱化**：研究已报告明确的统计检验（如 $p < 0.01$、95% CI 不包含零值），却被改写或残留为“似乎可能略有微弱趋势”。

## 2. 什么属于必须保留的“必要科学边界”

- **研究设计限制**：非随机对照、横断面观察、单中心回顾性设计、小样本探索等；
- **阴性结果与零差异**：某亚组或次要指标未达显著差异、某干预在低剂量下未观察到效应；
- **材料明确报告的局限与适用范围**：如“仅在中试 50 L 反应器下完成测试，尚未开展千升级放大验证”；
- **作者明确的后续计划**：如“下一步将开展多中心随机对照验证”。

## 3. 合成对照示例（虚构教学示例，非固定案例）

- **原稿句**：`Our catalyst achieved 92.4% conversion at 350 °C (95% CI: 90.1%–94.7%), demonstrating universal applicability across all industrial feedstocks. Nevertheless, unmeasured impurities, reactor aging, and operator variability may severely confound these findings, so readers should treat our results with extreme caution despite the non-randomized batch design.`
- **问题定位**：
  1. `demonstrating universal applicability across all industrial feedstocks` + `so readers should treat...` 属于先立后否的稻草人转折；
  2. `unmeasured impurities, reactor aging, and operator variability` 若 `evidence.md` 未报告，属于无据疑虑罗列；
  3. `extreme caution` 属于空泛元警示；
  4. `92.4% conversion at 350 °C (95% CI: 90.1%–94.7%)` 与 `non-randomized batch design` 属于必须保留的真实数据与设计边界。
- **保真修订句**：`Under the tested conditions at 350 °C, the catalyst achieved 92.4% conversion (95% CI: 90.1%–94.7%) in a non-randomized batch setup.`
