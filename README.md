# Cognitive Brief (Brief IR v1.6)

<p align="center">
  <em>An LLVM-inspired cognitive compression protocol and offline interactive brief compiler for AI agents</em>
</p>

<p align="center">
  <strong>English</strong> · <a href="./README_ZH.md">简体中文旗舰文档 (README_ZH.md)</a> · <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/promo.html?lang=en">Launch Film (EN / 中文)</a> · <a href="./docs/whitepaper.md">Architecture Whitepaper (670+ Lines)</a> · <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/">Live Showcase Hub</a> · <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/playground.html">Browser Live Playground</a>
</p>

<p align="center">
  <img alt="Schema Version" src="https://img.shields.io/badge/Brief_IR-v1.6_(Draft_2020--12)-1D4ED8" />
  <img alt="Runtime" src="https://img.shields.io/badge/Python_3_Stdlib-Zero_Dependencies-059669" />
  <img alt="Security" src="https://img.shields.io/badge/Offline_HTML-Zero_CDN_%26_Zero_eval()-0F172A" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT-B45309" />
</p>

> **Stop summarizing 50,000-word AI research into lossy 3-bullet TL;DRs.**  
> In the multi-agent era, LLMs generate tens of thousands of words in minutes, while human working memory remains biologically locked at **$4 \pm 1$ chunks** (Cowan, 2001). **Brief IR** treats the human brain as a target hardware architecture—compiling sprawling research, competitive teardowns, financial models, regulatory audits, and noisy meeting transcripts into **verifiable, task-isomorphic, 100% offline Living Decision Briefs** with **1-click physical sanitization for external client sharing**.

### Official Launch Film (90s · English & 中文)

<p align="center">
  <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/promo.html?lang=en">
    <img src="./examples/assets/cover_16x9_en.jpg" alt="Watch the Brief IR v1.6 Official Launch Film (EN / 中文)" width="100%" />
  </a>
</p>

<p align="center">
  <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/promo.html?lang=en"><strong>▶ Watch Online (English · 1:30)</strong></a> ·
  <a href="https://luoxi965-hub.github.io/cognitive-brief/examples/promo.html?lang=zh"><strong>▶ 在线观看（简体中文 · 1:42）</strong></a> ·
  <a href="https://github.com/luoxi965-hub/cognitive-brief/releases/download/v1.6.0/brief_ir_promo_en_1080p.mp4">English 1080p MP4</a> (<a href="https://github.com/luoxi965-hub/cognitive-brief/releases/download/v1.6.0/brief_ir_promo_en_1080p.srt">SRT</a>) ·
  <a href="https://github.com/luoxi965-hub/cognitive-brief/releases/download/v1.6.0/brief_ir_promo_zh_1080p.mp4">中文 1080p MP4</a> (<a href="https://github.com/luoxi965-hub/cognitive-brief/releases/download/v1.6.0/brief_ir_promo_zh_1080p.srt">SRT</a>) ·
  <a href="https://github.com/luoxi965-hub/cognitive-brief/releases/tag/v1.6.0">Release v1.6.0</a>
</p>

---

## Why Brief IR? (The Verification Debt Crisis)

| Failure Mode of Raw AI Reports & Decks | How Brief IR v1.6 Solves It at the Protocol & Compiler Level |
|---|---|
| **Verification Debt & Hallucinations** | **3-Tier Epistemic Triage (`🟢 Firsthand` / `🟡 External` / `🔴 Assumption`)** + mandatory adversarial red-team `objections` + **100% `anchor_id` grounding** to verbatim source excerpts (`LINT_GROUNDING_MISSING`). |
| **One-Size-Fits-All Bullet Lists** | **8 Cognitive-Fit Archetypes** (Vessey, 1991): automatically maps the problem structure to interactive Marimekko profit pools, zero-overlap 2×2 quadrants, veto kill-funnels, AST-verified DuPont sandboxes, dynamic Pareto arenas, or ASR subtext decoders. |
| **Working-Memory Overload** | **Progressive Focus Hero** (`≤ 4` visual chunks above the fold; mobile verdict guaranteed at `y < 340px`) + hard compiler gate `LINT_COWAN_CHUNK` blocking any mindmap node with `> 4` children. |
| **Awkward Auto-Play Audio in Meetings** | **Silent-First 20-Second Split-Screen Keynote**: `← / →` arrow keys step through 4 beats silently with crisp `executive_note` takeaways on the left (42%) and live interactive spotlight views on the right (58%), plus optional `-16 LUFS` dual-speaker adversarial audio. |
| **Variable Human Cognitive Energy** | **3-Gear Cognitive Energy Gearbox (`Z` shortcut)**: instant switch between **`⚡ 10s Zen Card`** (10% battery), **`🎯 Standard Decision Canvas`** (50% battery), and **`🔬 50:50 Side-by-Side Audit View`** (100% contract-signing battery, 0ms verbatim lookup). |
| **Internal Secrets Leaking to Clients** | **Inline Micro-Edit + 1-Click Physical Sanitized External HTML Export (`*_external_clean.html`)**: physically strips all `objections`, `assumption_red` claims, `internal_only` fields, source paths, internal names, and debate audio from both JSON and DOM (0 byte-level leakage, ~85% smaller file). |

