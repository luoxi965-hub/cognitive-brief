#!/usr/bin/env python3
"""
Brief IR v1.6 零服务端离线交互工坊编译器（Playground · 纯 Python 标准库，零外链 CDN，零 eval）。

自动从指定目录（默认 outputs/v1）抽取或合成全部 8 大认知母型（含 domain_onboarding 与 meeting_debrief）
的代表性示例 IR，生成 100% 离线自包含的 outputs/v1/playground.html：
  1. 左栏（42% 宽）：8 大母型一键示例加载器 + 一键模拟门禁违规压测 + 带行号/格式化 JSON 实时编辑器 +
     浏览器原生 JS 实现的 6 维认知负荷 Linter 实时红黄绿打分仪表盘（精确到 JSON Path）；
  2. 右栏（58% 宽）：实时活体简报沙盒预览（覆盖首屏类比锚点、定海神针裁决、8 大母型专属可视化拓扑摘要、
     Cowan 4±1 思维导图结构与三色证据溯源核验），支持一键下载 .ir.json 与复制 CLI 编译命令；
  3. Paper & Obsidian 浅/深双主题切换，桌面 1440×900 与手机 390×844 零横向溢出、全部交互控件 >= 44px。

用法示例：
  python3 compiler/compile_playground.py --input-dir outputs/v1 --output outputs/v1/playground.html
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

COMPILER_DIR = Path(__file__).resolve().parent
if str(COMPILER_DIR) not in sys.path:
    sys.path.insert(0, str(COMPILER_DIR))

import scaffold_ir as scf  # noqa: E402

ARCHETYPES_SPEC: list[tuple[str, str, str]] = [
    ("domain_onboarding", "1 · 行业入门", "01_crossborder_onboarding.ir.json"),
    ("landscape", "2 · 利润池", "02_iiot_alliance_landscape.ir.json"),
    ("competitive", "3 · 竞品象限", "03_desktop_ai_competitive.ir.json"),
    ("feasibility", "4 · 证伪漏斗", "04_web3_compliance_feasibility.ir.json"),
    ("pitch_budget", "5 · 预算沙盘", "05_sheetmetal_cad_pitch.ir.json"),
    ("tradeoff_decision", "6 · 权衡赛马", "06_ecommerce_cs_tradeoff.ir.json"),
    ("progress_pulse", "7 · 进展脉冲", "07_fde_portfolio_pulse.ir.json"),
    ("meeting_debrief", "8 · 会谈解码", "08_medtech_clinical_debrief.ir.json"),
]


def _safe_json(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def _build_fallback_sample(archetype: str, label: str) -> dict[str, Any]:
    docs = [
        (
            "sample_notes.md",
            f"# {label} 示例语料\n\n核心数据：首期验证预算 ≤¥8,000，目标转化率 ≥15%，毛利率 78%，严守 Stage-Gate 止损红线。\n",
        )
    ]
    ir, _, _ = scf.build_draft_ir(docs, docs_prefix="samples/demo", title=f"Brief IR {label} 标准示例")
    ir["schema_version"] = "1.6"
    ir["meta"]["archetype"] = archetype
    ir["primary_canvas"] = scf._build_primary_canvas_skeleton(archetype, ir["l3_evidence_index"][0]["id"])
    ir.pop("audio_brief", None)
    return ir


def collect_playground_presets(input_dir: Path) -> list[dict[str, Any]]:
    presets: list[dict[str, Any]] = []
    all_ir_files = sorted(input_dir.glob("*.ir.json")) if input_dir.exists() else []

    for arch_id, short_label, preferred_file in ARCHETYPES_SPEC:
        chosen_ir: dict[str, Any] | None = None
        pref_path = input_dir / preferred_file
        if pref_path.exists():
            try:
                chosen_ir = json.loads(pref_path.read_text(encoding="utf-8"))
            except Exception:
                chosen_ir = None

        if chosen_ir is None:
            for p in all_ir_files:
                try:
                    cand = json.loads(p.read_text(encoding="utf-8"))
                    if (cand.get("meta") or {}).get("archetype") == arch_id:
                        chosen_ir = cand
                        break
                except Exception:
                    continue

        if chosen_ir is None:
            chosen_ir = _build_fallback_sample(arch_id, short_label)
        else:
            chosen_ir = copy.deepcopy(chosen_ir)
            # 为让浏览器实时编辑器清爽易读，剥离长音频台词与内部脱敏词表，保留 100% 视觉与认知核验结构
            chosen_ir.pop("audio_brief", None)
            if isinstance(chosen_ir.get("meta"), dict):
                chosen_ir["meta"].pop("external_redact_map", None)

        presets.append(
            {
                "archetype": arch_id,
                "label": short_label,
                "cn_name": scf.ARCHETYPE_CN.get(arch_id, arch_id),
                "ir": chosen_ir,
            }
        )
    return presets


def build_playground_html(presets: list[dict[str, Any]]) -> str:
    payload_str = _safe_json({"presets": presets})

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Brief IR v1.6 实时认知体检与编译工坊 · Live Playground</title>
  <style>
    :root {{
      --bg: #FAF9F5;
      --bg-subtle: #F2F0E8;
      --surface: #FFFFFF;
      --surface-elevated: #FCFBF8;
      --border: #E6E4DD;
      --border-strong: #CFCBC0;
      --text: #141413;
      --text-secondary: #57534E;
      --text-muted: #78716C;

      --accent: #1D4ED8;
      --accent-soft: #EFF4FF;
      --accent-border: #C7D7FE;

      --green: #059669;
      --green-bg: #ECFDF5;
      --green-border: #A7F3D0;

      --amber: #B45309;
      --amber-bg: #FFFBEB;
      --amber-border: #FDE68A;

      --red: #DC2626;
      --red-bg: #FEF2F2;
      --red-border: #FECACA;

      --editor-bg: #14171F;
      --editor-gutter: #1B202C;
      --editor-text: #E5E7EB;
      --editor-border: #2B3345;

      --radius-sm: 8px;
      --radius-md: 12px;
      --radius-lg: 16px;
      --shadow-xs: 0 1px 2px rgba(20, 20, 19, 0.04);
      --shadow-sm: 0 6px 20px rgba(20, 20, 19, 0.05);
      --font-sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}

    html[data-theme="dark"] {{
      --bg: #0C0E14;
      --bg-subtle: #11151F;
      --surface: #141821;
      --surface-elevated: #191F2B;
      --border: #242A38;
      --border-strong: #353E52;
      --text: #F3F4F6;
      --text-secondary: #9CA3AF;
      --text-muted: #6B7280;

      --accent: #60A5FA;
      --accent-soft: rgba(96, 165, 250, 0.14);
      --accent-border: rgba(96, 165, 250, 0.34);

      --green: #34D399;
      --green-bg: rgba(52, 211, 153, 0.12);
      --green-border: rgba(52, 211, 153, 0.32);

      --amber: #FBBF24;
      --amber-bg: rgba(251, 191, 36, 0.12);
      --amber-border: rgba(251, 191, 36, 0.32);

      --red: #F87171;
      --red-bg: rgba(248, 113, 113, 0.12);
      --red-border: rgba(248, 113, 113, 0.32);
    }}

    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-sans);
      font-size: 14.5px;
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
      overflow-x: hidden;
    }}
    .num {{ font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }}
    .svg-ico {{
      width: 14px;
      height: 14px;
      flex-shrink: 0;
      stroke: currentColor;
      fill: none;
      stroke-width: 2;
      stroke-linecap: round;
      stroke-linejoin: round;
    }}

    .topbar {{
      position: sticky;
      top: 0;
      z-index: 40;
      height: 54px;
      background: color-mix(in srgb, var(--bg) 92%, transparent);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 0 24px;
      display: flex;
      align-items: center;
    }}
    .topbar-inner {{
      max-width: 1360px;
      width: 100%;
      margin: 0 auto;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
    }}

    .btn-ghost, .btn-primary, .preset-pill, .stress-btn {{
      min-height: 44px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 0 13px;
      border-radius: var(--radius-sm);
      font-size: 12.5px;
      font-weight: 650;
      cursor: pointer;
      text-decoration: none;
      white-space: nowrap;
      transition: border-color 0.15s ease;
    }}
    .btn-ghost {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
    }}
    .btn-ghost:hover {{ border-color: var(--border-strong); color: var(--text); }}
    .btn-primary {{
      border: 1px solid var(--accent);
      background: var(--accent);
      color: #FFFFFF;
    }}
    html[data-theme="dark"] .btn-primary {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
    }}

    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 700;
      background: var(--bg-subtle);
      color: var(--text-secondary);
      border: 1px solid var(--border);
      white-space: nowrap;
    }}
    .badge-green {{ background: var(--green-bg); color: var(--green); border-color: var(--green-border); }}
    .badge-amber {{ background: var(--amber-bg); color: var(--amber); border-color: var(--amber-border); }}
    .badge-red {{ background: var(--red-bg); color: var(--red); border-color: var(--red-border); }}
    .badge-accent {{ background: var(--accent-soft); color: var(--accent); border-color: var(--accent-border); }}

    .shell {{
      max-width: 1360px;
      margin: 0 auto;
      padding: 16px 24px 64px;
    }}

    .preset-toolbar {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 14px 18px;
      margin-bottom: 16px;
      box-shadow: var(--shadow-xs);
    }}
    .preset-row {{
      display: flex;
      gap: 7px;
      overflow-x: auto;
      scrollbar-width: none;
      padding-bottom: 2px;
    }}
    .preset-row::-webkit-scrollbar {{ display: none; }}
    .preset-pill {{
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      color: var(--text-secondary);
      flex-shrink: 0;
    }}
    .preset-pill.active {{
      background: var(--text);
      border-color: var(--text);
      color: var(--bg);
    }}
    html[data-theme="dark"] .preset-pill.active {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
    }}

    .studio-grid {{
      display: grid;
      grid-template-columns: 43fr 57fr;
      gap: 18px;
      align-items: start;
    }}
    .panel-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 16px 18px;
      box-shadow: var(--shadow-sm);
      min-width: 0;
    }}

    /* 6 维认知负荷实时 Linter 仪表盘 */
    .linter-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      padding-bottom: 12px;
      margin-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }}
    .score-big {{
      font-size: 28px;
      font-weight: 850;
      line-height: 1;
    }}
    .dim-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
      margin-bottom: 12px;
    }}
    .dim-item {{
      padding: 8px 10px;
      border-radius: var(--radius-sm);
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      font-size: 12px;
    }}
    .dim-bar {{
      height: 5px;
      background: var(--bg-subtle);
      border-radius: 999px;
      overflow: hidden;
      margin-top: 5px;
    }}
    .dim-fill {{
      height: 100%;
      border-radius: 999px;
      transition: width 0.2s ease;
    }}

    .issues-box {{
      margin-bottom: 12px;
      display: flex;
      flex-direction: column;
      gap: 6px;
      max-height: 190px;
      overflow-y: auto;
    }}
    .issue-row {{
      padding: 8px 11px;
      border-radius: var(--radius-sm);
      font-size: 12px;
      line-height: 1.48;
      word-break: break-word;
    }}
    .issue-err {{
      background: var(--red-bg);
      border: 1px solid var(--red-border);
      color: var(--red);
    }}
    .issue-ok {{
      background: var(--green-bg);
      border: 1px solid var(--green-border);
      color: var(--green);
      font-weight: 650;
    }}

    /* 带行号 JSON 实时编辑器 */
    .editor-frame {{
      display: grid;
      grid-template-columns: 44px 1fr;
      border-radius: var(--radius-md);
      border: 1px solid var(--editor-border);
      background: var(--editor-bg);
      height: 460px;
      overflow: hidden;
    }}
    .line-gutter {{
      background: var(--editor-gutter);
      color: #6B7280;
      font-family: var(--font-mono);
      font-size: 12px;
      line-height: 1.55;
      padding: 12px 8px 12px 0;
      text-align: right;
      white-space: pre;
      user-select: none;
      overflow: hidden;
      border-right: 1px solid var(--editor-border);
    }}
    .json-textarea {{
      width: 100%;
      height: 100%;
      border: none;
      outline: none;
      resize: none;
      background: transparent;
      color: var(--editor-text);
      font-family: var(--font-mono);
      font-size: 12px;
      line-height: 1.55;
      padding: 12px;
      white-space: pre;
      overflow: auto;
    }}

    /* 右侧实时预览舞台 */
    .pv-hook {{
      padding: 9px 13px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      font-size: 13px;
      margin: 10px 0 12px;
    }}
    .pv-verdict-card {{
      padding: 16px 18px;
      border-radius: var(--radius-md);
      background: var(--surface-elevated);
      border: 1px solid var(--accent-border);
      margin-bottom: 14px;
    }}
    .pv-verdict-txt {{
      margin: 4px 0 10px;
      font-size: 20px;
      font-weight: 800;
      line-height: 1.38;
      letter-spacing: -0.015em;
    }}
    .pv-section {{
      padding: 14px 16px;
      border-radius: var(--radius-md);
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      margin-bottom: 12px;
    }}
    .pv-sec-title {{
      margin: 0 0 8px;
      font-size: 14px;
      font-weight: 750;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .wf-mini-bar {{
      display: flex;
      min-height: 36px;
      border-radius: 8px;
      overflow: hidden;
      border: 1px solid var(--border);
      margin-bottom: 8px;
    }}
    .cli-box {{
      font-family: var(--font-mono);
      font-size: 12px;
      padding: 10px 12px;
      border-radius: var(--radius-sm);
      background: var(--editor-bg);
      color: #E5E7EB;
      overflow-x: auto;
      white-space: pre;
    }}

    .hide-m {{ display: inline; }}
    @media (max-width: 1024px) {{
      .studio-grid {{ grid-template-columns: 1fr; }}
    }}
    @media (max-width: 640px) {{
      .topbar {{ padding: 0 12px; }}
      .shell {{ padding: 12px 12px 52px; }}
      .panel-card, .preset-toolbar {{ padding: 14px 13px; }}
      .dim-grid {{ grid-template-columns: 1fr; }}
      .hide-m {{ display: none; }}
      .preset-row {{
        padding-right: 16px;
        mask-image: linear-gradient(to right, #000 88%, transparent);
        -webkit-mask-image: linear-gradient(to right, #000 88%, transparent);
      }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div style="display:flex;align-items:center;gap:8px;min-width:0;">
        <a href="./index.html" class="btn-ghost">← <span class="hide-m">返回早会</span>总控舱</a>
        <a href="./benchmark_10x.html" class="btn-ghost"><span class="hide-m">15× 演进</span>基准</a>
        <span class="badge badge-accent num hide-m">Brief IR v1.6 · Live Studio</span>
      </div>
      <div style="display:flex;align-items:center;gap:6px;">
        <button type="button" class="btn-ghost" id="format-json-btn"><span class="hide-m">格式化 </span>JSON</button>
        <button type="button" class="btn-primary" id="download-ir-btn">下载 .ir.json</button>
        <button type="button" class="btn-ghost" id="theme-toggle">暗色</button>
      </div>
    </div>
  </header>

  <div class="shell">
    <section class="preset-toolbar" aria-label="8大认知母型示例模板与门禁压力测试">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
        <div>
          <h1 style="margin:0;font-size:18.5px;line-height:1.3;">Brief IR 零环境浏览器实时认知体检与编译工坊（8 大全母型）</h1>
          <p style="margin:2px 0 0;font-size:12.5px;color:var(--text-secondary);">无需安装 Python：左侧加载 8 大母型真实 JSON 或动手改字，毫秒级运行 6 维认知负荷 Linter 并在右侧预览拓扑画布。</p>
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button type="button" class="stress-btn btn-ghost" id="inject-violation-btn" style="border-color:var(--red-border);color:var(--red);">
            <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
            <span>模拟违规压测（超字数+5分支）</span>
          </button>
          <button type="button" class="stress-btn btn-ghost" id="restore-preset-btn">恢复合规模板</button>
        </div>
      </div>
      <div class="preset-row" id="preset-pills-row"></div>
    </section>

    <main class="studio-grid">
      <!-- 左栏：实时 6 维认知负荷体检仪 + JSON 代码编辑器 -->
      <section class="panel-card" aria-label="实时认知负荷Linter与JSON编辑器">
        <div class="linter-head">
          <div>
            <div style="font-size:11.5px;font-weight:750;color:var(--text-muted);letter-spacing:0.04em;">6-DIM COGNITIVE LOAD LINTER</div>
            <div style="display:flex;align-items:baseline;gap:8px;margin-top:3px;">
              <span class="score-big num" id="lint-score-val">96</span>
              <span style="font-size:13px;color:var(--text-muted);">/ 100</span>
              <span class="badge badge-green" id="lint-status-badge">LINT PASS · 零阻断</span>
            </div>
          </div>
          <div style="font-size:12px;color:var(--text-secondary);text-align:right;" id="lint-meta-summary"></div>
        </div>

        <div class="dim-grid" id="lint-dims-grid"></div>
        <div class="issues-box" id="lint-issues-box"></div>

        <div class="editor-frame">
          <div class="line-gutter" id="line-gutter">1</div>
          <textarea class="json-textarea" id="ir-editor" spellcheck="false" aria-label="Brief IR JSON 实时源码编辑器"></textarea>
        </div>
      </section>

      <!-- 右栏：实时活体简报沙盒预览与 CLI 命令 -->
      <section class="panel-card" aria-label="实时简报渲染沙盒预览">
        <div id="live-preview-root"></div>
      </section>
    </main>
  </div>

  <script id="playground-payload" type="application/json">{payload_str}</script>
  <script>
    (function () {{
      "use strict";
      const DATA = JSON.parse(document.getElementById("playground-payload").textContent);
      const PRESETS = DATA.presets || [];

      const ARCH_NAMES = {{
        domain_onboarding: "行业全景入门",
        landscape: "行业利润池调研",
        competitive: "竞品生态位分析",
        feasibility: "可行性与合规证伪",
        pitch_budget: "预算与分期注资案",
        tradeoff_decision: "多方案权衡赛马",
        progress_pulse: "阶段进展异常汇报",
        meeting_debrief: "会谈潜台词解码",
      }};

      const state = {{
        presetIdx: 0,
        previewLensIdx: 0,
      }};

      const editorEl = document.getElementById("ir-editor");
      const gutterEl = document.getElementById("line-gutter");

      function esc(str) {{
        return String(str ?? "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
      }}

      function countNonWs(s) {{
        return String(s || "").replace(/\\s+/g, "").length;
      }}

      function updateLineNumbers() {{
        const lines = (editorEl.value || "").split("\\n").length;
        const nums = [];
        const cap = Math.min(lines, 1800);
        for (let i = 1; i <= cap; i++) nums.push(i);
        gutterEl.textContent = nums.join("\\n");
      }}

      editorEl.addEventListener("scroll", () => {{
        gutterEl.scrollTop = editorEl.scrollTop;
      }});

      function renderPresetPills() {{
        const host = document.getElementById("preset-pills-row");
        host.innerHTML = PRESETS.map((p, idx) => `
          <button type="button" class="preset-pill ${{idx === state.presetIdx ? "active" : ""}}" data-preset-idx="${{idx}}" data-preset-arch="${{esc(p.archetype)}}" title="${{esc(p.cn_name)}}">
            <span>${{esc(p.label)}}</span>
          </button>
        `).join("");
      }}

      function loadPreset(idx) {{
        if (!PRESETS[idx]) return;
        state.presetIdx = idx;
        state.previewLensIdx = 0;
        renderPresetPills();
        editorEl.value = JSON.stringify(PRESETS[idx].ir, null, 2);
        updateLineNumbers();
        evaluateAndRender();
      }}

      /* ===== 浏览器端原生 JS 6 维认知负荷 Linter（与 compile_brief.py 同构门禁） ===== */
      function lintBriefIrInBrowser(ir) {{
        const errors = [];
        const dims = [
          {{ id: "budget", name: "首屏字数预算", score: 20, max: 20 }},
          {{ id: "ttfi", name: "生活锚点与行话护盾", score: 15, max: 15 }},
          {{ id: "cowan", name: "Cowan 4±1 导图树", score: 20, max: 20 }},
          {{ id: "redteam", name: "独立红队反自嗨", score: 15, max: 15 }},
          {{ id: "grounding", name: "100% 实名证据溯源", score: 15, max: 15 }},
          {{ id: "mayer", name: "Mayer 分镜与母型匹配", score: 15, max: 15 }},
        ];
        const deduct = (dimId, pts, code, path, msg) => {{
          errors.push({{ code, path, msg }});
          const d = dims.find((x) => x.id === dimId);
          if (d) d.score = Math.max(0, d.score - pts);
        }};

        if (!ir || typeof ir !== "object" || Array.isArray(ir)) {{
          deduct("budget", 20, "SCHEMA_ROOT", "$", "根节点必须是 JSON 对象");
          return {{ ok: false, total: 0, dims, errors, stats: {{ l0Words: 0, sourceWords: 0 }} }};
        }}

        const meta = ir.meta || {{}};
        const isClean = Boolean(meta.external_clean_edition);
        const arch = meta.archetype || "";
        if (!ARCH_NAMES[arch]) {{
          deduct("mayer", 10, "SCHEMA_ARCHETYPE", "$.meta.archetype", `meta.archetype 必须是 8 大母型之一（当前: ${{arch || "空"}}）`);
        }}

        // 1) 首屏字数闸门
        const l0 = ir.l0_pulse || {{}};
        const vLen = countNonWs(l0.verdict);
        const dLen = countNonWs(l0.delta);
        const acts = Array.isArray(l0.actions) ? l0.actions : [];
        if (!vLen) deduct("budget", 10, "SCHEMA_L0", "$.l0_pulse.verdict", "核心裁决 verdict 不能为空");
        else if (vLen > 60) deduct("budget", 12, "LINT_BUDGET_VERDICT", "$.l0_pulse.verdict", `字数闸门拦截：verdict 去空白为 ${{vLen}} 字，超过硬上限 60 字`);

        if (!dLen) deduct("budget", 8, "SCHEMA_L0", "$.l0_pulse.delta", "关键变化 delta 不能为空");
        else if (dLen > 80) deduct("budget", 8, "LINT_BUDGET_DELTA", "$.l0_pulse.delta", `字数闸门拦截：delta 去空白为 ${{dLen}} 字，超过硬上限 80 字`);

        if (!acts.length) deduct("budget", 8, "SCHEMA_L0", "$.l0_pulse.actions", "待拍板动作 actions 至少需 1 条");
        else if (acts.length > 3) deduct("budget", 10, "LINT_BUDGET_ACTIONS", "$.l0_pulse.actions", `字数闸门拦截：actions 共 ${{acts.length}} 条，超过硬上限 3 条`);

        // 2) 先行组织者与行话护盾
        const hookLen = countNonWs(meta.schema_hook);
        if (!hookLen) deduct("ttfi", 8, "SCHEMA_HOOK", "$.meta.schema_hook", "一句话日常类比 schema_hook 不能为空");
        else if (hookLen > 45) deduct("ttfi", 9, "LINT_TTFI_HOOK", "$.meta.schema_hook", `TTFI 门禁拦截：schema_hook 为 ${{hookLen}} 字，超过硬上限 45 字`);

        const gls = Array.isArray(ir.glossary) ? ir.glossary : [];
        if (gls.length < 3) deduct("ttfi", 7, "LINT_JARGON_SHIELD", "$.glossary", `行话护盾至少需 3 条领域术语（当前 ${{gls.length}} 条）`);

        // 3) L3 证据池与全链路锚点溯源
        const evs = Array.isArray(ir.l3_evidence_index) ? ir.l3_evidence_index : [];
        const evSet = new Set();
        evs.forEach((ev) => {{ if (ev && ev.id) evSet.add(ev.id); }});
        if (!evs.length) deduct("grounding", 15, "SCHEMA_L3", "$.l3_evidence_index", "底层原始证据库 l3_evidence_index 不能为空");

        const checkAid = (aid, path) => {{
          if (!aid || !evSet.has(aid)) {{
            deduct("grounding", 6, "LINT_GROUNDING_MISSING", path, `悬空锚点拦截：anchor_id "${{aid || ""}}" 在 l3_evidence_index 中不存在`);
          }}
        }};

        // 4) Cowan 4±1 思维导图门禁
        const mm = ir.mindmap || {{}};
        const lenses = Array.isArray(mm.lenses) ? mm.lenses : [];
        const minLenses = isClean ? 1 : 2;
        if (lenses.length < minLenses) {{
          deduct("cowan", 10, "LINT_COWAN_LENSES", "$.mindmap.lenses", `多维导图至少需要 ${{minLenses}} 套视角切面`);
        }}
        const walkMm = (node, npath) => {{
          if (!node || typeof node !== "object") return;
          if (node.anchor_id) checkAid(node.anchor_id, npath + ".anchor_id");
          if (Array.isArray(node.children)) {{
            if (node.children.length > 4) {{
              deduct("cowan", 14, "LINT_COWAN_CHUNK", npath + ".children", `Cowan 4-组块拦截：节点「${{node.label || "?"}}」直属子项达 ${{node.children.length}} 个（硬上限 4 个）`);
            }}
            node.children.forEach((ch, ci) => walkMm(ch, `${{npath}}.children[${{ci}}]`));
          }}
        }};
        lenses.forEach((l, li) => {{ if (l && l.root) walkMm(l.root, `$.mindmap.lenses[${{li}}].root`); }});

        // 5) 独立红队门禁
        const l2 = ir.l2_critic_and_claims || {{}};
        const claims = Array.isArray(l2.claims) ? l2.claims : [];
        const objs = Array.isArray(l2.objections) ? l2.objections : [];
        if (!isClean && objs.length < 2) {{
          deduct("redteam", 10, "LINT_REDTEAM_OBJECTIONS", "$.l2_critic_and_claims.objections", `独立红队至少需揭示 2 项致命漏洞（当前 ${{objs.length}} 项）`);
        }}
        if (!claims.length) {{
          deduct("redteam", 8, "SCHEMA_L2", "$.l2_critic_and_claims.claims", "三色论断 claims 不能为空");
        }} else {{
          const allGreen = claims.length >= 2 && claims.every((c) => c && c.tier === "firsthand_green");
          if (!isClean && allGreen) {{
            deduct("redteam", 9, "LINT_REDTEAM_ALL_GREEN", "$.l2_critic_and_claims.claims", "反自嗨拦截：严禁所有论断 100% 标为绿灯一手实证");
          }}
          claims.forEach((c, ci) => {{ if (c) checkAid(c.anchor_id, `$.l2_critic_and_claims.claims[${{ci}}].anchor_id`); }});
        }}

        if (Array.isArray(ir.socratic_reflexes)) {{
          ir.socratic_reflexes.forEach((sr, si) => {{
            if (!sr) return;
            if (countNonWs(sr.a) > 60) {{
              deduct("ttfi", 5, "LINT_SOCRATIC_LEN", `$.socratic_reflexes[${{si}}].a`, `灵魂追问直答超过 60 字上限`);
            }}
            checkAid(sr.anchor_id, `$.socratic_reflexes[${{si}}].anchor_id`);
          }});
        }}

        // 6) Mayer 分镜与母型主画布匹配
        const dw = ir.director_walkthrough || {{}};
        const beats = Array.isArray(dw.beats) ? dw.beats : [];
        if (beats.length < 4 || beats.length > 5) {{
          deduct("mayer", 7, "SCHEMA_DIRECTOR", "$.director_walkthrough.beats", `总监分镜需为 4–5 幕（当前 ${{beats.length}} 幕）`);
        }} else {{
          beats.forEach((b, bi) => {{
            if (countNonWs(b.slide_headline) > 45) {{
              deduct("mayer", 5, "LINT_MAYER_HEADLINE", `$.director_walkthrough.beats[${{bi}}].slide_headline`, "分镜大字标题超过 45 字上限");
            }}
            if (!countNonWs(b.executive_note)) {{
              deduct("mayer", 5, "SCHEMA_DIRECTOR", `$.director_walkthrough.beats[${{bi}}].executive_note`, "缺少静音速刷手记 executive_note");
            }}
            checkAid(b.anchor_id, `$.director_walkthrough.beats[${{bi}}].anchor_id`);
          }});
        }}

        const pc = ir.primary_canvas || {{}};
        const reqCanvasKey = {{
          domain_onboarding: "known_unknown_bridge",
          landscape: "value_chain",
          competitive: "quadrant",
          feasibility: "kill_funnel",
          pitch_budget: "dupont_sandbox",
          tradeoff_decision: "pareto_arena",
          progress_pulse: "delta_board",
          meeting_debrief: "subtext_decoder",
        }}[arch];
        if (reqCanvasKey && !pc[reqCanvasKey]) {{
          deduct("mayer", 10, "SCHEMA_CANVAS", `$.primary_canvas.${{reqCanvasKey}}`, `母型 ${{arch}} 缺少专属画布主键 ${{reqCanvasKey}}`);
        }}

        let rawScore = dims.reduce((acc, d) => acc + d.score, 0);
        // 保持与生产体检一致的微调扣分观感（满合规约 96-98 分）
        if (errors.length === 0 && vLen > 48) rawScore -= 2;
        if (errors.length === 0 && hookLen > 36) rawScore -= 1;

        const actWords = acts.reduce((s, a) => s + countNonWs(a && a.text), 0);
        const l0Words = vLen + dLen + actWords;
        const sourceWords = Number(meta.source_words) || 10000;
        return {{
          ok: errors.length === 0,
          total: Math.max(0, Math.min(100, rawScore)),
          dims,
          errors,
          stats: {{
            l0Words,
            sourceWords,
            compRatio: Math.max(0, Math.min(99.9, (1 - l0Words / Math.max(sourceWords, 1)) * 100)).toFixed(2),
          }},
        }};
      }}

      /* ===== 右栏 8 大母型专属可视化预览渲染 ===== */
      function renderArchetypeMiniCanvas(ir) {{
        const arch = (ir.meta && ir.meta.archetype) || "";
        const pc = ir.primary_canvas || {{}};

        if (arch === "meeting_debrief" && pc.subtext_decoder) {{
          const sd = pc.subtext_decoder;
          const bic = pc.ball_in_court || {{}};
          const errata = (sd.asr_errata || []).map((e) => `<span class="badge badge-amber"><del>${{esc(e.asr_wrong)}}</del> → <strong>${{esc(e.actual_term)}}</strong></span>`).join(" ");
          const rows = (sd.items || []).slice(0, 3).map((it) => `
            <div style="padding:10px 12px;border-radius:8px;background:var(--surface);border:1px solid var(--border);margin-top:8px;font-size:12.5px;">
              <div style="font-weight:750;margin-bottom:4px;">${{esc(it.speaker_tag)}} <span class="badge" style="margin-left:4px;">${{esc(it.anchor_id)}}</span></div>
              <div style="color:var(--text-muted);margin-bottom:4px;">原话：「${{esc(it.surface_quote)}}」</div>
              <div style="color:var(--accent);margin-bottom:3px;"><strong>潜台词：</strong>${{esc(it.subtext)}}</div>
              <div style="color:var(--green);"><strong>破法：</strong>${{esc(it.counter_play)}}</div>
            </div>
          `).join("");
          return `
            <div class="pv-section">
              <div class="pv-sec-title"><span>母型专属画布 · 会谈潜台词解码与球权舱</span><span class="badge badge-accent">meeting_debrief</span></div>
              ${{errata ? `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px;">${{errata}}</div>` : ""}}
              ${{rows}}
              ${{bic.status_banner ? `<div style="margin-top:10px;padding:9px 11px;border-radius:8px;background:var(--accent-soft);border:1px solid var(--accent-border);font-size:12.5px;font-weight:650;">球权状态：${{esc(bic.status_banner)}}</div>` : ""}}
            </div>
          `;
        }}

        if (arch === "domain_onboarding" && pc.unit_anatomy) {{
          const slices = pc.unit_anatomy.slices || [];
          const palette = ["#2563EB", "#D97706", "#7C3AED", "#DC2626", "#0891B2", "#059669"];
          const bar = slices.map((s, i) => `<div style="flex:${{Math.max(8, Number(s.share_pct)||10)}} 1 0%;background:${{s.kind === "profit" ? "#059669" : palette[i % palette.length]}};color:#fff;font-size:11px;font-weight:700;padding:6px 5px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;" title="${{esc(s.label)}} ${{s.share_pct}}%">${{esc(s.label)}} ${{s.share_pct}}%</div>`).join("");
          const sects = ((pc.sect_compass && pc.sect_compass.sects) || []).slice(0, 4).map((st) => `<span class="badge">${{esc(st.name)}}</span>`).join(" ");
          return `
            <div class="pv-section">
              <div class="pv-sec-title"><span>母型专属画布 · ${{esc(pc.unit_anatomy.unit_label || "单笔瀑布与门派罗盘")}}</span><span class="badge badge-accent">domain_onboarding</span></div>
              <div class="wf-mini-bar">${{bar}}</div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">${{sects}}</div>
            </div>
          `;
        }}

        if (arch === "competitive" && pc.quadrant) {{
          const q = pc.quadrant;
          const preset = (q.axes_presets && q.axes_presets[0]) || {{ x_label: "X", y_label: "Y" }};
          const pts = (q.players || []).map((p) => {{
            const cx = 36 + (Math.min(100, Math.max(0, Number(p.x)||50)) / 100) * 340;
            const cy = 176 - (Math.min(100, Math.max(0, Number(p.y)||50)) / 100) * 144;
            const anchor = cx > 280 ? "end" : "start";
            const dx = cx > 280 ? -10 : 10;
            return `<g><circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="${{p.is_us ? 7.5 : 5.5}}" fill="${{p.is_us ? "var(--green)" : "var(--accent)"}}" /><text x="${{(cx + dx).toFixed(1)}}" y="${{(cy + 4).toFixed(1)}}" text-anchor="${{anchor}}" font-size="11" font-weight="${{p.is_us ? "800" : "600"}}" fill="var(--text)">${{esc(p.name)}}</text></g>`;
          }}).join("");
          return `
            <div class="pv-section">
              <div class="pv-sec-title"><span>母型专属画布 · 2×2 生态位象限（${{esc(preset.x_label)}} × ${{esc(preset.y_label)}}）</span><span class="badge badge-accent">competitive</span></div>
              <svg viewBox="0 0 420 200" style="width:100%;height:auto;background:var(--surface);border:1px solid var(--border);border-radius:8px;">
                <line x1="206" y1="18" x2="206" y2="182" stroke="var(--border-strong)" stroke-dasharray="4 4" />
                <line x1="26" y1="104" x2="394" y2="104" stroke="var(--border-strong)" stroke-dasharray="4 4" />
                ${{pts}}
              </svg>
            </div>
          `;
        }}

        if (arch === "landscape" && pc.value_chain) {{
          const stages = (pc.value_chain.stages || []).map((s) => `
            <div style="flex:${{Math.max(12, Number(s.pool_weight)||18)}} 1 110px;padding:9px 10px;border-radius:8px;border:1px solid ${{s.highlight ? "var(--green)" : "var(--border)"}};background:${{s.highlight ? "var(--green-bg)" : "var(--surface)"}};font-size:12px;">
              <div style="font-weight:750;">${{s.highlight ? "★ " : ""}}${{esc(s.name)}}</div>
              <div class="num" style="font-size:11.5px;color:var(--text-secondary);margin-top:3px;">毛利 ${{s.margin_pct}}% · 池宽 ${{s.pool_weight}}%</div>
            </div>
          `).join("");
          return `
            <div class="pv-section">
              <div class="pv-sec-title"><span>母型专属画布 · 价值链利润池阶梯</span><span class="badge badge-accent">landscape</span></div>
              <div style="display:flex;gap:8px;flex-wrap:wrap;">${{stages}}</div>
            </div>
          `;
        }}

        if (arch === "feasibility" && pc.kill_funnel) {{
          const gates = (pc.kill_funnel.gates || []).slice(0, 5).map((g, gi) => {{
            const wPct = Math.max(68, 100 - gi * 7);
            const cls = g.status === "blocked" ? "badge-red" : g.status === "conditional" ? "badge-amber" : "badge-green";
            return `<div style="width:${{wPct}}%;margin:0 auto 6px;padding:7px 11px;border-radius:8px;background:var(--surface);border:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px;"><strong>G${{g.order}} · ${{esc(g.name)}}</strong><span class="badge ${{cls}}">${{esc(g.status)}}</span></div>`;
          }}).join("");
          return `
            <div class="pv-section">
              <div class="pv-sec-title"><span>母型专属画布 · 一票否决生死漏斗</span><span class="badge badge-accent">feasibility</span></div>
              ${{gates}}
            </div>
          `;
        }}

        if (arch === "pitch_budget" && pc.dupont_sandbox) {{
          const sb = pc.dupont_sandbox;
          const inps = (sb.inputs || []).map((i) => `<span class="badge num">${{esc(i.label)}}: ${{i.default}}${{esc(i.unit)}}</span>`).join(" ");
          const gates = (pc.stage_gates || []).slice(0, 3).map((g) => `<div style="padding:7px 10px;border-radius:7px;background:var(--surface);border:1px solid var(--border);font-size:12px;"><strong>${{esc(g.stage)}}</strong> · <span class="num" style="color:var(--accent);">${{esc(g.cash_cap)}}</span></div>`).join("");
          return `
            <div class="pv-section">
              <div class="pv-sec-title"><span>母型专属画布 · 杜邦驱动树与 Stage-Gate 锁仓</span><span class="badge badge-accent">pitch_budget</span></div>
              <div style="font-size:12px;font-family:var(--font-mono);margin-bottom:8px;color:var(--accent);">${{esc((sb.driver_tree && sb.driver_tree.formula_display) || sb.title)}}</div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px;">${{inps}}</div>
              <div style="display:grid;gap:6px;">${{gates}}</div>
            </div>
          `;
        }}

        if (arch === "tradeoff_decision" && pc.pareto_arena) {{
          const pa = pc.pareto_arena;
          const crits = pa.criteria || [];
          let wSum = 0;
          crits.forEach((c) => {{ wSum += Number(c.default_weight || 1); }});
          const ranked = (pa.options || []).map((o) => {{
            let sc = 0;
            crits.forEach((c) => {{ sc += (Number((o.scores || {{}})[c.id] || 0) * Number(c.default_weight || 1)) / Math.max(wSum, 1); }});
            return {{ name: o.name, pts: (sc * 10).toFixed(1) }};
          }}).sort((a, b) => Number(b.pts) - Number(a.pts));
          const rows = ranked.slice(0, 4).map((r, ri) => `
            <div style="margin-bottom:7px;font-size:12.5px;">
              <div style="display:flex;justify-content:space-between;"><strong>${{ri === 0 ? "★ #1 " : "#" + (ri + 1) + " "}}${{esc(r.name)}}</strong><span class="num" style="font-weight:750;">${{r.pts}} 分</span></div>
              <div class="dim-bar" style="height:7px;"><div class="dim-fill" style="width:${{Math.min(100, Number(r.pts))}}%;background:${{ri === 0 ? "var(--green)" : "var(--accent)"}};"></div></div>
            </div>
          `).join("");
          return `
            <div class="pv-section">
              <div class="pv-sec-title"><span>母型专属画布 · 动态权重帕累托赛马榜</span><span class="badge badge-accent">tradeoff_decision</span></div>
              ${{rows}}
            </div>
          `;
        }}

        if (arch === "progress_pulse" && pc.delta_board) {{
          const db = pc.delta_board;
          const ds = (db.deltas || []).slice(0, 3).map((d) => `<div style="padding:8px 10px;border-radius:7px;background:var(--surface);border:1px solid var(--border);font-size:12px;"><strong>${{esc(d.metric)}}</strong>：<span style="color:var(--text-muted);">${{esc(d.before)}}</span> → <span style="color:var(--accent);font-weight:700;">${{esc(d.after)}}</span></div>`).join("");
          return `
            <div class="pv-section">
              <div class="pv-sec-title"><span>母型专属画布 · 异常差分看板（已静音 ${{(db.green_items||[]).length}} 项绿灯）</span><span class="badge badge-accent">progress_pulse</span></div>
              <div style="display:grid;gap:6px;">${{ds}}</div>
            </div>
          `;
        }}

        return "";
      }}

      function renderLivePreview(ir, lintRes) {{
        const root = document.getElementById("live-preview-root");
        const meta = ir.meta || {{}};
        const l0 = ir.l0_pulse || {{}};
        const arch = meta.archetype || "pitch_budget";
        const actsHtml = (l0.actions || []).map((a) => `
          <li style="margin-bottom:5px;font-size:13px;">
            <span class="badge ${{a.urgency === "high" ? "badge-red" : ""}}" style="margin-right:5px;">${{a.urgency === "high" ? "立即拍板" : "跟踪"}}</span>
            ${{esc(a.text)}}
          </li>
        `).join("");

        const lenses = (ir.mindmap && ir.mindmap.lenses) || [];
        const curLens = lenses[state.previewLensIdx] || lenses[0];
        const mmBranches = (curLens && curLens.root && curLens.root.children)
          ? curLens.root.children.map((br) => {{
              const kidCnt = Array.isArray(br.children) ? br.children.length : 0;
              const overCowan = kidCnt > 4;
              return `
                <div style="padding:8px 11px;border-radius:8px;background:var(--surface);border:1px solid ${{overCowan ? "var(--red)" : "var(--border)"}};font-size:12.5px;display:flex;justify-content:space-between;align-items:center;gap:8px;">
                  <span><strong>${{esc(br.label)}}</strong> ${{br.scent ? `<span style="color:var(--text-muted);font-size:11.5px;">(${{esc(br.scent)}})</span>` : ""}}</span>
                  <span class="badge ${{overCowan ? "badge-red" : ""}} num">${{kidCnt}} 子项</span>
                </div>
              `;
            }}).join("")
          : '<div style="font-size:12.5px;color:var(--text-muted);">未配置思维导图分支</div>';

        const lensSwitchBtns = lenses.map((l, idx) => `<button type="button" class="btn-ghost" data-pv-lens="${{idx}}" style="min-height:44px;padding:0 12px;font-size:12px;${{idx === state.previewLensIdx ? "border-color:var(--accent);color:var(--accent);" : ""}}">${{esc(l.label)}}</button>`).join("");

        root.innerHTML = `
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
            <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
              <span class="badge badge-accent">${{esc(ARCH_NAMES[arch] || arch)}}</span>
              <span class="badge num">Brief IR v${{esc(ir.schema_version || "1.6")}}</span>
            </div>
            <span class="badge ${{lintRes.ok ? "badge-green" : "badge-red"}} num">首屏 ${{lintRes.stats.l0Words}} 字 · 压缩率 ${{lintRes.stats.compRatio}}%</span>
          </div>

          <h2 style="margin:4px 0 0;font-size:19px;line-height:1.3;">${{esc(meta.title || "未命名简报")}}</h2>
          <div class="pv-hook"><strong>生活锚点（${{countNonWs(meta.schema_hook)}}/45字）：</strong>${{esc(meta.schema_hook || "")}}</div>

          <div class="pv-verdict-card">
            <div style="font-size:11.5px;font-weight:750;color:var(--accent);">定海神针裁决 · VERDICT（${{countNonWs(l0.verdict)}}/60字）</div>
            <p class="pv-verdict-txt">${{esc(l0.verdict || "")}}</p>
            <div style="font-size:13px;color:var(--text-secondary);padding-top:8px;border-top:1px dashed var(--border);">
              <strong style="color:var(--amber);">唯一关键变化（${{countNonWs(l0.delta)}}/80字）：</strong>${{esc(l0.delta || "")}}
            </div>
          </div>

          ${{renderArchetypeMiniCanvas(ir)}}

          <div class="pv-section">
            <div class="pv-sec-title">
              <span>Cowan 4±1 思维导图骨架预览</span>
              <div style="display:flex;gap:5px;flex-wrap:wrap;">${{lensSwitchBtns}}</div>
            </div>
            <div style="display:grid;gap:6px;">${{mmBranches}}</div>
          </div>

          <div class="pv-section">
            <div class="pv-sec-title"><span>待拍板动作清单（${{(l0.actions || []).length}}/3条）</span></div>
            <ul style="margin:0;padding-left:18px;">${{actsHtml}}</ul>
          </div>

          <div class="pv-section" style="margin-bottom:0;">
            <div class="pv-sec-title">
              <span>本地一键生产编译命令（纯 Python 标准库）</span>
              <button type="button" class="btn-ghost" id="copy-cli-btn" style="min-height:44px;padding:0 12px;font-size:12px;">复制 CLI 命令</button>
            </div>
            <div class="cli-box" id="cli-cmd-text">python3 compiler/compile_brief.py --input custom_brief.ir.json --output custom_brief.html --strict</div>
          </div>
        `;
      }}

      function evaluateAndRender() {{
        const raw = editorEl.value;
        let parsed = null;
        try {{
          parsed = JSON.parse(raw);
        }} catch (err) {{
          document.getElementById("lint-score-val").textContent = "0";
          document.getElementById("lint-score-val").style.color = "var(--red)";
          const sb = document.getElementById("lint-status-badge");
          sb.className = "badge badge-red";
          sb.textContent = "JSON 语法错误";
          document.getElementById("lint-issues-box").innerHTML = `<div class="issue-row issue-err"><strong>JSON_PARSE_ERROR：</strong>${{esc(err.message)}}</div>`;
          return;
        }}

        const res = lintBriefIrInBrowser(parsed);
        const scoreEl = document.getElementById("lint-score-val");
        scoreEl.textContent = String(res.total);
        scoreEl.style.color = res.ok ? "var(--green)" : "var(--red)";

        const badgeEl = document.getElementById("lint-status-badge");
        if (res.ok) {{
          badgeEl.className = "badge badge-green";
          badgeEl.textContent = "LINT PASS · 符合 10x 出版门禁";
        }} else {{
          badgeEl.className = "badge badge-red";
          badgeEl.textContent = `LINT BLOCKED · ${{res.errors.length}} 项硬门禁拦截`;
        }}

        document.getElementById("lint-meta-summary").innerHTML = `原稿 <strong class="num">${{res.stats.sourceWords.toLocaleString("zh-CN")}}</strong> 字<br/>L0 <strong class="num">${{res.stats.l0Words}}</strong> 字`;

        document.getElementById("lint-dims-grid").innerHTML = res.dims.map((d) => {{
          const pct = Math.round((d.score / d.max) * 100);
          const col = pct === 100 ? "var(--green)" : pct >= 60 ? "var(--amber)" : "var(--red)";
          return `
            <div class="dim-item">
              <div style="display:flex;justify-content:space-between;font-weight:650;">
                <span>${{esc(d.name)}}</span>
                <span class="num" style="color:${{col}};">${{d.score}}/${{d.max}}</span>
              </div>
              <div class="dim-bar"><div class="dim-fill" style="width:${{pct}}%;background:${{col}};"></div></div>
            </div>
          `;
        }}).join("");

        document.getElementById("lint-issues-box").innerHTML = res.ok
          ? `<div class="issue-row issue-ok">✓ 全部 6 大认知负荷硬门禁校验通过（0 阻断错误 · 100% 锚点溯源闭环）</div>`
          : res.errors.map((e) => `<div class="issue-row issue-err"><strong>[${{esc(e.code)}}]</strong> <code>${{esc(e.path)}}</code> — ${{esc(e.msg)}}</div>`).join("");

        renderLivePreview(parsed, res);
      }}

      let debounceTimer = null;
      editorEl.addEventListener("input", () => {{
        updateLineNumbers();
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(evaluateAndRender, 50);
      }});

      document.addEventListener("click", (e) => {{
        const pBtn = e.target.closest("[data-preset-idx]");
        if (pBtn) {{
          loadPreset(Number(pBtn.dataset.presetIdx));
          return;
        }}

        const lensBtn = e.target.closest("[data-pv-lens]");
        if (lensBtn) {{
          state.previewLensIdx = Number(lensBtn.dataset.pvLens) || 0;
          evaluateAndRender();
          return;
        }}

        if (e.target.closest("#inject-violation-btn")) {{
          try {{
            const cur = JSON.parse(editorEl.value);
            cur.l0_pulse = cur.l0_pulse || {{}};
            cur.l0_pulse.verdict = "这是一条故意写得极长无比、充斥着正确废话与多头修饰、严重超出六十个非空白字符硬上限从而触发首屏认知预算阻断闸门的违规核心裁决测试文本示例！";
            if (cur.mindmap && cur.mindmap.lenses && cur.mindmap.lenses[0] && cur.mindmap.lenses[0].root) {{
              const r = cur.mindmap.lenses[0].root;
              r.children = (r.children || []).slice(0, 4);
              while (r.children.length < 5) {{
                r.children.push({{ id: "overflow-" + r.children.length, label: "超载第 " + (r.children.length + 1) + " 分支（突破 Cowan 4 组块上限）", anchor_id: "ev-ghost-999" }});
              }}
            }}
            editorEl.value = JSON.stringify(cur, null, 2);
            updateLineNumbers();
            evaluateAndRender();
          }} catch (_e) {{}}
          return;
        }}

        if (e.target.closest("#restore-preset-btn")) {{
          loadPreset(state.presetIdx);
          return;
        }}

        if (e.target.closest("#format-json-btn")) {{
          try {{
            const obj = JSON.parse(editorEl.value);
            editorEl.value = JSON.stringify(obj, null, 2);
            updateLineNumbers();
            evaluateAndRender();
          }} catch (_e) {{}}
          return;
        }}

        if (e.target.closest("#download-ir-btn")) {{
          const blob = new Blob([editorEl.value], {{ type: "application/json;charset=utf-8" }});
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          const arch = (PRESETS[state.presetIdx] && PRESETS[state.presetIdx].archetype) || "custom";
          a.href = url;
          a.download = `brief_${{arch}}_v16.ir.json`;
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          setTimeout(() => URL.revokeObjectURL(url), 1200);
          return;
        }}

        if (e.target.closest("#copy-cli-btn")) {{
          const txt = document.getElementById("cli-cmd-text").textContent;
          const btn = document.getElementById("copy-cli-btn");
          if (navigator.clipboard && navigator.clipboard.writeText) {{
            navigator.clipboard.writeText(txt).then(() => {{ btn.textContent = "✓ 已复制命令"; }});
          }} else {{
            btn.textContent = "✓ 已就绪";
          }}
          return;
        }}

        if (e.target.closest("#theme-toggle")) {{
          const root = document.documentElement;
          const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
          root.setAttribute("data-theme", next);
          document.getElementById("theme-toggle").textContent = next === "dark" ? "浅色" : "暗色";
        }}
      }});

      loadPreset(0);
    }})();
  </script>
</body>
</html>
"""


def compile_playground(input_dir: Path, output_path: Path) -> list[dict[str, Any]]:
    presets = collect_playground_presets(input_dir)
    html_str = build_playground_html(presets)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_str, encoding="utf-8")
    return presets


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Brief IR v1.6 零服务端离线交互工坊编译器（纯标准库）"
    )
    parser.add_argument("--input-dir", default="outputs/v1", help="提取 8 母型真实示例 IR 的目录（默认 outputs/v1）")
    parser.add_argument("--output", default="outputs/v1/playground.html", help="输出的 Playground HTML 路径")
    args = parser.parse_args(argv)

    presets = compile_playground(Path(args.input_dir), Path(args.output))
    print(f"[OK] PLAYGROUND COMPILED -> {args.output} | 内置 {len(presets)} 大认知母型实时模板与 6 维 JS Linter")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
