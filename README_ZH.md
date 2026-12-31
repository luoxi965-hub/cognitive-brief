# Cognitive Brief（Brief IR v1.6）—— 面向 AI Agent 的人类认知压缩协议与零外链活体决策简报编译器

<p align="center">
  <em>An LLVM-inspired cognitive compression protocol and offline interactive brief compiler for AI agents</em>
</p>

<p align="center">
  <a href="./README.md">English Documentation (README.md)</a> · <strong>简体中文</strong> · <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/promo.html?lang=zh">官方宣传片（中 / EN）</a> · <a href="./docs/whitepaper.md">架构与数学白皮书（670+ 行）</a> · <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/">早会总控与复利星图</a> · <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/playground.html">浏览器实时编译工坊</a>
</p>

> **拒绝把 5 万字深度调研压成丢失边界条件的 3 句话有损摘要（TL;DR）。**  
> 在多 Agent 并发调研时代，AI 生产 5 万字报告只需 15 分钟，但人类决策者的工作记忆上限永远锁死在 **$4 \pm 1$ 个意义组块**（Cowan, 2001）。**Brief IR** 借鉴现代编译器（LLVM IR）思想，把人类大脑视为目标执行硬件——通过强类型协议与 7 道认知负荷硬门禁，将万字商业调研、竞品评估、财务预算、合规核查与高噪会议 ASR 逐字稿，无损编译为**可溯源、可推演、100% 零外链离线的活体决策简报（Living Decision Brief）**，并支持**一键物理剥离内部底牌导出对外客户汇报版 HTML**。

### 官方宣传片（1080p · 中英双语）

<p align="center">
  <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/promo.html?lang=zh">
    <img src="./examples/assets/cover_16x9_zh.jpg" alt="观看 Brief IR v1.6 官方宣传片（简体中文 / English）" width="100%" />
  </a>
</p>

<p align="center">
  <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/promo.html?lang=zh"><strong>▶ 在线观看（简体中文 · 1:42）</strong></a> ·
  <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/promo.html?lang=en"><strong>▶ Watch Online (English · 1:30)</strong></a> ·
  <a href="https://github.com/luoxi965-hub/cognitive-brief/releases/download/v1.6.0/brief_ir_promo_zh_1080p.mp4">中文 1080p MP4</a>（<a href="https://github.com/luoxi965-hub/cognitive-brief/releases/download/v1.6.0/brief_ir_promo_zh_1080p.srt">SRT 字幕</a>）·
  <a href="https://github.com/luoxi965-hub/cognitive-brief/releases/download/v1.6.0/brief_ir_promo_en_1080p.mp4">English 1080p MP4</a>（<a href="https://github.com/luoxi965-hub/cognitive-brief/releases/download/v1.6.0/brief_ir_promo_en_1080p.srt">SRT</a>）·
  <a href="https://github.com/luoxi965-hub/cognitive-brief/releases/tag/v1.6.0">Release v1.6.0</a>
</p>

---

## 一、直击痛点：传统 AI 长文与 PPT 的六大认知断崖

| 传统万字长文 / AI 幻灯片的致命痛点 | Brief IR v1.6 协议与编译器硬落地机制 |
|---|---|
| **核验债危机（真假混杂不敢拍板）** | **独立红队对抗（`objections >= 2`）+ 三色信任分级（`🟢一手实证` / `🟡外部核验` / `🔴待验假设`）+ 100% `anchor_id` 逐字原文抽屉溯源**（悬空锚点直接阻断编译）。 |
| **千篇一律塞进列表模板（认知失配）** | **8 大认知匹配母型（Vessey, 1991）**：要预算给杜邦驱动树与龙卷风敏感度，比方案给动态权重帕累托竞技场，查合规给逐级收窄否决漏斗，复盘访谈给 ASR 勘误与潜台词球权矩阵。 |
| **首屏仪表盘轰炸与巨型蜘蛛网导图** | **首屏渐进聚焦**（顶栏压入 52px 单体检胶囊，首屏仅 `≤ 4` 干净组块，手机端核心结论稳居 `y < 340px`）+ **空间锚定零跳动真 SVG 三次贝塞尔导图**（强制任意节点 `children <= 4`）。 |
| **开会点开自动公放社死、讲解与图表脱节** | **Silent-First 静音优先 20 秒分屏汇报台**：默认绝对静音，按键盘 `← / →` 20 秒刷完左屏（42%）4 幕总监静音手记，右屏（58%）同屏联动实时交互画布特写；通勤可一键开启双人对抗播客。 |
| **同一人早中晚脑力带宽相差 10 倍** | **人脑剩余电量三挡变速箱（快捷键 `Z`）**：`⚡ 10秒极简挡`（全屏留白单卡拍板）↔ `🎯 标准决策挡`（分屏台 + 8 母型画布）↔ `🔬 并排审计挡`（左论断 × 右原文 **0ms 同屏对账**）。 |
| **看完带内部底价的内参后无法直接外发** | **就地文字微调（`localStorage` 记忆）+ 一键导出物理脱敏对外版 HTML（`*_external_clean.html`）**：从 JSON 与 DOM **物理彻底销毁**红队家丑、红标未证假设、`internal_only` 底价、内部路径与辩论音频（源码敏感词命中恒为 `0`，体积瘦身 ~85%）。 |

