# IFRS 9 Expected Credit Loss (ECL) Engine + Local LM Studio (`ifrs9-ecl-credit-loss-engine`)

> **Beginner-Friendly Bilingual Guide (English Primary + 中文详解)**  
> A **zero-dependency** banking & actuarial accounting engine implementing **IFRS 9 Stage 1 (12-Month ECL), Stage 2 (Lifetime ECL on SICR), and Stage 3 (Credit-Impaired)** staging with Base/Upside/Downside macro weighting and native **local LM Studio (`http://localhost:1234/v1`)** Audit Committee memos.  
> 零依赖银行与精算 **IFRS 9 预期信用损失（ECL）** 拨备引擎：自动划分三阶段（12 个月 / 存续期 SICR / 已违约），支持多宏观情景加权折现，并原生接入本地 **LM Studio** 生成审计委员会备忘录。

---

## Step-by-Step Quickstart | 零基础分步运行指南

```bash
git clone https://github.com/TurkeyKai/ifrs9-ecl-credit-loss-engine.git
cd ifrs9-ecl-credit-loss-engine
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m ifrs9_ecl --report docs/sample_ecl_report.html
open docs/sample_ecl_report.html
```

---

## Author | 作者

**Kai Teng (滕凯)** — Honours B.Sc. Specialist in Actuarial Science, University of Toronto · SOA Affiliate Member · [Portfolio](https://turkeykai.github.io)
