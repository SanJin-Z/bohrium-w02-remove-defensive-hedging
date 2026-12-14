# W02｜去除稿件中的冗余防御性表达（DW02）

面向科研论文讨论稿的去冗余防御性表达 Skill，对照研究记录清理无据疑虑、稻草人先立后否与空泛元警示，完整保真核心数值、阴性结果与研究设计边界，并严格交付 DW02 UTF-8 JSON 契约。

## 目录结构

- `SKILL.md`：Skill 主入口与四分法审阅/交付规范
- `scripts/hedging_guard.py`：纯 Python 3 标准库 CLI（`inventory`、`audit`、`finalize`、`fail`）
- `references/hedging-taxonomy-and-examples.md`：冗余防御表达分类与改写对照指南
- `selftest/selftest.py`：临时目录离线自测脚本
- `SUBMISSION.md` / `GITHUB_URL.txt`：参赛说明与公开仓库索引