---

## The 8 Cognitive-Fit Archetypes (`meta.archetype`)

Every brief in [`examples/`](./examples/) is a 100% self-contained, zero-CDN offline HTML file ready for double-click viewing or GitHub Pages hosting:

| # | Archetype ID | When to Use | Bespoke Interactive Visual Topology | Public Showcase Example (`examples/`) |
|---:|---|---|---|---|
| 1 | **`domain_onboarding`** | 0→1 rapid mental model for an unfamiliar industry | **Known-to-Unknown Bridge** + **$100 Unit-Order 6-Stage Waterfall & 3-Flow Lanes** + **`3×2` Sect Fit Compass** | [`01_crossborder_onboarding.html`](./examples/01_crossborder_onboarding.html) |
| 2 | **`landscape`** | Industry value-chain & profit-pool positioning | **SVG Marimekko Width × Gross-Margin Heatmap** + bottleneck drill-down cards | [`02_iiot_alliance_landscape.html`](./examples/02_iiot_alliance_landscape.html) |
| 3 | **`competitive`** | Competitor positioning & asymmetric wedge strategy | **16-Slot Pairwise Zero-Overlap Dual-Axis SVG 2×2 Quadrant** + **`Diff-Only` Decisive Table** | [`03_desktop_ai_competitive.html`](./examples/03_desktop_ai_competitive.html) |
| 4 | **`feasibility`** | Regulatory, legal, hardware BOM, or supply-chain audit | **Visually Narrowing Veto Kill-Funnel** + **3-Question Anti-Bluff Verification Quiz** | [`04_web3_compliance_feasibility.html`](./examples/04_web3_compliance_feasibility.html) |
| 5 | **`pitch_budget`** | Venture pitch, budget request, or SaaS unit economics | **Zero-`eval` AST DuPont Driver Tree** + **3 What-If Scenario Presets** + **±10% Tornado Sensitivity** + **Stage-Gate Lockups** | [`05_sheetmetal_cad_pitch.html`](./examples/05_sheetmetal_cad_pitch.html) |
| 6 | **`tradeoff_decision`** | Multi-option architecture or market-entry selection | **Sticky Dynamic-Weight Pareto Arena** + **Algebraic Runner-Up Flip-Threshold Solver** | [`06_ecommerce_cs_tradeoff.html`](./examples/06_ecommerce_cs_tradeoff.html) |
| 7 | **`progress_pulse`** | Multi-project weekly executive standup & exception triage | **Green-Muted Exception Delta Board** (auto-collapses steady items; highlights deltas & red-line blockers) | [`07_fde_portfolio_pulse.html`](./examples/07_fde_portfolio_pulse.html) |
| 8 | **`meeting_debrief`** | Noisy ASR client/partner meeting transcript decoding | **ASR Jargon Errata Bar** + **Surface-Quote vs. Subtext vs. Counter-Play Matrix** + **Consensus/Gray-Zone Split** + **Ball-in-Court Tracker** | [`08_medtech_clinical_debrief.html`](./examples/08_medtech_clinical_debrief.html) |