---

## 二、编译流水线与架构总览

```mermaid
flowchart LR
  Corpus["多源业务语料 (.md / .txt)<br/>行业调研 · 预算案 · 妙记 ASR"] --> Scaf["scaffold_ir.py<br/>30 秒字数统计 · 8 母型路由 · 行号切片"]
  Scaf --> Red["独立红队去水与三色审稿<br/>(prompts/red-team-critic.md)"]
  Red --> IR["Brief IR v1.6 (.ir.json)<br/>JSON Schema Draft 2020-12"]
  IR --> Compiler["compile_brief.py --strict<br/>7 道认知门禁 + 零 eval AST 验算"]
  Compiler --> Brief["离线活体决策简报 (.html)<br/>三挡变速箱 + 空间锚定贝塞尔导图"]
  Brief --> Clean["一键物理脱敏对外提案页<br/>(*_external_clean.html · 零底牌泄露)"]
  IR --> Hub["compile_hub.py / compile_playground.py<br/>跨项目战略复利星图 & 实时编译工坊"]
```

---

## 三、八大认知匹配母型全景矩阵（附 `examples/` 离线在线直开示范）

[`examples/`](./examples/) 目录下内置了 **100% 物理脱敏、零外链 CDN** 的全套公开示范网页（无需启动服务器，直接双击打开或开启 GitHub Pages 即可完整交互）：

| # | 母型枚举 ID | 典型决策 / 学习场景 | 专属 L1 交互视觉拓扑组件 | 公开脱敏示范页面（`examples/`） |
|---:|---|---|---|---|
| 1 | **`domain_onboarding`** | 0→1 跨界进入陌生行业全景科普 | **已知锚未知破冰桥** + **`$100` 单笔 6 色阶剥皮瀑布与三流泳道** + **`3×2` 门派基因罗盘** | [`01_crossborder_onboarding.html`](./examples/01_crossborder_onboarding.html) |
| 2 | **`landscape`** | 产业链上下游调研与高毛利卡位 | **SVG Marimekko 比例池宽 × 毛利色深阶梯热力图** + 卡脖子指数下钻卡 | [`02_iiot_alliance_landscape.html`](./examples/02_iiot_alliance_landscape.html) |
| 3 | **`competitive`** | 竞品生态位拆解与不对称突围 | **16 方位双轴零碰撞 SVG 2×2 生态位象限** + **`Diff-Only` 决胜差异对比表** | [`03_desktop_ai_competitive.html`](./examples/03_desktop_ai_competitive.html) |
| 4 | **`feasibility`** | 法规穿透核查、硬件 BOM 与供应链排雷 | **视觉逐级收窄一票否决木桶漏斗** + **3 问实战话术防忽悠盲测卡** | [`04_web3_compliance_feasibility.html`](./examples/04_web3_compliance_feasibility.html) |
| 5 | **`pitch_budget`** | 新业务立项、申请预算、单位经济测算 | **零 `eval` AST 杜邦驱动树** + **三挡一键剧本胶囊** + **±10% 龙卷风敏感度** + **Stage-Gate 止损轴** | [`05_sheetmetal_cad_pitch.html`](./examples/05_sheetmetal_cad_pitch.html) |
| 6 | **`tradeoff_decision`** | 多路径战略比选、多技术架构同台赛马 | **左侧 Sticky 偏好滑块帕累托竞技场** + **亚军反超榜首临界权重代数求解器** | [`06_ecommerce_cs_tradeoff.html`](./examples/06_ecommerce_cs_tradeoff.html) |
| 7 | **`progress_pulse`** | 跨业务线周会 / 阶段进展异常分诊 | **绿灯稳态静音折叠胶囊** + **本期实质性 Delta 跃迁卡** + **红色熔断批示台** | [`07_fde_portfolio_pulse.html`](./examples/07_fde_portfolio_pulse.html) |
| 8 | **`meeting_debrief`** | 高噪商务会谈 / 客户访谈 ASR 逐字稿解码 | **ASR 行业黑话勘误条** + **表面原话 vs 潜台词 vs 应对三列矩阵** + **硬共识/灰区对照** + **球权归属看板** | [`08_medtech_clinical_debrief.html`](./examples/08_medtech_clinical_debrief.html) |

