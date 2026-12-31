---
name: brief-compiler
description: Compile 10,000–100,000+ word business research reports, competitive analyses, budget pitches, regulatory audits, industry onboarding guides, portfolio status updates, or noisy ASR meeting transcripts into Brief IR v1.6 zero-CDN interactive Living Decision Briefs, physically sanitized external HTML decks, CEO Portfolio Synergy Hubs, and 3-minute dual-speaker adversarial audio briefings.
---

# Brief Compiler Skill (Cognitive Brief · Brief IR v1.6)

> **Official Repository**: `https://github.com/luoxi965-hub/cognitive-brief`  
> *An LLVM-inspired cognitive compression protocol and offline interactive brief compiler for AI agents.*  
> Compatible out-of-the-box with **Claude Code**, **OpenAI Codex CLI**, **OpenCode**, **Google Antigravity**, **Orca**, and **Cursor**:
> ```bash
> git clone https://github.com/luoxi965-hub/cognitive-brief.git
> mkdir -p .agents/skills && ln -s "$(pwd)/cognitive-brief/skills/brief-compiler" .agents/skills/brief-compiler
> ```

## 1. Core Repository References

Assuming `<BRIEF_IR_ROOT>` is the root of this repository:
- Formal JSON Schema (Draft 2020-12): `<BRIEF_IR_ROOT>/spec/brief-ir.schema.json`
- Adversarial Red-Team Rubric: `<BRIEF_IR_ROOT>/prompts/red-team-critic.md`
- 30-Second Corpus Scaffolder CLI: `<BRIEF_IR_ROOT>/compiler/scaffold_ir.py`
- Validator, 6-Dim Cognitive Linter & HTML Compiler: `<BRIEF_IR_ROOT>/compiler/compile_brief.py`
- Editorial UI & Physical Sanitization Engine: `<BRIEF_IR_ROOT>/compiler/v1_template.py`
- Dual-Speaker Audio & Millisecond Timeline Compiler: `<BRIEF_IR_ROOT>/compiler/compile_audio.py`
- CEO Portfolio Synergy Hub Compiler: `<BRIEF_IR_ROOT>/compiler/compile_hub.py`
- Zero-Server Live Studio Playground Compiler: `<BRIEF_IR_ROOT>/compiler/compile_playground.py`

## 2. Standard 6-Step Compilation Workflow

### Step 1: Corpus Intake & 8-Archetype Cognitive Fit Routing (`meta.archetype`)
Count exact non-whitespace source words (`meta.source_words`) or run `scaffold_ir.py` on a Markdown/TXT directory, then route to the exact task-isomorphic archetype:
1. `domain_onboarding` (0→1 unfamiliar industry guide): Known-to-Unknown Bridge + Single-Order Waterfall & 3-Flow Lanes + `3×2` Sect Compass.
2. `landscape` (industry value-chain scan): SVG Marimekko Profit-Pool Width × Margin Heatmap.
3. `competitive` (competitor positioning): 16-Slot Zero-Overlap Dual-Axis SVG 2×2 Quadrant + `Diff-Only` Decisive Table.
4. `feasibility` (regulatory / hardware / supply-chain audit): Narrowing Veto Kill-Funnel + 3-Question Anti-Bluff Quiz.
5. `pitch_budget` (venture pitch / unit economics): DuPont Driver Tree + 3-Scenario Presets + Tornado Sensitivity + Stage-Gate Lockups.
6. `tradeoff_decision` (multi-option architecture/strategy selection): Sticky Dynamic-Weight Pareto Arena + Flip-Threshold Algebraic Solver.
7. `progress_pulse` (weekly executive triage): Green-Muted Exception Delta Board & Red-Line Signoffs.
8. `meeting_debrief` (noisy ASR meeting/interview decoding): ASR Jargon Errata Bar + Surface-vs-Subtext 3-Column Matrix + Consensus/Gray-Zone Split + Ball-in-Court (`us`/`partner`/`client`) Tracker.

### Step 2: Defeat the Curse of Knowledge (`schema_hook` + `glossary` + `socratic_reflexes`)
- Write a `<= 45` char everyday analogy in `meta.schema_hook`.
- Extract `>= 3` domain jargon terms (with `aliases`) into `glossary` for inline X-Ray decoding.
- Add `2–3` `socratic_reflexes` (`a <= 60` chars, bound to `anchor_id`) answering the decision-maker's first instinctive follow-up questions.

### Step 3: Zero-Hallucination L3 Evidence & Cowan `4±1` Spatial Mindmap
- Populate `l3_evidence_index` strictly from verbatim source excerpts with real file & line locations (mark sensitive internal notes `"internal_only": true`).
- Build `mindmap` with `>= 2` orthogonal `lenses`; every node must obey `len(children) <= 4` (`LINT_COWAN_CHUNK`).

### Step 4: Adversarial Red-Team Review & Silent-First 4-Beat Split-Screen Choreography
- Follow `prompts/red-team-critic.md`: include `>= 2` severe `objections` and balanced 3-tier `claims` (`firsthand_green`, `external_amber`, `assumption_red`).
- Author `4–5` beats in `director_walkthrough` (each with `executive_note` and `slide_headline + focal_kpi <= 65` chars). If `demo_overrides` is used, ensure exact AST formula match (`LINT_DEMO_KPI_MISMATCH`).

### Step 5: CLI Compilation & Strict Cognitive Gate Verification
```bash
# 0. Optional 30-second starter draft from a local Markdown/TXT folder
python3 compiler/scaffold_ir.py --docs-dir path/to/docs --output my_brief.ir.json --title "Project Decision Brief"

# 1. Strict 7-gate cognitive lint & 0-100 profiler score
python3 compiler/compile_brief.py --input my_brief.ir.json --lint-only --strict

# 2. Optional dual-speaker neural audio compilation (edge-tts / macOS say / dry-run)
python3 compiler/compile_audio.py --input my_brief.ir.json --output-mp3 my_brief.mp3 --output-manifest my_brief_manifest.json --provider edge

# 3. Compile 100% self-contained offline HTML (with 3-Gear Cognitive Gearbox & Physical Clean Export)
python3 compiler/compile_brief.py --input my_brief.ir.json --output my_brief.html --strict

# 4. Build Portfolio Synergy Hub & Live Playground
python3 compiler/compile_hub.py --input-dir examples --output examples/index.html
python3 compiler/compile_playground.py --input-dir examples --output examples/playground.html
```

### Step 6: Dual-Viewport & Physical Sanitization QA
Verify zero console errors, zero horizontal overflow on desktop (`1440×900`) and mobile (`390×844`), mobile verdict `y < 340px`, touch targets `>= 44px`, and zero leakage of `objections` / `assumption_red` / `internal_only` in exported `*_external_clean.html`.