Plus three portfolio-level offline web apps in [`examples/`](./examples/):
- **[`examples/index.html`](https://luoxi965-hub.github.io/cognitive-brief/examples/)** — **CEO Morning Hub & Portfolio Synergy Constellation**: zero-navigation 30-second Quick Peek approval drawer + interactive zero-overlap SVG Bezier constellation clustering projects around 3 strategic compounding engines.
- **[`examples/playground.html`](https://luoxi965-hub.github.io/cognitive-brief/examples/playground.html)** — **Zero-Server Browser Live Studio**: no Python required; load any of the 8 archetype templates, test 1-click gate-violation injection, and run the 6-dimension JS Cognitive Load Linter live in your browser.
- **[`examples/benchmark_10x.html`](https://luoxi965-hub.github.io/cognitive-brief/examples/benchmark_10x.html)** — **Empirical Evolution & Academic Benchmark**: tracks 8 protocol generations (`G0` → `G8`) and maps 6 classic HCI / cognitive science papers to concrete compiler gates.

---

## Architecture & Seven Blocking Cognitive Linter Gates

```mermaid
flowchart LR
  Raw["10k–120k Word Corpus<br/>(.md / .txt / ASR Transcripts)"] --> Scaf["scaffold_ir.py<br/>30s Heuristic Routing & L3 Slicing"]
  Scaf --> Critic["Adversarial Red-Team Pass<br/>(prompts/red-team-critic.md)"]
  Critic --> IR["Brief IR v1.6<br/>(.ir.json · Schema 2020-12)"]
  IR --> Linter["compile_brief.py --strict<br/>7 Cognitive Gates + Safe AST Check"]
  Linter --> HTML["Living Decision Brief (.html)<br/>3-Gear Gearbox + Bezier Mindmap"]
  HTML --> Clean["1-Click Physical Sanitization<br/>(*_external_clean.html · 0 Leaks)"]
  IR --> Hub["compile_hub.py & compile_playground.py<br/>Portfolio Synergy Graph & Live Studio"]
```

`compile_brief.py --strict` enforces **7 hard cognitive & security gates** before emitting HTML:
1. **L0 Cognitive Budget (`LINT_BUDGET_*` / `LINT_TTFI_HOOK`)**: `verdict <= 60` chars, `delta <= 80` chars, `actions <= 3`, `schema_hook <= 45` chars, `socratic_reflexes.a <= 60` chars.
2. **Cowan `4±1` Working-Memory Gate (`LINT_COWAN_CHUNK`)**: `>= 2` orthogonal mindmap lenses; every parent node strictly `<= 4` direct children.
3. **Adversarial Red-Team Gate (`LINT_REDTEAM_*`)**: `>= 2` critical/high objections; blocks all-green sycophantic claim sets in `--strict` mode.
4. **100% Verbatim Grounding (`LINT_GROUNDING_MISSING`)**: every `anchor_id` across canvas, mindmap, claims, walkthrough, and audio must resolve in `l3_evidence_index`.
5. **Zero-`eval` Isomorphic AST Sandbox (`LINT_FORMULA_UNSAFE` / `LINT_DEMO_KPI_MISMATCH`)**: whitelisted arithmetic/boolean AST in Python + recursive-descent parser in JS; mathematically verifies walkthrough `demo_overrides` against sandbox formulas at compile time.
6. **Mayer Dual-Channel Anti-Redundancy (`LINT_MAYER_*`)**: `slide_headline + focal_kpi <= 65` chars, mandatory `executive_note`, and low character 2-gram overlap with spoken audio turns.
7. **Adversarial Dual-Speaker Audio Gate (`LINT_AUDIO_*`)**: `450–1,200` words (~3 min) with challenger speaker ratio `>= 25%`.

---

## 30-Second Quickstart (Zero Third-Party Python Dependencies)

Requires **Python 3.10+** (100% standard library; `pip install` is not required for core compilation, linting, scaffolding, hub, or playground).

```bash
# 0. Clone the repository (zero third-party pip packages needed)
git clone https://github.com/luoxi965-hub/cognitive-brief.git
cd cognitive-brief

# 1. Run the full test suite + byte-level zero-privacy scanner
python3 -W error -m unittest discover -s tests -v

# 2. Scaffold a valid Brief IR draft from any folder of Markdown / TXT notes
mkdir -p /tmp/my_research && printf "# Market Notes\nCore pilot cap: $1,200. Gross margin: 78%%.\n" > /tmp/my_research/notes.md
python3 compiler/scaffold_ir.py \
  --docs-dir /tmp/my_research \
  --output /tmp/my_brief.ir.json \
  --title "Q1 Pilot Decision Brief"

# 3. Run the 6-dimension Cognitive Load Linter (0-100 score) & compile offline HTML
python3 compiler/compile_brief.py \
  --input /tmp/my_brief.ir.json \
  --output /tmp/my_brief.html \
  --strict

# 4. Rebuild the 8-archetype Showcase Hub, Live Playground & Benchmark Page
python3 compiler/compile_hub.py --input-dir examples --output examples/index.html
python3 compiler/compile_playground.py --input-dir examples --output examples/playground.html
python3 compiler/compile_benchmark.py --input-dir examples --output examples/benchmark_10x.html
```

*(Optional)* To synthesize `-16 LUFS` dual-speaker neural audio podcasts with millisecond-aligned `beats_timeline`:
```bash
# Supports --provider edge (via edge-tts + ffmpeg), --provider say (macOS offline), or --provider dry-run
python3 compiler/compile_audio.py \
  --input examples/05_sheetmetal_cad_pitch.ir.json \
  --output-mp3 /tmp/pitch.mp3 \
  --output-manifest /tmp/pitch_manifest.json \
  --provider dry-run
```

---

## One-Line Skill Installation for AI Coding Agents

Mount [`skills/brief-compiler`](./skills/brief-compiler/SKILL.md) into your favorite multi-agent harness so your agents can compile deep research directly into Living Decision Briefs:

```bash
git clone https://github.com/luoxi965-hub/cognitive-brief.git

# Claude Code (project or global skill)
mkdir -p .claude/skills && ln -s "$(pwd)/cognitive-brief/skills/brief-compiler" .claude/skills/brief-compiler

# Codex CLI / OpenCode / Google Antigravity / Orca (standard .agents/skills layout)
mkdir -p .agents/skills && ln -s "$(pwd)/cognitive-brief/skills/brief-compiler" .agents/skills/brief-compiler
```

---

## Repository Layout

```text
.
├── LICENSE                          # MIT License
├── README.md                        # English flagship documentation
├── README_ZH.md                     # Full Simplified Chinese documentation (简体中文完整文档)
├── spec/
│   └── brief-ir.schema.json         # Brief IR v1.6 JSON Schema (Draft 2020-12, backward-compatible to v0.1)
├── compiler/
│   ├── compile_brief.py             # Validator, 6-Dim Cognitive Load Profiler & Living HTML Compiler
│   ├── v1_template.py               # Paper & Obsidian Editorial UI, 8 Archetype Canvases & Physical Sanitizer
│   ├── scaffold_ir.py               # 30-second corpus scanner & heuristic archetype router CLI
│   ├── compile_audio.py             # Dual-speaker audio & millisecond beat-alignment compiler
│   ├── compile_hub.py               # CEO Morning Hub & SVG Portfolio Synergy Constellation compiler
│   ├── compile_playground.py        # Zero-server browser Live Studio & JS 6-Dim Linter compiler
│   └── compile_benchmark.py         # Empirical cognitive compression benchmark compiler
├── prompts/
│   └── red-team-critic.md           # Adversarial red-team anti-slop & 3-tier epistemic triage protocol
├── skills/
│   └── brief-compiler/SKILL.md      # Cross-harness agent skill definition
├── docs/
│   └── whitepaper.md                # 670+ line formal architecture whitepaper & geometric proofs
├── examples/                        # 8 fully sanitized public briefs (all 8 archetypes) + Hub + Playground + Benchmark
└── tests/
    ├── test_compiler.py             # Full compiler, AST safety, geometry, sanitization & 0-dead-link test suite
    └── test_privacy_zero_leak.py    # Zero-knowledge SHA-256 & path/secret byte-level privacy gate
```

---

## 简体中文速览（详见 [`README_ZH.md`](./README_ZH.md)）

**Brief IR v1.6** 是面向多 Agent 时代的**人类认知压缩中间表示协议与零外链离线活体简报编译器**。它基于 Vessey 认知匹配、Cowan `4±1` 工作记忆极限、Mayer 双通道去冗余与 Bederson 空间心智锚定等 6 大经典人因理论，将数万字商业调研、竞品拆解、预算沙盘、法规穿透与高噪会议 ASR 逐字稿，编译为覆盖 **8 大认知母型** 的交互式决策简报、**一键物理脱敏对外提案页（`*_external_clean.html`）**、**CEO 跨项目战略复利星图（`examples/index.html`）** 与 **零环境浏览器实时编译工坊（`examples/playground.html`）**。完整中文教程与原理说明请参阅 **[`README_ZH.md`](./README_ZH.md)** 与 **[`docs/whitepaper.md`](./docs/whitepaper.md)**。

---

## License

Released under the [MIT License](./LICENSE).