配套三大平台级离线单页应用：
- **[`examples/index.html`](https://luoxi965-hub.github.io/cognitive-brief/examples/)** —— **CEO 早会跨项目认知总控舱**：集成 **「跨项目战略复利星图（Portfolio Synergy Graph）」**（纯离线零重叠 SVG 贝塞尔星座拓扑，将跨行业项目聚类至三大底层复利引擎）与免跳页 **30 秒速览批阅抽屉**。
- **[`examples/playground.html`](https://luoxi965-hub.github.io/cognitive-brief/examples/playground.html)** —— **零服务端浏览器实时认知体检与编译工坊**：无需安装 Python，左侧一键切换 8 大母型真实 JSON、一键模拟门禁违规压测，右侧实时运行原生 JS 6 维认知负荷 Linter 并预览活体画布。
- **[`examples/benchmark_10x.html`](https://luoxi965-hub.github.io/cognitive-brief/examples/benchmark_10x.html)** —— **15× 认知压缩演进实证与学术基准页**：完整呈现 `G0 → G8` 八代协议演进数据与 6 大经典论文工程映射。

---

## 四、30 秒零依赖快速上手（纯 Python 3.10+ 标准库）

核心编译器、校验器、脚手架、总控舱与编译工坊均 **100% 基于 Python 3 标准库实现，无需 `pip install` 任何第三方包**。

```bash
# 0. 克隆仓库（100% Python 标准库，零 pip 依赖）
git clone https://github.com/luoxi965-hub/cognitive-brief.git
cd cognitive-brief

# 1. 运行全量单元测试 + 全字节零隐私泄露安全门禁（零告警）
python3 -W error -m unittest discover -s tests -v

# 2. 扫描任意本地 Markdown / TXT 目录，30 秒生成合法的 Brief IR 起步骨架
mkdir -p /tmp/demo_docs && printf "# 试点评估纪要\n首期验证预算上限 ¥8,000，目标软件毛利率 78%%，未达标即刻触发 Stage-Gate 止损。\n" > /tmp/demo_docs/01_note.md
python3 compiler/scaffold_ir.py \
  --docs-dir /tmp/demo_docs \
  --output /tmp/demo_brief.ir.json \
  --title "首期轻量试点立项决策简报"

# 3. 执行严格 7 道门禁体检并编译 100% 离线自包含活体 HTML
python3 compiler/compile_brief.py \
  --input /tmp/demo_brief.ir.json \
  --output /tmp/demo_brief.html \
  --strict

# 4. 一键重编译 Showcase 早会总控舱（含复利星图）、实时编译工坊与学术基准页
python3 compiler/compile_hub.py --input-dir examples --output examples/index.html
python3 compiler/compile_playground.py --input-dir examples --output examples/playground.html
python3 compiler/compile_benchmark.py --input-dir examples --output examples/benchmark_10x.html
```

*（可选扩展）* 如需合成 `-16 LUFS` 响度标准化的 3 分钟双人对抗神经语音播客及毫秒级 `beats_timeline` 对齐清单：
```bash
# 支持 --provider edge（需 edge-tts + ffmpeg）、--provider say（macOS 离线原生语音）或 --provider dry-run
python3 compiler/compile_audio.py \
  --input examples/05_sheetmetal_cad_pitch.ir.json \
  --output-mp3 /tmp/pitch.mp3 \
  --output-manifest /tmp/pitch_manifest.json \
  --provider dry-run
```

---

## 五、主流 AI Agent Harness 一行接入命令

本仓库内置标准化的 [`skills/brief-compiler/SKILL.md`](./skills/brief-compiler/SKILL.md)，支持一行软链挂载至各类 AI 编程与研究 Agent：

```bash
git clone https://github.com/luoxi965-hub/cognitive-brief.git

# 1. Claude Code（项目级或全局 Skill 挂载）
mkdir -p .claude/skills && ln -s "$(pwd)/cognitive-brief/skills/brief-compiler" .claude/skills/brief-compiler

# 2. OpenAI Codex CLI / OpenCode / Google Antigravity / Orca（标准 .agents/skills 目录）
mkdir -p .agents/skills && ln -s "$(pwd)/cognitive-brief/skills/brief-compiler" .agents/skills/brief-compiler
```

挂载后，直接对 Agent 下达指令：
> *“使用 `brief-compiler` 技能，把 `./research_notes/` 目录下的调研材料经红队去水与三色标核验，编译为 Brief IR v1.6 离线活体决策简报并更新总控舱。”*

---

## 六、深入阅读

- **形式化协议 Schema**：[`spec/brief-ir.schema.json`](./spec/brief-ir.schema.json)
- **独立红队审稿与去水准则**：[`prompts/red-team-critic.md`](./prompts/red-team-critic.md)
- **670+ 行完整架构与几何算法白皮书**：[`docs/whitepaper.md`](./docs/whitepaper.md)

---

## 开源许可（License）

本项目采用 [MIT License](./LICENSE) 开源许可协议。
