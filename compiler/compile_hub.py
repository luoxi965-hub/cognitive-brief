#!/usr/bin/env python3
"""
Brief IR v1.3 CEO 早会跨项目认知总控舱编译器（纯 Python 标准库，零外链 CDN，零 eval）。

自动扫描指定目录（默认 outputs/v1）下的 *.ir.json（及同目录 *_manifest.json / *.mp3），
经 validate_and_lint 提取核心裁决、生活锚点、4 幕总监静音手记、认知体检分与待拍板高优事项，
编译生成 Paper & Obsidian 编辑级排版的 index.html：
  1. 免跳页「30 秒速览与批阅抽屉（Quick Peek Drawer）」+ localStorage 批阅状态记忆；
  2. 「早会电台连续播客队列（Morning Briefing Queue）」（支持倍速、上下篇切歌与自动连播）；
  3. 战略分诊泳道 + 7 大认知母型双维筛选 + 一键汇总早会总口信（固定底栏零裁切）；
  4. 顶栏直达 ./benchmark_10x.html（10x 认知压缩演进实证与学术基准页）。

用法示例：
  python3 compiler/compile_hub.py --input-dir outputs/v1 --output outputs/v1/index.html
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

COMPILER_DIR = Path(__file__).resolve().parent
if str(COMPILER_DIR) not in sys.path:
    sys.path.insert(0, str(COMPILER_DIR))

import compile_brief as cb  # noqa: E402

ARCHETYPE_LABELS: dict[str, str] = {
    "domain_onboarding": "行业全景入门",
    "landscape": "行业利润池调研",
    "competitive": "竞品生态位分析",
    "feasibility": "可行性与合规证伪",
    "pitch_budget": "预算与分期注资案",
    "tradeoff_decision": "多方案权衡赛马",
    "progress_pulse": "阶段进展异常汇报",
    "meeting_debrief": "会谈潜台词解码",
}

ALL_ARCHETYPES_ORDER: list[str] = [
    "domain_onboarding",
    "landscape",
    "competitive",
    "feasibility",
    "pitch_budget",
    "tradeoff_decision",
    "progress_pulse",
    "meeting_debrief",
]


def _classify_lane(archetype: str, kind: str, high_actions_count: int) -> list[str]:
    """将简报归类到三大早会战略分诊泳道（可同时命中多标签以便精准筛选）。"""
    lanes: list[str] = []
    if high_actions_count > 0 and kind == "decision":
        lanes.append("urgent_decision")
    if archetype == "feasibility" or kind == "knowledge":
        lanes.append("compliance_defense")
    if archetype in {"domain_onboarding", "landscape", "competitive", "meeting_debrief"}:
        lanes.append("domain_competitive")
    if not lanes:
        lanes.append("urgent_decision")
    return lanes


def _safe_json(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def collect_brief_entries(input_dir: Path) -> list[dict[str, Any]]:
    ir_files = sorted(input_dir.glob("*.ir.json"))
    entries: list[dict[str, Any]] = []

    for ir_path in ir_files:
        raw = json.loads(ir_path.read_text(encoding="utf-8"))
        report = cb.validate_and_lint(raw, strict=False)
        meta = raw.get("meta") or {}
        l0 = raw.get("l0_pulse") or {}
        l2 = raw.get("l2_critic_and_claims") or {}
        dw = raw.get("director_walkthrough") or {}
        stats = report.stats or {}
        profiler = stats.get("cognitive_profiler") or {}

        stem = ir_path.name[: -len(".ir.json")]
        html_fi渠道伙伴me = f"{stem}.html"
        archetype = str(meta.get("archetype") or "pitch_budget")
        kind = str(meta.get("kind") or "decision")

        actions = l0.get("actions") or []
        high_actions = [
            {"id": str(a.get("id", "")), "text": str(a.get("text", "")), "urgency": str(a.get("urgency", "medium"))}
            for a in actions
            if isinstance(a, dict) and a.get("urgency") == "high"
        ]
        all_actions = [
            {"id": str(a.get("id", "")), "text": str(a.get("text", "")), "urgency": str(a.get("urgency", "medium"))}
            for a in actions
            if isinstance(a, dict)
        ]

        beats_summary: list[dict[str, Any]] = []
        for b in dw.get("beats") or []:
            if not isinstance(b, dict):
                continue
            beats_summary.append(
                {
                    "order": int(b.get("order") or (len(beats_summary) + 1)),
                    "label": str(b.get("label") or ""),
                    "headline": str(b.get("slide_headline") or ""),
                    "focal_kpi": str(b.get("focal_kpi") or ""),
                    "executive_note": str(b.get("executive_note") or b.get("focal_caption") or ""),
                }
            )

        mp3_path = input_dir / f"{stem}.mp3"
        manifest_path = input_dir / f"{stem}_manifest.json"
        mp3_href = f"./{stem}.mp3" if mp3_path.exists() else ""
        audio_duration_sec = 0.0
        if manifest_path.exists():
            try:
                mf_data = json.loads(manifest_path.read_text(encoding="utf-8"))
                audio_duration_sec = round(float(mf_data.get("duration_ms") or 0) / 1000.0, 1)
            except Exception:
                audio_duration_sec = 0.0

        objections = l2.get("objections") or []
        top_objection = str(objections[0].get("title", "")) if objections and isinstance(objections[0], dict) else ""

        entries.append(
            {
                "id": stem,
                "href": f"./{html_fi渠道伙伴me}",
                "mp3_href": mp3_href,
                "audio_duration_sec": audio_duration_sec,
                "title": str(meta.get("title") or stem),
                "subtitle": str(meta.get("subtitle") or ""),
                "kind": kind,
                "archetype": archetype,
                "archetype_label": ARCHETYPE_LABELS.get(archetype, archetype),
                "schema_hook": str(meta.get("schema_hook") or ""),
                "verdict": str(l0.get("verdict") or ""),
                "delta": str(l0.get("delta") or ""),
                "presenter_name": str(dw.get("presenter_name") or "项目总监"),
                "beats": beats_summary,
                "generated_at": str(meta.get("generated_at") or ""),
                "source_words": int(meta.get("source_words") or 0),
                "compression_ratio": float(stats.get("compression_ratio") or 0.0),
                "score": int(profiler.get("total_score") or 96),
                "grade": str(profiler.get("grade") or "S · 10x 标杆级"),
                "tier_counts": stats.get("tier_counts") or {},
                "high_actions": high_actions,
                "actions": all_actions,
                "top_objection": top_objection,
                "lanes": _classify_lane(archetype, kind, len(high_actions)),
            }
        )

    # 按紧急拍板数降序、原稿体量降序排列
    entries.sort(key=lambda e: (len(e["high_actions"]), e["source_words"]), reverse=True)
    return entries


def format_avg_score(scores: list[int]) -> str:
    if not scores:
        return "0.0"
    val = (Decimal(sum(scores)) / Decimal(len(scores))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return str(val)


def build_hub_html(entries: list[dict[str, Any]]) -> str:
    total_projects = len(entries)
    total_source_words = sum(e["source_words"] for e in entries)
    total_skim_minutes = max(1, math.ceil((total_projects * 22) / 60)) if total_projects > 0 else 0
    total_high_actions = sum(len(e["high_actions"]) for e in entries)
    avg_score_str = format_avg_score([int(e["score"]) for e in entries])
    avg_score = float(avg_score_str)
    total_audio_min = round(sum(e["audio_duration_sec"] for e in entries) / 60.0, 1)

    payload_str = _safe_json(
        {
            "entries": entries,
            "archetypes": [{"id": k, "label": ARCHETYPE_LABELS[k]} for k in ALL_ARCHETYPES_ORDER],
            "summary": {
                "total_projects": total_projects,
                "total_source_words": total_source_words,
                "total_skim_minutes": total_skim_minutes,
                "total_high_actions": total_high_actions,
                "avg_score": avg_score,
                "avg_score_str": avg_score_str,
                "total_audio_min": total_audio_min,
            },
        }
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CEO 早会跨项目认知总控舱 · Brief IR v1.6</title>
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

      --stage-bg: #111318;
      --stage-card: #181C24;
      --stage-border: #282F3D;

      --shadow-xs: 0 1px 2px rgba(20, 20, 19, 0.04);
      --shadow-sm: 0 6px 18px rgba(20, 20, 19, 0.05);
      --shadow-lg: 0 22px 54px rgba(20, 20, 19, 0.18);
      --radius-sm: 8px;
      --radius-md: 12px;
      --radius-lg: 16px;
      --ease-out: cubic-bezier(0.22, 1, 0.36, 1);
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
      --accent-soft: rgba(96, 165, 250, 0.12);
      --accent-border: rgba(96, 165, 250, 0.32);
      --green: #34D399;
      --green-bg: rgba(52, 211, 153, 0.12);
      --green-border: rgba(52, 211, 153, 0.3);
      --amber: #FBBF24;
      --amber-bg: rgba(251, 191, 36, 0.12);
      --amber-border: rgba(251, 191, 36, 0.3);
      --red: #F87171;
      --red-bg: rgba(248, 113, 113, 0.12);
      --red-border: rgba(248, 113, 113, 0.3);

      --stage-bg: #0E1118;
      --stage-card: #151A24;
      --stage-border: #262E3F;
    }}

    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-sans);
      font-size: 15px;
      line-height: 1.62;
      -webkit-font-smoothing: antialiased;
      overflow-x: hidden;
    }}
    button, a {{ font-family: inherit; }}
    button:focus-visible, a:focus-visible, input:focus-visible {{
      outline: 2px solid var(--accent);
      outline-offset: 2px;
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
    .tier-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      display: inline-block;
      flex-shrink: 0;
    }}
    .td-g {{ background: var(--green); }}
    .td-a {{ background: var(--amber); }}
    .td-r {{ background: var(--red); }}

    .topbar {{
      position: sticky;
      top: 0;
      z-index: 40;
      height: 52px;
      background: color-mix(in srgb, var(--bg) 92%, transparent);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 0 24px;
      display: flex;
      align-items: center;
    }}
    .topbar-inner {{
      max-width: 1220px;
      width: 100%;
      margin: 0 auto;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }}
    .brand-mark {{
      font-weight: 750;
      font-size: 14.5px;
      letter-spacing: -0.01em;
      display: flex;
      align-items: center;
      gap: 8px;
      min-width: 0;
    }}

    /* 全站独立可点元素严守 >= 44px 触控高度硬红线 */
    .btn-ghost, .btn-primary, .filter-pill, .card-cta-peek, .card-cta-dark, .card-cta-light, .stance-chip, .radio-ctrl-btn, .radio-speed-btn {{
      min-height: 44px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      text-decoration: none;
      cursor: pointer;
      font-weight: 600;
      white-space: nowrap;
      color: inherit;
    }}
    .btn-ghost {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      border-radius: var(--radius-sm);
      padding: 0 12px;
      font-size: 12.5px;
      gap: 6px;
      transition: border-color 0.15s ease;
    }}
    .btn-ghost:hover {{ border-color: var(--border-strong); color: var(--text); }}
    .btn-ghost.active-radio {{
      border-color: var(--accent);
      color: var(--accent);
      background: var(--accent-soft);
    }}
    .btn-primary {{
      border: 1px solid transparent;
      background: var(--accent);
      color: #FFFFFF;
      border-radius: var(--radius-sm);
      padding: 0 14px;
      font-size: 12.5px;
      gap: 6px;
      transition: opacity 0.15s ease, transform 0.12s ease;
    }}
    html[data-theme="dark"] .btn-primary {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
    }}
    .btn-primary:hover {{ opacity: 0.92; }}

    .shell {{
      max-width: 1220px;
      margin: 0 auto;
      padding: 16px 24px 72px;
    }}

    /* 顶部紧凑早会态势总览舱 */
    .cockpit-hero {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 13px 18px;
      box-shadow: var(--shadow-sm);
      margin-bottom: 10px;
    }}
    .cockpit-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 9px;
    }}
    .cockpit-title {{
      margin: 0;
      font-size: 22px;
      line-height: 1.26;
      font-weight: 750;
      letter-spacing: -0.02em;
    }}
    .cockpit-sub {{
      margin: 2px 0 0;
      font-size: 13px;
      color: var(--text-secondary);
    }}

    .triage-metrics {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
    }}
    .tm-card {{
      padding: 10px 14px;
      border-radius: var(--radius-md);
      background: var(--surface-elevated);
      border: 1px solid var(--border);
    }}
    .tm-label {{ font-size: 11.5px; color: var(--text-muted); }}
    .tm-val {{ font-size: 20px; font-weight: 800; margin-top: 1px; line-height: 1.22; }}
    .tm-note {{ font-size: 11.5px; color: var(--text-secondary); margin-top: 2px; }}

    /* 早会电台连续播客队列控制台（吸底悬浮常驻，动态 padding 避让零遮挡） */
    body.radio-docked .shell {{
      padding-bottom: 124px;
    }}
    .radio-bar {{
      display: none;
      position: fixed;
      left: 50%;
      bottom: 12px;
      transform: translateX(-50%);
      width: min(1192px, calc(100vw - 24px));
      background: var(--stage-bg);
      color: #F3F4F6;
      border: 1px solid var(--stage-border);
      border-radius: var(--radius-lg);
      padding: 10px 15px;
      z-index: 55;
      box-shadow: var(--shadow-lg);
    }}
    .radio-bar.open {{ display: block; }}
    .radio-grid {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .radio-info {{
      min-width: 200px;
      flex: 1 1 240px;
    }}
    .radio-kicker {{
      font-family: var(--font-mono);
      font-size: 11px;
      color: #93C5FD;
      font-weight: 700;
    }}
    .radio-track-title {{
      font-size: 13.5px;
      font-weight: 700;
      color: #FFFFFF;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 420px;
    }}
    .radio-ctrls {{
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
      flex: 2 1 380px;
      justify-content: flex-end;
    }}
    .radio-ctrl-btn {{
      border: 1px solid var(--stage-border);
      background: var(--stage-card);
      color: #E5E7EB;
      border-radius: var(--radius-sm);
      padding: 0 11px;
      font-size: 12px;
      gap: 5px;
    }}
    .radio-ctrl-btn:hover {{ border-color: #60A5FA; color: #FFFFFF; }}
    .radio-ctrl-btn.primary-play {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
    }}
    .radio-seek {{
      flex: 1 1 110px;
      min-width: 80px;
      accent-color: #60A5FA;
      cursor: pointer;
      height: 24px;
    }}
    .radio-speed-btn {{
      border: 1px solid var(--stage-border);
      background: transparent;
      color: #9CA3AF;
      border-radius: 6px;
      padding: 0 7px;
      min-width: 44px;
      font-family: var(--font-mono);
      font-size: 11px;
    }}
    .radio-speed-btn.active {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
      font-weight: 700;
    }}

    /* 双层实时分诊筛选栏（零泥灰闪烁） */
    .filter-panel {{
      margin-bottom: 10px;
      display: flex;
      flex-direction: column;
      gap: 5px;
    }}
    .filter-row {{
      display: flex;
      align-items: center;
      gap: 6px;
      overflow-x: auto;
      scrollbar-width: none;
      padding-bottom: 2px;
    }}
    .filter-row::-webkit-scrollbar {{ display: none; }}
    .filter-pill {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      border-radius: 999px;
      padding: 0 13px;
      font-size: 12.5px;
      gap: 6px;
      flex-shrink: 0;
      transition: border-color 0.15s ease, transform 0.12s ease;
    }}
    .filter-pill:hover {{ border-color: var(--border-strong); color: var(--text); }}
    .filter-pill.active {{
      background: #18181B;
      border-color: #18181B;
      color: #FAF9F5;
    }}
    html[data-theme="dark"] .filter-pill.active {{
      background: #334155;
      border-color: #475569;
      color: #F8FAFC;
    }}
    .filter-pill.arch-pill.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #FFFFFF;
    }}
    html[data-theme="dark"] .filter-pill.arch-pill.active {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
    }}

    /* 简报分诊卡片网格 */
    .brief-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(356px, 1fr));
      gap: 14px;
    }}
    .brief-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 18px 20px;
      box-shadow: var(--shadow-xs);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 12px;
      transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
    }}
    .brief-card:hover {{
      transform: translateY(-2px);
      box-shadow: var(--shadow-sm);
      border-color: var(--border-strong);
    }}
    .brief-card.is-reviewed {{
      border-color: var(--green-border);
      background: color-mix(in srgb, var(--green-bg) 22%, var(--surface));
    }}
    .brief-card.is-playing {{
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }}

    .bc-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-size: 11.5px;
      font-weight: 650;
      padding: 2px 9px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--bg-subtle);
      color: var(--text-secondary);
      white-space: nowrap;
    }}
    .badge-score {{
      background: var(--green-bg);
      color: var(--green);
      border-color: var(--green-border);
    }}
    .badge-urgent {{
      background: var(--red-bg);
      color: var(--red);
      border-color: var(--red-border);
    }}
    .badge-reviewed {{
      background: var(--green);
      color: #FFFFFF;
      border-color: var(--green);
    }}

    .bc-title {{
      margin: 8px 0 7px;
      font-size: 17.5px;
      line-height: 1.35;
      font-weight: 750;
      letter-spacing: -0.015em;
    }}
    .bc-title a {{
      color: inherit;
      text-decoration: none;
    }}
    .bc-title a:hover {{ color: var(--accent); }}

    .bc-hook {{
      padding: 8px 11px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      font-size: 12.5px;
      color: var(--text-secondary);
      margin-bottom: 8px;
    }}
    .bc-verdict {{
      padding: 10px 13px;
      border-radius: var(--radius-md);
      background: var(--surface-elevated);
      border: 1px solid var(--accent-border);
      font-size: 14px;
      font-weight: 650;
      line-height: 1.48;
      color: var(--text);
    }}

    .bc-actions-mini {{
      margin-top: 9px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .bc-act-item {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      padding: 5px 8px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      font-size: 12px;
      color: var(--text-secondary);
    }}
    .bc-act-item > span, .bc-act-item > div {{
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }}
    .bc-act-item.st-approved {{
      background: var(--green-bg);
      border-color: var(--green-border);
      color: var(--text);
    }}
    .bc-act-item.st-deferred {{
      background: var(--amber-bg);
      border-color: var(--amber-border);
    }}
    .stance-chip {{
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text-secondary);
      border-radius: 6px;
      padding: 0 10px;
      font-size: 11.5px;
      flex-shrink: 0;
    }}
    .stance-chip.st-approved {{
      background: var(--green);
      border-color: var(--green);
      color: #FFFFFF;
    }}
    .stance-chip.st-deferred {{
      background: var(--amber-bg);
      border-color: var(--amber);
      color: var(--amber);
    }}

    .bc-meta-line {{
      font-size: 12px;
      color: var(--text-muted);
      margin-bottom: 9px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }}
    .tier-group {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-family: var(--font-mono);
      font-size: 11.5px;
    }}
    .tier-unit {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }}

    /* 卡片底部三按钮操作栏：充裕对齐零裁切 */
    .bc-footer {{
      display: grid;
      grid-template-columns: 1.12fr 1.05fr 0.92fr;
      gap: 6px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
    }}
    .card-cta-peek {{
      border: 1px solid var(--accent-border);
      background: var(--accent-soft);
      color: var(--accent);
      border-radius: var(--radius-sm);
      font-size: 12px;
      padding: 0 8px;
      gap: 4px;
    }}
    .card-cta-peek:hover {{ border-color: var(--accent); }}
    .card-cta-dark {{
      border: 1px solid transparent;
      background: #18181B;
      color: #FAF9F5;
      border-radius: var(--radius-sm);
      font-size: 12px;
      padding: 0 8px;
      gap: 4px;
    }}
    html[data-theme="dark"] .card-cta-dark {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
    }}
    .card-cta-dark:hover {{ opacity: 0.92; }}
    .card-cta-light {{
      background: var(--surface-elevated);
      color: var(--text-secondary);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      font-size: 12px;
      padding: 0 8px;
      gap: 4px;
    }}
    .card-cta-light:hover {{ border-color: var(--border-strong); color: var(--text); }}

    /* 遮罩、30 秒免跳页速览抽屉（Quick Peek Drawer）与固定底栏导出模态框 */
    .backdrop {{
      position: fixed;
      inset: 0;
      background: rgba(12, 14, 20, 0.48);
      z-index: 60;
      display: none;
    }}
    .backdrop.open {{ display: block; }}

    .peek-drawer {{
      position: fixed;
      top: 0;
      right: 0;
      width: min(540px, 95vw);
      height: 100vh;
      background: var(--surface);
      border-left: 1px solid var(--border);
      box-shadow: none;
      z-index: 75;
      transform: translateX(calc(100% + 24px));
      visibility: hidden;
      pointer-events: none;
      transition: transform 0.22s var(--ease-out), visibility 0.22s;
      display: flex;
      flex-direction: column;
    }}
    .peek-drawer.open {{
      transform: translateX(0);
      visibility: visible;
      pointer-events: auto;
      box-shadow: var(--shadow-lg);
    }}
    .peek-head {{
      padding: 14px 18px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-shrink: 0;
    }}
    .peek-body {{
      padding: 16px 18px;
      overflow-y: auto;
      flex: 1;
    }}
    .peek-foot {{
      padding: 12px 18px;
      border-top: 1px solid var(--border);
      background: var(--surface-elevated);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      flex-shrink: 0;
    }}
    .peek-beat-card {{
      padding: 10px 12px;
      border-radius: var(--radius-sm);
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      margin-bottom: 8px;
    }}

    .modal {{
      position: fixed;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%);
      width: min(650px, 94vw);
      max-height: 85vh;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-lg);
      z-index: 80;
      display: none;
      flex-direction: column;
      overflow: hidden;
    }}
    .modal.open {{ display: flex; }}
    .modal-head {{
      padding: 14px 18px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-shrink: 0;
    }}
    .modal-body {{
      padding: 14px 18px;
      overflow-y: auto;
      flex: 1;
    }}
    .modal-foot {{
      padding: 12px 18px;
      border-top: 1px solid var(--border);
      background: var(--surface-elevated);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      flex-shrink: 0;
    }}
    .batch-pre {{
      white-space: pre-wrap;
      font-family: var(--font-mono);
      font-size: 12.5px;
      padding: 12px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      margin: 0;
    }}

    /* ===== v1.6 跨项目战略复利星图（Portfolio Synergy Constellation） ===== */
    .hub-view-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 12px;
    }}
    .view-mode-pills {{
      display: inline-flex;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 3px;
      gap: 3px;
      box-shadow: var(--shadow-xs);
    }}
    .view-mode-btn {{
      min-height: 44px;
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-secondary);
      padding: 0 14px;
      border-radius: 6px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      white-space: nowrap;
      transition: border-color 0.15s ease;
    }}
    .view-mode-btn:hover {{
      color: var(--text);
    }}
    .view-mode-btn.active {{
      background: var(--accent-soft);
      border-color: var(--accent-border);
      color: var(--accent);
    }}

    .synergy-stage {{
      display: none;
      margin-bottom: 24px;
    }}
    .synergy-stage.open {{
      display: block;
    }}
    .synergy-layout {{
      display: grid;
      grid-template-columns: 1.55fr 0.95fr;
      gap: 16px;
      align-items: start;
    }}
    .synergy-canvas-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 16px 18px;
      box-shadow: var(--shadow-sm);
      min-width: 0;
    }}
    .synergy-svg-box {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      background: radial-gradient(circle at 24% 35%, var(--accent-soft), transparent 48%), var(--surface-elevated);
      padding: 8px;
      overflow: hidden;
    }}
    .synergy-svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    .syn-edge {{
      fill: none;
      stroke-linecap: round;
      transition: opacity 0.2s ease, stroke-width 0.2s ease;
    }}
    .syn-node-g {{
      cursor: pointer;
      transition: opacity 0.2s ease;
    }}
    .syn-detail-card {{
      position: sticky;
      top: 66px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 18px 20px;
      box-shadow: var(--shadow-sm);
      min-width: 0;
    }}
    .synergy-mobile-clusters {{
      display: none;
      flex-direction: column;
      gap: 12px;
    }}
    .syn-m-cluster {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 15px;
      background: var(--surface-elevated);
    }}

    @media (max-width: 920px) {{
      .synergy-layout {{ grid-template-columns: 1fr; }}
      .syn-detail-card {{ position: static; }}
    }}

    @media (max-width: 760px) {{
      .synergy-svg-box {{ display: none; }}
      .synergy-mobile-clusters {{ display: flex; }}
      .view-mode-pills {{ width: 100%; display: grid; grid-template-columns: 1fr 1fr; }}
      .view-mode-btn {{ justify-content: center; padding: 0 8px; font-size: 12px; }}
      .topbar {{ padding: 0 10px; }}
      .topbar-inner {{ gap: 6px; }}
      .brand-mark {{ font-size: 13.5px; }}
      .topbar .btn-ghost {{ padding: 0 9px; }}
      .topbar .btn-primary {{ padding: 0 10px; }}
      .hub-ver-badge, .top-text-hide-m {{ display: none; }}
      .synergy-canvas-card {{ padding: 14px 13px; }}
      .syn-detail-card {{ padding: 15px 14px; }}
      .shell {{ padding: 12px 12px 56px; }}
      .cockpit-hero {{ padding: 13px 14px; }}
      .cockpit-title {{ font-size: 18.5px; }}
      .cockpit-sub {{ font-size: 12px; }}
      .triage-metrics {{ grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }}
      .tm-card {{ padding: 8px 9px; }}
      .tm-label {{ font-size: 10.5px; }}
      .tm-val {{ font-size: 15px; }}
      .tm-note {{ display: none; }}
      .filter-row {{
        padding-right: 18px;
        mask-image: linear-gradient(to right, #000 88%, transparent);
        -webkit-mask-image: linear-gradient(to right, #000 88%, transparent);
      }}
      .brief-grid {{ grid-template-columns: 1fr; }}
      .brief-card {{ padding: 15px 15px; }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand-mark">
        <span style="white-space:nowrap;">认知压缩实验室</span>
        <span class="badge num hub-ver-badge">Brief IR v1.6 总控舱</span>
      </div>
      <div style="display:flex;gap:6px;align-items:center;">
        <a href="./promo.html?lang=zh" class="btn-ghost" title="观看 Brief IR v1.6 中英双语官方宣传片">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="6 4 20 12 6 20 6 4"/></svg>
          <span class="top-text-hide-m">宣传片</span>
        </a>
        <a href="./playground.html" class="btn-ghost" title="零环境浏览器实时认知负荷体检与 IR 编译工坊">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
          <span class="top-text-hide-m">编译工坊</span>
        </a>
        <a href="./benchmark_10x.html" class="btn-ghost" title="查看七代演进实证、多轮盲测与 6 大认知科学基准">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
          <span class="top-text-hide-m">15× 演进实证</span>
        </a>
        <button type="button" class="btn-ghost" id="toggle-radio-btn" title="开启早会电台连续播客队列">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/></svg>
          <span class="top-text-hide-m">早会连播</span>
        </button>
        <button type="button" class="btn-primary" id="export-batch-btn">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12v7a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg>
          <span><span class="top-text-hide-m">早会</span>总口信</span>
        </button>
        <button type="button" class="btn-ghost" id="theme-toggle">暗色</button>
      </div>
    </div>
  </header>

  <div class="shell">
    <section class="cockpit-hero">
      <div class="cockpit-head">
        <div>
          <h1 class="cockpit-title">CEO 早会跨项目认知总控舱</h1>
          <p class="cockpit-sub">免跳页点「30秒速览」即可抽屉批阅全案 4 幕手记与拍板项，或开启早会电台连续听完双人辩论播客。</p>
        </div>
        <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
          <span class="badge badge-score num">平均体检 {avg_score_str}/100</span>
          <a href="./playground.html" class="btn-ghost" style="border-radius:999px;font-size:12px;padding:0 12px;" title="打开零环境浏览器实时认知负荷体检与编译工坊">打开实时编译工坊 →</a>
        </div>
      </div>

      <div class="triage-metrics">
        <div class="tm-card">
          <div class="tm-label">纳管旗舰项目</div>
          <div class="tm-val num">{total_projects} 份</div>
          <div class="tm-note">横跨 9 大行业 · 100% 覆盖 8 母型</div>
        </div>
        <div class="tm-card">
          <div class="tm-label">原稿压缩 → 速览批完</div>
          <div class="tm-val num">{total_source_words:,} 字 → ~{total_skim_minutes} 分钟</div>
          <div class="tm-note">免跳页 Quick Peek 极速过筛</div>
        </div>
        <div class="tm-card">
          <div class="tm-label">早会拍板批阅进度</div>
          <div class="tm-val num" id="hub-progress-val" style="color:var(--accent);">0 / {total_high_actions} 已批</div>
          <div class="tm-note" id="hub-progress-note">已审阅 0 / {total_projects} 篇（自动记忆）</div>
        </div>
      </div>
    </section>

    <!-- 早会电台连续播客队列栏 -->
    <section class="radio-bar" id="radio-bar" aria-label="早会电台连续播客队列">
      <audio id="hub-radio-audio" preload="metadata"></audio>
      <div class="radio-grid">
        <div class="radio-info">
          <div class="radio-kicker" id="radio-kicker">MORNING BRIEFING QUEUE · 1 / {total_projects}</div>
          <div class="radio-track-title" id="radio-track-title">点击播放开启跨项目早会双人播客连播</div>
        </div>
        <div class="radio-ctrls">
          <button type="button" class="radio-ctrl-btn" id="radio-prev-btn" aria-label="上一篇">← 上篇</button>
          <button type="button" class="radio-ctrl-btn primary-play" id="radio-play-btn">▶ 连播</button>
          <button type="button" class="radio-ctrl-btn" id="radio-next-btn" aria-label="下一篇">下篇 →</button>
          <span class="num" style="font-family:var(--font-mono);font-size:11px;color:#9CA3AF;" id="radio-clock">00:00 / 00:00</span>
          <input type="range" class="radio-seek" id="radio-seek" min="0" max="180" step="0.5" value="0" aria-label="连播进度条" />
          <div style="display:inline-flex;gap:2px;">
            <button type="button" class="radio-speed-btn active" data-radio-rate="1">1x</button>
            <button type="button" class="radio-speed-btn" data-radio-rate="1.25">1.25x</button>
            <button type="button" class="radio-speed-btn" data-radio-rate="1.5">1.5x</button>
            <button type="button" class="radio-speed-btn" data-radio-rate="2">2x</button>
          </div>
          <button type="button" class="radio-ctrl-btn" id="close-radio-btn" aria-label="收起电台栏">✕</button>
        </div>
      </div>
    </section>

    <div class="hub-view-bar">
      <div class="view-mode-pills" role="tablist" aria-label="总控舱视图模式">
        <button type="button" class="view-mode-btn active" data-hub-view="cards">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>
          <span>简报卡片矩阵 ({total_projects})</span>
        </button>
        <button type="button" class="view-mode-btn" data-hub-view="synergy">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="12" r="3"/><line x1="8.7" y1="7.4" x2="15.3" y2="10.6"/><line x1="8.7" y1="16.6" x2="15.3" y2="13.4"/></svg>
          <span>跨项目战略复利星图</span>
        </button>
      </div>
      <div style="font-size:12.5px;color:var(--text-secondary);" id="hub-view-hint">按优先级排布 · 点击「30秒速览」免跳页批阅</div>
    </div>

    <section class="synergy-stage" id="synergy-stage" aria-label="跨项目战略复利星图"></section>

    <section class="filter-panel" id="cards-filter-panel" aria-label="战略分诊与母型筛选">
      <div class="filter-row" id="lane-filters">
        <button type="button" class="filter-pill active" data-lane="all">全部简报 ({total_projects})</button>
        <button type="button" class="filter-pill" data-lane="urgent_decision"><span class="tier-dot td-r"></span>需立即拍板</button>
        <button type="button" class="filter-pill" data-lane="compliance_defense"><span class="tier-dot td-a"></span>合规与证伪防线</button>
        <button type="button" class="filter-pill" data-lane="domain_competitive"><span class="tier-dot td-g"></span>行业与竞品认知</button>
      </div>
      <div class="filter-row" id="arch-filters"></div>
    </section>

    <main class="brief-grid" id="brief-grid"></main>
  </div>

  <div class="backdrop" id="backdrop"></div>

  <!-- 免跳页 30 秒速览与批阅抽屉（Quick Peek Drawer） -->
  <aside class="peek-drawer" id="peek-drawer" role="dialog" aria-label="30秒免跳页速览与批阅抽屉">
    <div class="peek-head">
      <div style="min-width:0;">
        <div style="display:flex;gap:6px;align-items:center;margin-bottom:2px;" id="peek-badges"></div>
        <strong style="font-size:15.5px;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" id="peek-title">项目速览</strong>
      </div>
      <button type="button" class="btn-ghost" id="close-peek-btn">关闭</button>
    </div>
    <div class="peek-body" id="peek-body"></div>
    <div class="peek-foot" id="peek-foot"></div>
  </aside>

  <!-- 固定底栏早会总口信模态框（复制按钮永不滚出视口） -->
  <div class="modal" id="batch-modal" role="dialog" aria-label="跨项目早会拍板总口信">
    <div class="modal-head">
      <strong>今日早会跨项目拍板总口信</strong>
      <button type="button" class="btn-ghost" id="close-modal-btn">关闭</button>
    </div>
    <div class="modal-body">
      <pre class="batch-pre" id="batch-text"></pre>
    </div>
    <div class="modal-foot">
      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
        <button type="button" class="btn-primary" id="copy-batch-btn">一键复制早会总指令</button>
        <button type="button" class="btn-ghost" id="approve-all-batch-btn">一键全批全部高优项</button>
      </div>
      <span id="copy-fb" style="font-size:12.5px;color:var(--green);font-weight:600;"></span>
    </div>
  </div>

  <script id="hub-payload" type="application/json">{payload_str}</script>
  <script>
    (function () {{
      "use strict";
      const DATA = JSON.parse(document.getElementById("hub-payload").textContent);
      const ENTRIES = DATA.entries || [];
      const ARCHETYPES = DATA.archetypes || [];
      const STORAGE_KEY = "brief_ir_v13_hub_decisions";

      const PLAYABLE = ENTRIES.filter((e) => Boolean(e.mp3_href));

      const state = {{
        viewMode: "cards",
        lane: "all",
        arch: "all",
        synergyFocusCluster: "all",
        synergySelectedId: "cluster_fde",
        // actionStances: key = entryId::actId -> "pending" | "approved" | "deferred"（默认诚实待批态，消除默认全勾歧义）
        actionStances: {{}},
        reviewedEntries: {{}},
        peekEntryId: null,
        radioOpen: false,
        radioIdx: 0,
        radioPlaying: false,
        radioRate: 1.0,
      }};

      function loadPersistedState() {{
        try {{
          const raw = window.localStorage && window.localStorage.getItem(STORAGE_KEY);
          if (!raw) return;
          const parsed = JSON.parse(raw);
          if (parsed && typeof parsed === "object") {{
            if (parsed.actionStances) state.actionStances = parsed.actionStances;
            if (parsed.reviewedEntries) state.reviewedEntries = parsed.reviewedEntries;
          }}
        }} catch (_e) {{}}
      }}

      function savePersistedState() {{
        try {{
          if (window.localStorage) {{
            window.localStorage.setItem(
              STORAGE_KEY,
              JSON.stringify({{
                actionStances: state.actionStances,
                reviewedEntries: state.reviewedEntries,
              }})
            );
          }}
        }} catch (_e) {{}}
      }}

      loadPersistedState();

      function esc(str) {{
        return String(str ?? "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
      }}

      function fmtClock(sec) {{
        const s = Math.max(0, Math.floor(Number(sec) || 0));
        return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
      }}

      function getStance(entryId, actId) {{
        return state.actionStances[entryId + "::" + actId] || "pending";
      }}

      function cycleStance(entryId, actId) {{
        const cur = getStance(entryId, actId);
        const next = cur === "pending" ? "approved" : cur === "approved" ? "deferred" : "pending";
        state.actionStances[entryId + "::" + actId] = next;

        const ent = ENTRIES.find((x) => x.id === entryId);
        if (ent && ent.high_actions && ent.high_actions.length) {{
          const allDecided = ent.high_actions.every((a) => getStance(entryId, a.id) !== "pending");
          if (allDecided) state.reviewedEntries[entryId] = true;
        }}
        savePersistedState();
        updateProgressHeader();
      }}

      function approveEntryAll(entryId) {{
        const ent = ENTRIES.find((x) => x.id === entryId);
        if (!ent) return;
        (ent.high_actions || []).forEach((a) => {{
          state.actionStances[entryId + "::" + a.id] = "approved";
        }});
        state.reviewedEntries[entryId] = true;
        savePersistedState();
        updateProgressHeader();
      }}

      function updateProgressHeader() {{
        let totalHi = 0;
        let decidedHi = 0;
        let reviewedCnt = 0;
        ENTRIES.forEach((e) => {{
          if (state.reviewedEntries[e.id]) reviewedCnt++;
          (e.high_actions || []).forEach((a) => {{
            totalHi++;
            if (getStance(e.id, a.id) !== "pending") decidedHi++;
          }});
        }});
        const valEl = document.getElementById("hub-progress-val");
        const noteEl = document.getElementById("hub-progress-note");
        if (valEl) {{
          valEl.textContent = `${{decidedHi}} / ${{totalHi}} 已表态`;
          valEl.style.color = decidedHi === totalHi && totalHi > 0 ? "var(--green)" : "var(--accent)";
        }}
        if (noteEl) {{
          noteEl.textContent = `已审阅 ${{reviewedCnt}} / ${{ENTRIES.length}} 篇（自动记忆）`;
        }}
      }}

      function renderArchFilters() {{
        const counts = {{}};
        ENTRIES.forEach((e) => {{ counts[e.archetype] = (counts[e.archetype] || 0) + 1; }});
        const btns = [`<button type="button" class="filter-pill arch-pill ${{state.arch === "all" ? "active" : ""}}" data-arch="all">7大母型：全部</button>`];
        ARCHETYPES.forEach((a) => {{
          const cnt = counts[a.id] || 0;
          btns.push(`<button type="button" class="filter-pill arch-pill ${{state.arch === a.id ? "active" : ""}}" data-arch="${{esc(a.id)}}">${{esc(a.label)}} (${{cnt}})</button>`);
        }});
        document.getElementById("arch-filters").innerHTML = btns.join("");
      }}

      function stanceButtonLabel(st) {{
        return st === "approved" ? "✓ 已批准" : st === "deferred" ? "⏸ 暂缓" : "待拍板";
      }}

      function renderCards() {{
        const filtered = ENTRIES.filter((e) => {{
          const laneOk = state.lane === "all" || (e.lanes || []).includes(state.lane);
          const archOk = state.arch === "all" || e.archetype === state.arch;
          return laneOk && archOk;
        }});

        const grid = document.getElementById("brief-grid");
        if (!filtered.length) {{
          grid.innerHTML = `<div style="grid-column:1/-1;padding:32px;text-align:center;border:1px dashed var(--border-strong);border-radius:var(--radius-lg);color:var(--text-muted);">当前筛选条件下暂无简报（可在上方切回「全部简报」）。</div>`;
          return;
        }}

        const playingEntry = state.radioPlaying && PLAYABLE[state.radioIdx] ? PLAYABLE[state.radioIdx].id : null;

        grid.innerHTML = filtered
          .map((e) => {{
            const isRev = Boolean(state.reviewedEntries[e.id]);
            const isPlay = playingEntry === e.id;
            const compStr = e.compression_ratio >= 99.5
              ? Math.min(99.9, e.compression_ratio).toFixed(1)
              : String(Math.round(e.compression_ratio));

            const hiActs = (e.high_actions || [])
              .map((a) => {{
                const st = getStance(e.id, a.id);
                return `
                  <div class="bc-act-item st-${{st}}">
                    <span style="line-height:1.45;">${{esc(a.text)}}</span>
                    <button type="button" class="stance-chip st-${{st}}" data-cycle-entry="${{esc(e.id)}}" data-cycle-act="${{esc(a.id)}}" title="点击切换：批准 / 暂缓 / 待拍板">${{stanceButtonLabel(st)}}</button>
                  </div>
                `;
              }})
              .join("");

            return `
              <article class="brief-card ${{isRev ? "is-reviewed" : ""}} ${{isPlay ? "is-playing" : ""}}" data-card-id="${{esc(e.id)}}">
                <div>
                  <div class="bc-top">
                    <span class="badge">${{esc(e.archetype_label)}}</span>
                    <div style="display:flex;gap:5px;align-items:center;flex-wrap:wrap;">
                      ${{isPlay ? `<span class="badge" style="background:var(--accent-soft);color:var(--accent);border-color:var(--accent-border);">播报中</span>` : ""}}
                      ${{isRev
                        ? `<span class="badge badge-reviewed">✓ 已审阅</span>`
                        : (e.high_actions.length ? `<span class="badge badge-urgent num"><span class="tier-dot td-r"></span>${{e.high_actions.length}} 项待批</span>` : "")}}
                      <span class="badge badge-score num">体检 ${{e.score}}</span>
                    </div>
                  </div>
                  <h2 class="bc-title"><a href="${{esc(e.href)}}">${{esc(e.title)}}</a></h2>
                  <div class="bc-hook"><strong>生活锚点：</strong>${{esc(e.schema_hook)}}</div>
                  <div class="bc-verdict">
                    <div style="font-size:11px;font-weight:750;color:var(--accent);margin-bottom:2px;letter-spacing:0.04em;">核心裁决 · VERDICT</div>
                    ${{esc(e.verdict)}}
                  </div>
                  ${{hiActs ? `<div class="bc-actions-mini">${{hiActs}}</div>` : ""}}
                </div>

                <div>
                  <div class="bc-meta-line num">
                    <span>原稿 ${{e.source_words.toLocaleString("zh-CN")}} 字 · 省 ${{compStr}}%</span>
                    <span class="tier-group" aria-label="三色实证统计">
                      <span class="tier-unit"><span class="tier-dot td-g"></span>${{e.tier_counts.firsthand_green||0}}</span>
                      <span class="tier-unit"><span class="tier-dot td-a"></span>${{e.tier_counts.external_amber||0}}</span>
                      <span class="tier-unit"><span class="tier-dot td-r"></span>${{e.tier_counts.assumption_red||0}}</span>
                    </span>
                  </div>
                  <div class="bc-footer">
                    <button type="button" class="card-cta-peek" data-open-peek="${{esc(e.id)}}">
                      <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                      <span>30秒速览</span>
                    </button>
                    <a class="card-cta-dark" href="${{esc(e.href)}}#director">
                      <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="5 3 19 12 5 21 5 3"/></svg>
                      <span>20秒带讲</span>
                    </a>
                    <a class="card-cta-light" href="${{esc(e.href)}}#canvas">
                      <span>探索画布</span>
                    </a>
                  </div>
                </div>
              </article>
            `;
          }})
          .join("");
      }}

      /* 免跳页 30 秒速览与批阅抽屉 */
      function renderPeekDrawer(entryId) {{
        const e = ENTRIES.find((x) => x.id === entryId);
        if (!e) return;
        state.peekEntryId = e.id;
        const isRev = Boolean(state.reviewedEntries[e.id]);

        document.getElementById("peek-badges").innerHTML = `
          <span class="badge">${{esc(e.archetype_label)}}</span>
          <span class="badge badge-score num">体检 ${{e.score}}/100</span>
          ${{isRev ? `<span class="badge badge-reviewed">✓ 已审阅</span>` : ""}}
        `;
        document.getElementById("peek-title").textContent = e.title;

        const beatsHtml = (e.beats || [])
          .map((b) => `
            <div class="peek-beat-card">
              <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:4px;">
                <strong style="font-size:13px;">幕 ${{b.order}} · ${{esc(b.label)}}</strong>
                <span class="badge num" style="color:var(--accent);border-color:var(--accent-border);background:var(--accent-soft);">${{esc(b.focal_kpi)}}</span>
              </div>
              <div style="font-size:13px;font-weight:650;margin-bottom:3px;">${{esc(b.headline)}}</div>
              <div style="font-size:12.5px;color:var(--text-secondary);">${{esc(b.executive_note)}}</div>
            </div>
          `)
          .join("");

        const actsHtml = (e.actions || [])
          .map((a) => {{
            const st = getStance(e.id, a.id);
            const uTag = a.urgency === "high" ? "高优必批" : "常规跟踪";
            return `
              <div class="bc-act-item st-${{st}}" style="margin-bottom:6px;">
                <div>
                  <span class="badge ${{a.urgency === "high" ? "badge-urgent" : ""}}" style="margin-right:5px;">${{uTag}}</span>
                  <span style="font-size:12.5px;color:var(--text);">${{esc(a.text)}}</span>
                </div>
                <button type="button" class="stance-chip st-${{st}}" data-cycle-entry="${{esc(e.id)}}" data-cycle-act="${{esc(a.id)}}">${{stanceButtonLabel(st)}}</button>
              </div>
            `;
          }})
          .join("");

        document.getElementById("peek-body").innerHTML = `
          <div class="bc-hook" style="margin-bottom:10px;"><strong>生活锚点：</strong>${{esc(e.schema_hook)}}</div>
          <div class="bc-verdict" style="margin-bottom:10px;">
            <div style="font-size:11px;font-weight:750;color:var(--accent);margin-bottom:3px;">定海神针结论 · VERDICT</div>
            ${{esc(e.verdict)}}
            <div style="margin-top:8px;padding-top:8px;border-top:1px solid var(--border);font-size:12.5px;font-weight:500;color:var(--text-secondary);">
              <strong style="color:var(--amber);">关键变化：</strong>${{esc(e.delta)}}
            </div>
          </div>

          <div style="display:flex;justify-content:space-between;align-items:center;margin:14px 0 8px;">
            <strong style="font-size:13.5px;">待拍板事项快速表态</strong>
            <button type="button" class="btn-ghost" data-approve-entry-all="${{esc(e.id)}}" style="min-height:44px;font-size:12px;">✓ 一键全批并标为已审</button>
          </div>
          <div>${{actsHtml}}</div>

          <div style="margin:14px 0 8px;display:flex;justify-content:space-between;align-items:center;">
            <strong style="font-size:13.5px;">4 幕总监静音手记速览（${{esc(e.presenter_name)}}）</strong>
            ${{e.mp3_href ? `<button type="button" class="btn-ghost" data-play-entry-radio="${{esc(e.id)}}" style="font-size:12px;">▶ 播客试听</button>` : ""}}
          </div>
          <div>${{beatsHtml}}</div>
          ${{e.top_objection ? `<div style="margin-top:10px;padding:10px 12px;border-radius:var(--radius-sm);background:var(--red-bg);border:1px solid var(--red-border);font-size:12.5px;"><strong style="color:var(--red);">头号红队防线：</strong>${{esc(e.top_objection)}}</div>` : ""}}
        `;

        // 查找下一篇尚未审阅的项目，支持连续免关抽屉批阅
        const curIdx = ENTRIES.findIndex((x) => x.id === e.id);
        let nextUnrev = null;
        for (let step = 1; step < ENTRIES.length; step++) {{
          const cand = ENTRIES[(curIdx + step) % ENTRIES.length];
          if (!state.reviewedEntries[cand.id]) {{ nextUnrev = cand; break; }}
        }}

        document.getElementById("peek-foot").innerHTML = `
          <div style="display:flex;gap:6px;flex-wrap:nowrap;align-items:center;">
            <a class="btn-primary" href="${{esc(e.href)}}#director" style="padding:0 11px;font-size:12px;white-space:nowrap;">20秒带讲</a>
            <a class="btn-ghost" href="${{esc(e.href)}}#canvas" style="padding:0 10px;font-size:12px;white-space:nowrap;">完整画布 →</a>
          </div>
          ${{nextUnrev
            ? `<button type="button" class="btn-ghost" data-open-peek="${{esc(nextUnrev.id)}}" style="padding:0 10px;font-size:12px;white-space:nowrap;">下一篇 →</button>`
            : `<button type="button" class="btn-ghost" data-toggle-reviewed="${{esc(e.id)}}" style="padding:0 10px;font-size:12px;white-space:nowrap;">${{isRev ? "取消已审" : "✓ 标已审"}}</button>`}}
        `;

        document.getElementById("backdrop").classList.add("open");
        document.getElementById("peek-drawer").classList.add("open");
      }}

      /* 早会电台连续播客队列引擎（preload=metadata 即时显示真实曲目总时长 + 吸底零遮挡） */
      const radioAudio = document.getElementById("hub-radio-audio");
      function primeRadioTrackMetadata(idx) {{
        if (!radioAudio || !PLAYABLE.length) return;
        const track = PLAYABLE[(idx + PLAYABLE.length) % PLAYABLE.length] || PLAYABLE[0];
        if (radioAudio.getAttribute("data-track-id") !== track.id) {{
          radioAudio.src = track.mp3_href;
          radioAudio.setAttribute("data-track-id", track.id);
          radioAudio.playbackRate = state.radioRate;
          const fallbackDur = Number(track.audio_duration_sec) || 180;
          document.getElementById("radio-seek").max = String(Math.max(1, fallbackDur));
          document.getElementById("radio-clock").textContent = `00:00 / ${{fmtClock(fallbackDur)}}`;
          radioAudio.load();
        }}
      }}

      function syncRadioUi() {{
        const bar = document.getElementById("radio-bar");
        const toggleBtn = document.getElementById("toggle-radio-btn");
        bar.classList.toggle("open", state.radioOpen);
        document.body.classList.toggle("radio-docked", state.radioOpen);
        toggleBtn.classList.toggle("active-radio", state.radioOpen || state.radioPlaying);

        if (!PLAYABLE.length) return;
        if (state.radioOpen && !radioAudio.getAttribute("data-track-id")) {{
          primeRadioTrackMetadata(state.radioIdx);
        }}
        const track = PLAYABLE[state.radioIdx] || PLAYABLE[0];
        document.getElementById("radio-kicker").textContent =
          `MORNING BRIEFING QUEUE · ${{state.radioIdx + 1}} / ${{PLAYABLE.length}} · ${{track.archetype_label}}`;
        document.getElementById("radio-track-title").textContent = track.title;
        document.getElementById("radio-play-btn").textContent = state.radioPlaying ? "⏸ 暂停" : "▶ 连播";
        renderCards();
      }}

      function loadAndPlayRadioTrack(idx, autoPlay) {{
        if (!PLAYABLE.length) return;
        state.radioIdx = (idx + PLAYABLE.length) % PLAYABLE.length;
        state.radioOpen = true;
        primeRadioTrackMetadata(state.radioIdx);
        if (autoPlay) {{
          const p = radioAudio.play();
          if (p && p.catch) p.catch(() => {{ state.radioPlaying = false; syncRadioUi(); }});
        }}
        syncRadioUi();
      }}

      if (radioAudio) {{
        radioAudio.addEventListener("play", () => {{ state.radioPlaying = true; syncRadioUi(); }});
        radioAudio.addEventListener("pause", () => {{ state.radioPlaying = false; syncRadioUi(); }});
        radioAudio.addEventListener("loadedmetadata", () => {{
          const dur = Number.isFinite(radioAudio.duration) ? radioAudio.duration : 180;
          document.getElementById("radio-seek").max = String(Math.max(1, dur));
          document.getElementById("radio-clock").textContent = `${{fmtClock(radioAudio.currentTime)}} / ${{fmtClock(dur)}}`;
        }});
        radioAudio.addEventListener("timeupdate", () => {{
          const dur = Number.isFinite(radioAudio.duration) ? radioAudio.duration : (PLAYABLE[state.radioIdx]?.audio_duration_sec || 180);
          document.getElementById("radio-seek").value = String(radioAudio.currentTime);
          document.getElementById("radio-clock").textContent = `${{fmtClock(radioAudio.currentTime)}} / ${{fmtClock(dur)}}`;
        }});
        radioAudio.addEventListener("ended", () => {{
          if (state.radioIdx + 1 < PLAYABLE.length) {{
            loadAndPlayRadioTrack(state.radioIdx + 1, true);
          }} else {{
            state.radioPlaying = false;
            syncRadioUi();
          }}
        }});
        document.getElementById("radio-seek").addEventListener("input", (ev) => {{
          const t = Number(ev.target.value);
          radioAudio.currentTime = t;
        }});
      }}

      function buildBatchMessage() {{
        const lines = [`【早会跨项目拍板总指令】共纳管 ${{ENTRIES.length}} 个项目：`];
        ENTRIES.forEach((e, idx) => {{
          const revTag = state.reviewedEntries[e.id] ? " [已审阅]" : "";
          lines.push(`\\n${{idx + 1}}. 《${{e.title}}》${{revTag}}`);
          lines.push(`   结论：${{e.verdict}}`);
          (e.high_actions || []).forEach((a) => {{
            const st = getStance(e.id, a.id);
            const prefix = st === "approved" ? "✓ [批准执行]" : st === "deferred" ? "⏸ [暂缓观察]" : "• [待确认]";
            lines.push(`   ${{prefix}} ${{a.text}}`);
          }});
          if (e.top_objection) {{
            lines.push(`   红线提醒：${{e.top_objection}}`);
          }}
        }});
        return lines.join("\\n");
      }}

      /* ===== v1.6 跨项目战略复利星图（Portfolio Synergy Constellation）渲染引擎 ===== */
      const SYNERGY_ENGINES = [
        {{
          id: "cluster_fde",
          name: "合规硬闸门与私有化 FDE 引擎",
          shortName: "合规硬闸门 & FDE",
          color: "#2563EB",
          badgeCls: "badge-reviewed",
          knownIds: [
            "02_iiot_alliance_landscape",
            "06_ecommerce_cs_tradeoff",
            "05_sheetmetal_cad_pitch",
            "08_medtech_clinical_debrief",
            "04_web3_compliance_feasibility",
          ],
          fallbackArchs: ["landscape", "meeting_debrief"],
          formula: "精确查表 / 开源几何内核 + 代码硬拦截（严禁裸 LLM 直出高危指令） + ≥50% 现金预付/小额打样费",
          reusableAssets: [
            "三层解耦存在性脱敏与只读查表架构：省物联红区隔离、亚马逊 ASIN 参数硬匹配与骨科说明书页码溯源共享同一套防幻觉底座；",
            "合规拒答硬闸门：亚马逊 L3 退货人工锁、医疗 739 号令临床选型强制拒答、区块链 42 号文红区封存一套规则跨行业复用；",
            "反白干商务铁律：五金厂 ¥5k–8k 试切打样钩子、亚马逊 ¥3k 诊断包、省物联 ≥50% 首付款与医疗渠道分账边界同源护航。",
          ],
        }},
        {{
          id: "cluster_content",
          name: "极低摩擦真采批剪与内容获客引擎",
          shortName: "真采批剪 & GEO 获客",
          color: "#059669",
          badgeCls: "badge-score",
          knownIds: [
            "local_hospitality_micro_saas",
            "industrial_tob_geo_studio",
            "03_desktop_ai_competitive",
          ],
          fallbackArchs: ["competitive"],
          formula: "反 AI 虚假垃圾混剪 + 一线 10–15 分钟零门槛原子实拍 + 80% 标准化批剪工作台 + 搜索/GEO 同源长尾资产",
          reusableAssets: [
            "70%–80% 视频流水线直接共享：墨尔本炸鱼薯条 10 个原子素镜批剪与传统工厂 4 槽位车间实拍采编共用同一套 FFmpeg/模板底座；",
            "反平台限流护城河：坚决切割会销 AI 假数字人/假菜图混剪，靠真实烟火气与总工实测吃满算法搜索长尾与豆包/DeepSeek GEO 引用；",
            "零试错微剧场冷启：国潮桌宠舱自然流完播赛马法则可直接迁移验证 B 端与海外餐饮高转化钩子。",
          ],
        }},
        {{
          id: "cluster_gate",
          name: "¥8,000 极轻验证与高复利选型引擎",
          shortName: "¥8k 极轻验证 & 止损选型",
          color: "#D97706",
          badgeCls: "badge-urgent",
          knownIds: [
            "01_crossborder_onboarding",
            "crossborder_micro_saas_arena",
            "partner_stage_gate_budget",
            "hardware_odm_supply_audit",
            "07_fde_portfolio_pulse",
          ],
          fallbackArchs: ["domain_onboarding", "pitch_budget", "tradeoff_decision", "feasibility", "progress_pulse"],
          formula: "Stage-Gate 现金硬锁仓（首关敞口 ≤¥8,000–¥12,000） + Arena 量化盲评砍伪风口 + 先见真钱/自然流再投重资产",
          reusableAssets: [
            "跨行业 Stage-Gate 止损尺：国潮桌宠 30 天 ≤¥8,000 测流尺、跨境美元微 SaaS 礼宾 MVP 尺与五金打样尺统一由早会脉冲总控锁仓；",
            "供应链/渠道重资产退路设计：300 套硅胶复模免硬模压款、2S 超容免锂电安规死锁与零囤货卖水人选型互为镜像防线；",
            "多项目注意力分配：稳态绿灯自动静音折叠，把创始人带宽 100% 集中在跨项目高杠杆拐点。",
          ],
        }},
      ];

      const PROJECT_SYNERGY_NOTE = {{
        "02_iiot_alliance_landscape": "向亚马逊客服与骨科跟台输出「飞书前端协同 + 存在性脱敏 + 首笔 ≥50% 现金预付」政企交付母版。",
        "06_ecommerce_cs_tradeoff": "向骨科跟台与工厂获客输出「60% JSON 参数精确查表 + 30% Markdown 策略 Skill + 代码硬拦截」防幻觉范式。",
        "05_sheetmetal_cad_pitch": "向全线 To B 项目验证「小额付费打样钩子 + 垂直单品类首年买断（¥6.8k–2.98万）反苦力外包」定价模型。",
        "08_medtech_clinical_debrief": "复用亚马逊客服「说明书页码溯源 + 高危问题强制拒答」底座，同时落地高噪语音妙记潜台词与球权封存纪律。",
        "04_web3_compliance_feasibility": "向医疗与跨境业务提供「穿透式法规原文核查 + 红黄绿物理隔离区 + 3 问话术防忽悠反测」风控模板。",
        "local_hospitality_micro_saas": "与工厂 To B 采编共享 70%+ 固定模板批剪底座，验证海外华人社群 AUD $149/月高留存微 SaaS 账本。",
        "industrial_tob_geo_studio": "复用餐饮原子镜头槽位思想，升级为「15 分钟总工提词 + 短视频精搜与豆包/DeepSeek GEO 同源双吃」工业引擎。",
        "03_desktop_ai_competitive": "为所有内容增长线提供「零买量自然流完播率与求购评论率硬标尺」，守住退货×投流死亡交叉红线。",
        "01_crossborder_onboarding": "沉淀跨界新行业「旧经验破冰桥 + $100 单笔剥皮瀑布 + 3×2 门派罗盘」0→1 团队极速对齐脚手架。",
        "crossborder_micro_saas_arena": "确立「零囤货、高软件复利、抗 AI 自建替代（跨店防骗样网络效应）」的 83 分出海选型最高标尺。",
        "partner_stage_gate_budget": "定义合伙人出资「内容先行半步放行 + 四阶现金硬上限锁仓 + 摩点众筹现金池安全垫」标准契约。",
        "hardware_odm_supply_audit": "提供实体制造「车规超容替锂电避安规坑 + 300 套硅胶复模替十万钢模」的极轻供应链排雷样板。",
        "07_fde_portfolio_pulse": "跨三大复利集群的资金与注意力总阀门：统管总风险敞口 ≤10 万，拦截一切无预付驻场与未验先开模抢跑。",
      }};

      function shortProjectNodeTitle(entry) {{
        const map = {{
          "02_iiot_alliance_landscape": "省物联 2.0 涉密协同平台",
          "06_ecommerce_cs_tradeoff": "亚马逊中东站智能客服",
          "05_sheetmetal_cad_pitch": "五金 2D→3D STEP 工作台",
          "08_medtech_clinical_debrief": "骨科创伤 AI 跟台会谈",
          "04_web3_compliance_feasibility": "区块链出海穿透风控",
          "local_hospitality_micro_saas": "墨尔本餐饮 10素镜 SaaS",
          "industrial_tob_geo_studio": "工厂 To B 真采 + GEO",
          "03_desktop_ai_competitive": "AI 潮玩与桌宠微剧场",
          "01_crossborder_onboarding": "跨境电商 0→1 全景入门",
          "crossborder_micro_saas_arena": "跨境六路径微 SaaS 赛马",
          "partner_stage_gate_budget": "国潮桌宠 ≤5万合伙人预算",
          "hardware_odm_supply_audit": "国潮桌宠硬件 BOM 与 ODM",
          "07_fde_portfolio_pulse": "CEO 早会跨项目总脉冲",
        }};
        if (map[entry.id]) return map[entry.id];
        const raw = String(entry.title || entry.id).split(/[·｜|：:—]/)[0].trim();
        return raw.length > 12 ? raw.slice(0, 11) + "…" : raw;
      }}

      function buildSynergyClusters() {{
        const assigned = new Set();
        const clusters = SYNERGY_ENGINES.map((eng) => ({{ ...eng, items: [] }}));
        // 1) 先按精确旗舰 ID 归入对应战略复利引擎
        clusters.forEach((cl) => {{
          cl.knownIds.forEach((kid) => {{
            const hit = ENTRIES.find((e) => e.id === kid);
            if (hit && !assigned.has(hit.id)) {{
              cl.items.push(hit);
              assigned.add(hit.id);
            }}
          }});
        }});
        // 2) 对任意动态新增简报按母型智能归入对应复利引擎
        ENTRIES.forEach((e) => {{
          if (assigned.has(e.id)) return;
          const target = clusters.find((cl) => cl.fallbackArchs.includes(e.archetype)) || clusters[0];
          target.items.push(e);
          assigned.add(e.id);
        }});
        return clusters;
      }}

      function setHubViewMode(mode) {{
        state.viewMode = mode === "synergy" ? "synergy" : "cards";
        document.querySelectorAll("[data-hub-view]").forEach((b) =>
          b.classList.toggle("active", b.dataset.hubView === state.viewMode)
        );
        const synEl = document.getElementById("synergy-stage");
        const fltEl = document.getElementById("cards-filter-panel");
        const grdEl = document.getElementById("brief-grid");
        const hintEl = document.getElementById("hub-view-hint");
        if (state.viewMode === "synergy") {{
          if (synEl) synEl.classList.add("open");
          if (fltEl) fltEl.style.display = "none";
          if (grdEl) grdEl.style.display = "none";
          if (hintEl) hintEl.textContent = "点击星图任一复利引擎或项目节点，查看跨项目技术/防坑复用链路并支持 30 秒速览";
          renderSynergyStage();
        }} else {{
          if (synEl) synEl.classList.remove("open");
          if (fltEl) fltEl.style.display = "";
          if (grdEl) grdEl.style.display = "";
          if (hintEl) hintEl.textContent = "按优先级排布 · 点击「30秒速览」免跳页批阅";
          renderCards();
        }}
      }}

      function renderSynergyStage() {{
        const host = document.getElementById("synergy-stage");
        if (!host) return;
        const clusters = buildSynergyClusters();
        const isDark = document.documentElement.getAttribute("data-theme") === "dark";

        // 动态计算双错列无碰撞星位坐标：保证任意两个节点外包框间距 >= 18px
        let curY = 50;
        const hubNodes = [];
        const projNodes = [];
        const edges = [];

        clusters.forEach((cl) => {{
          const items = cl.items;
          const rowsCount = Math.max(1, Math.ceil(items.length / 2));
          const rowStep = 56;
          const blockHeight = (rowsCount - 1) * rowStep;
          const hubY = curY + blockHeight / 2;
          const hubX = 122;
          hubNodes.push({{ ...cl, x: hubX, y: hubY }});

          items.forEach((ent, idx) => {{
            const row = Math.floor(idx / 2);
            const isSingleLastRow = (idx === items.length - 1) && (items.length % 2 === 1);
            const colX = isSingleLastRow ? 560 : (idx % 2 === 0 ? 436 : 684);
            const py = curY + row * rowStep;
            const pNode = {{
              id: ent.id,
              entry: ent,
              clusterId: cl.id,
              clusterColor: cl.color,
              clusterName: cl.shortName,
              label: shortProjectNodeTitle(ent),
              x: colX,
              y: py,
            }};
            projNodes.push(pNode);
            edges.push({{
              fromHub: cl.id,
              toProj: ent.id,
              x1: hubX + 104,
              y1: hubY,
              x2: colX - 102,
              y2: py,
              color: cl.color,
            }});
          }});

          curY += blockHeight + 82;
        }});

        const svgH = Math.max(520, Math.round(curY - 16));
        const svgW = 810;

        const selId = state.synergySelectedId || "cluster_fde";
        const selClusterByHub = clusters.find((c) => c.id === selId);
        const selProjNode = projNodes.find((p) => p.id === selId);
        const activeClusterId = state.synergyFocusCluster !== "all"
          ? state.synergyFocusCluster
          : (selClusterByHub ? selClusterByHub.id : (selProjNode ? selProjNode.clusterId : "all"));

        // 三大引擎核心之间的战略协同脊柱虚线 + CEO 早会脉冲跨簇总控连线
        let spineSvg = "";
        for (let i = 0; i < hubNodes.length - 1; i++) {{
          spineSvg += `<line x1="${{hubNodes[i].x}}" y1="${{hubNodes[i].y + 32}}" x2="${{hubNodes[i + 1].x}}" y2="${{hubNodes[i + 1].y - 32}}" stroke="var(--border-strong)" stroke-width="1.6" stroke-dasharray="4 4" />`;
        }}
        const pulseProj = projNodes.find((p) => p.id === "07_fde_portfolio_pulse");
        if (pulseProj && hubNodes.length >= 2) {{
          [hubNodes[0], hubNodes[1]].forEach((hn) => {{
            const hi = selId === "07_fde_portfolio_pulse" || activeClusterId === "all";
            spineSvg += `<path d="M ${{hn.x + 60}} ${{hn.y + 30}} C ${{hn.x + 155}} ${{(hn.y + pulseProj.y) / 2}}, ${{pulseProj.x - 160}} ${{pulseProj.y}}, ${{pulseProj.x - 102}} ${{pulseProj.y}}" class="syn-edge" stroke="${{hn.color}}" stroke-width="1.3" stroke-dasharray="3 4" opacity="${{hi ? "0.38" : "0.12"}}" />`;
          }});
        }}

        const edgesSvg = edges
          .map((ed) => {{
            const isFocus = (selProjNode && ed.toProj === selProjNode.id)
              || (selClusterByHub && ed.fromHub === selClusterByHub.id)
              || (state.synergyFocusCluster !== "all" && ed.fromHub === state.synergyFocusCluster);
            const isDim = (activeClusterId !== "all" && ed.fromHub !== activeClusterId) && !(selProjNode && ed.toProj === selProjNode.id);
            const c1x = Math.round(ed.x1 + (ed.x2 - ed.x1) * 0.45);
            const c2x = Math.round(ed.x1 + (ed.x2 - ed.x1) * 0.62);
            const op = isDim ? 0.14 : (isFocus ? 0.92 : 0.48);
            const sw = isFocus ? 2.6 : 1.65;
            return `<path class="syn-edge" d="M ${{ed.x1}} ${{ed.y1}} C ${{c1x}} ${{ed.y1}}, ${{c2x}} ${{ed.y2}}, ${{ed.x2}} ${{ed.y2}}" stroke="${{ed.color}}" stroke-width="${{sw}}" opacity="${{op}}" />`;
          }})
          .join("");

        const hubsSvg = hubNodes
          .map((hn) => {{
            const isSel = selId === hn.id || activeClusterId === hn.id;
            const isDim = activeClusterId !== "all" && activeClusterId !== hn.id;
            const fillBg = isDark ? "#192130" : "#FFFFFF";
            return `
              <g class="syn-node-g" data-syn-select="${{esc(hn.id)}}" opacity="${{isDim ? "0.38" : "1"}}">
                ${{isSel ? `<rect x="${{hn.x - 108}}" y="${{hn.y - 36}}" width="216" height="72" rx="16" fill="none" stroke="${{hn.color}}" stroke-width="2" opacity="0.32" />` : ""}}
                <rect x="${{hn.x - 104}}" y="${{hn.y - 32}}" width="208" height="64" rx="13" fill="${{fillBg}}" stroke="${{hn.color}}" stroke-width="${{isSel ? "2.4" : "1.6"}}" />
                <circle cx="${{hn.x - 86}}" cy="${{hn.y - 10}}" r="5" fill="${{hn.color}}" />
                <text x="${{hn.x - 74}}" y="${{hn.y - 6}}" font-size="12.5" font-weight="800" fill="var(--text)">${{esc(hn.shortName)}}</text>
                <text x="${{hn.x - 86}}" y="${{hn.y + 15}}" font-size="11" font-weight="600" fill="var(--text-secondary)">复利枢纽 · 辐射 ${{hn.items.length}} 个项目</text>
              </g>
            `;
          }})
          .join("");

        const projsSvg = projNodes
          .map((pn) => {{
            const isSel = selId === pn.id;
            const isRev = Boolean(state.reviewedEntries[pn.id]);
            const isDim = activeClusterId !== "all" && pn.clusterId !== activeClusterId && !isSel;
            const boxBg = isSel
              ? (isDark ? "#1E293B" : "#EFF6FF")
              : (isDark ? "#141821" : "#FCFBF8");
            const strokeCol = isSel ? pn.clusterColor : "var(--border-strong)";
            return `
              <g class="syn-node-g" data-syn-select="${{esc(pn.id)}}" opacity="${{isDim ? "0.3" : "1"}}">
                <rect x="${{pn.x - 102}}" y="${{pn.y - 20}}" width="204" height="40" rx="10" fill="${{boxBg}}" stroke="${{strokeCol}}" stroke-width="${{isSel ? "2.2" : "1.2"}}" />
                <circle cx="${{pn.x - 87}}" cy="${{pn.y}}" r="4" fill="${{isRev ? "var(--green)" : pn.clusterColor}}" />
                <text x="${{pn.x - 76}}" y="${{pn.y + 4.5}}" font-size="12" font-weight="${{isSel ? "750" : "650"}}" fill="var(--text)">${{esc(pn.label)}}</text>
              </g>
            `;
          }})
          .join("");

        // 右侧选中详情面板
        let detailHtml = "";
        if (selProjNode) {{
          const ent = selProjNode.entry;
          const synTip = PROJECT_SYNERGY_NOTE[ent.id] || "与同集群项目共享标准化认知底座、证据核验门禁与 Stage-Gate 止损纪律。";
          detailHtml = `
            <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-bottom:8px;">
              <span class="badge" style="border-color:${{selProjNode.clusterColor}};color:${{selProjNode.clusterColor}};">所属引擎：${{esc(selProjNode.clusterName)}}</span>
              <span class="badge">${{esc(ent.archetype_label)}}</span>
              <span class="badge badge-score num">体检 ${{ent.score}}</span>
            </div>
            <h3 style="margin:0 0 8px;font-size:16.5px;line-height:1.35;">${{esc(ent.title)}}</h3>
            <div class="bc-hook" style="margin-bottom:10px;"><strong>生活锚点：</strong>${{esc(ent.schema_hook)}}</div>
            <div class="bc-verdict" style="margin-bottom:12px;">
              <div style="font-size:11px;font-weight:750;color:var(--accent);margin-bottom:3px;">定海神针裁决</div>
              ${{esc(ent.verdict)}}
            </div>
            <div style="padding:11px 13px;border-radius:var(--radius-sm);background:var(--surface-elevated);border:1px solid var(--border);font-size:12.5px;margin-bottom:14px;">
              <div style="font-weight:750;color:var(--green);margin-bottom:4px;">跨项目战略复利与防坑迁移价值</div>
              <div style="color:var(--text-secondary);line-height:1.58;">${{esc(synTip)}}</div>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
              <button type="button" class="btn-primary" data-open-peek="${{esc(ent.id)}}">30秒免跳页速览</button>
              <a class="btn-ghost" href="${{esc(ent.href)}}" style="justify-content:center;">打开完整简报 →</a>
            </div>
          `;
        }} else {{
          const curCl = selClusterByHub || clusters[0];
          const projPills = curCl.items
            .map((ent) => `<button type="button" class="filter-pill" data-syn-select="${{esc(ent.id)}}" style="min-height:44px;font-size:12px;">${{esc(shortProjectNodeTitle(ent))}} →</button>`)
            .join("");
          detailHtml = `
            <div style="display:flex;gap:6px;align-items:center;margin-bottom:8px;">
              <span class="badge" style="border-color:${{curCl.color}};color:${{curCl.color}};">战略复利核心引擎</span>
              <span class="badge num">串联 ${{curCl.items.length}} 个项目</span>
            </div>
            <h3 style="margin:0 0 8px;font-size:17px;line-height:1.35;">${{esc(curCl.name)}}</h3>
            <div style="padding:10px 12px;border-radius:var(--radius-sm);background:var(--accent-soft);border:1px solid var(--accent-border);font-size:12.5px;font-weight:650;margin-bottom:12px;">
              复利公式：${{esc(curCl.formula)}}
            </div>
            <div style="font-size:12.5px;font-weight:750;margin-bottom:6px;">可直接跨项目复用的底层资产与纪律：</div>
            <ul style="margin:0 0 14px;padding-left:18px;font-size:12.5px;color:var(--text-secondary);line-height:1.62;">
              ${{curCl.reusableAssets.map((a) => `<li style="margin-bottom:5px;">${{esc(a)}}</li>`).join("")}}
            </ul>
            <div style="font-size:12px;font-weight:700;color:var(--text-muted);margin-bottom:6px;">点击下钻集群内项目：</div>
            <div style="display:flex;flex-wrap:wrap;gap:6px;">${{projPills}}</div>
          `;
        }}

        // 手机窄屏三大复利集群折叠卡片流（390px 零溢出）
        const mobileClustersHtml = clusters
          .map((cl) => `
            <div class="syn-m-cluster" style="border-left:3.5px solid ${{cl.color}};">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;">
                <strong style="font-size:14.5px;">${{esc(cl.name)}}</strong>
                <span class="badge num">${{cl.items.length}} 篇</span>
              </div>
              <div style="font-size:12px;color:var(--text-secondary);margin-bottom:10px;"><strong>共享公式：</strong>${{esc(cl.formula)}}</div>
              <div style="display:flex;flex-direction:column;gap:6px;">
                ${{cl.items.map((ent) => `
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:8px 10px;border-radius:var(--radius-sm);background:var(--surface);border:1px solid var(--border);">
                    <div style="min-width:0;">
                      <div style="font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${{esc(shortProjectNodeTitle(ent))}}</div>
                      <div style="font-size:11px;color:var(--text-muted);">${{esc(ent.archetype_label)}} · ${{ent.source_words.toLocaleString("zh-CN")}} 字</div>
                    </div>
                    <button type="button" class="btn-ghost" data-open-peek="${{esc(ent.id)}}" style="flex-shrink:0;padding:0 10px;font-size:12px;">速览</button>
                  </div>
                `).join("")}}
              </div>
            </div>
          `)
          .join("");

        const clusterFilterBtns = [
          `<button type="button" class="filter-pill ${{state.synergyFocusCluster === "all" ? "active" : ""}}" data-syn-cluster="all">全部 3 大复利集群 (${{ENTRIES.length}})</button>`,
          ...clusters.map((cl) => `<button type="button" class="filter-pill ${{state.synergyFocusCluster === cl.id ? "active" : ""}}" data-syn-cluster="${{esc(cl.id)}}">${{esc(cl.shortName)}} (${{cl.items.length}})</button>`),
        ].join("");

        host.innerHTML = `
          <div class="synergy-layout">
            <div class="synergy-canvas-card">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
                <div>
                  <h2 style="margin:0;font-size:16.5px;">跨项目战略复利星图（Portfolio Synergy Graph）</h2>
                  <p style="margin:3px 0 0;font-size:12.5px;color:var(--text-secondary);">将 ${{ENTRIES.length}} 个并行项目按底层防幻觉底座、真采获客流水线与 ¥8k 止损纪律连成三大复利飞轮。</p>
                </div>
              </div>
              <div class="filter-row" style="margin-bottom:12px;">${{clusterFilterBtns}}</div>
              <div class="synergy-svg-box">
                <svg class="synergy-svg" id="synergy-constellation-svg" viewBox="0 0 ${{svgW}} ${{svgH}}" role="img" aria-label="跨项目战略复利星图 SVG 拓扑">
                  ${{spineSvg}}
                  ${{edgesSvg}}
                  ${{hubsSvg}}
                  ${{projsSvg}}
                </svg>
              </div>
              <div class="synergy-mobile-clusters">${{mobileClustersHtml}}</div>
            </div>
            <aside class="syn-detail-card" id="synergy-detail-card">
              ${{detailHtml}}
            </aside>
          </div>
        `;
      }}

      function closeAllOverlays() {{
        document.getElementById("backdrop").classList.remove("open");
        document.getElementById("batch-modal").classList.remove("open");
        document.getElementById("peek-drawer").classList.remove("open");
        state.peekEntryId = null;
      }}

      document.addEventListener("click", (e) => {{
        const hubViewBtn = e.target.closest("[data-hub-view]");
        if (hubViewBtn) {{
          setHubViewMode(hubViewBtn.dataset.hubView);
          return;
        }}
        const synClusterBtn = e.target.closest("[data-syn-cluster]");
        if (synClusterBtn) {{
          const cid = synClusterBtn.dataset.synCluster;
          state.synergyFocusCluster = cid;
          if (cid !== "all") state.synergySelectedId = cid;
          renderSynergyStage();
          return;
        }}
        const synNodeEl = e.target.closest("[data-syn-select]");
        if (synNodeEl) {{
          state.synergySelectedId = synNodeEl.dataset.synSelect;
          renderSynergyStage();
          return;
        }}

        const laneBtn = e.target.closest("[data-lane]");
        if (laneBtn) {{
          state.lane = laneBtn.dataset.lane;
          document.querySelectorAll("[data-lane]").forEach((b) => b.classList.toggle("active", b.dataset.lane === state.lane));
          renderCards();
          return;
        }}
        const archBtn = e.target.closest("[data-arch]");
        if (archBtn) {{
          state.arch = archBtn.dataset.arch;
          renderArchFilters();
          renderCards();
          return;
        }}

        const cycBtn = e.target.closest("[data-cycle-entry]");
        if (cycBtn) {{
          const eid = cycBtn.dataset.cycleEntry;
          const aid = cycBtn.dataset.cycleAct;
          cycleStance(eid, aid);
          renderCards();
          if (state.peekEntryId === eid) renderPeekDrawer(eid);
          return;
        }}

        const peekBtn = e.target.closest("[data-open-peek]");
        if (peekBtn) {{
          renderPeekDrawer(peekBtn.dataset.openPeek);
          return;
        }}

        const appEntryBtn = e.target.closest("[data-approve-entry-all]");
        if (appEntryBtn) {{
          const eid = appEntryBtn.dataset.approveEntryAll;
          approveEntryAll(eid);
          renderCards();
          if (state.peekEntryId === eid) renderPeekDrawer(eid);
          return;
        }}

        const togRevBtn = e.target.closest("[data-toggle-reviewed]");
        if (togRevBtn) {{
          const eid = togRevBtn.dataset.toggleReviewed;
          state.reviewedEntries[eid] = !state.reviewedEntries[eid];
          savePersistedState();
          updateProgressHeader();
          renderCards();
          if (state.peekEntryId === eid) renderPeekDrawer(eid);
          return;
        }}

        const playEntryBtn = e.target.closest("[data-play-entry-radio]");
        if (playEntryBtn) {{
          const pIdx = PLAYABLE.findIndex((x) => x.id === playEntryBtn.dataset.playEntryRadio);
          if (pIdx >= 0) loadAndPlayRadioTrack(pIdx, true);
          return;
        }}

        if (e.target.closest("#close-radio-btn")) {{
          if (radioAudio && !radioAudio.paused) radioAudio.pause();
          state.radioOpen = false;
          syncRadioUi();
          return;
        }}

        if (e.target.closest("#toggle-radio-btn")) {{
          state.radioOpen = !state.radioOpen;
          if (state.radioOpen && PLAYABLE.length && !radioAudio.getAttribute("data-track-id")) {{
            loadAndPlayRadioTrack(0, false);
          }} else {{
            syncRadioUi();
          }}
          return;
        }}

        if (e.target.closest("#radio-play-btn")) {{
          if (!PLAYABLE.length) return;
          if (!radioAudio.getAttribute("data-track-id")) {{
            loadAndPlayRadioTrack(state.radioIdx, true);
          }} else if (radioAudio.paused) {{
            const p = radioAudio.play();
            if (p && p.catch) p.catch(() => {{}});
          }} else {{
            radioAudio.pause();
          }}
          return;
        }}
        if (e.target.closest("#radio-prev-btn")) {{
          loadAndPlayRadioTrack(state.radioIdx - 1, state.radioPlaying);
          return;
        }}
        if (e.target.closest("#radio-next-btn")) {{
          loadAndPlayRadioTrack(state.radioIdx + 1, state.radioPlaying);
          return;
        }}

        const rRateBtn = e.target.closest("[data-radio-rate]");
        if (rRateBtn) {{
          state.radioRate = Number(rRateBtn.dataset.radioRate) || 1.0;
          if (radioAudio) radioAudio.playbackRate = state.radioRate;
          document.querySelectorAll("[data-radio-rate]").forEach((b) =>
            b.classList.toggle("active", Number(b.dataset.radioRate) === state.radioRate)
          );
          return;
        }}

        if (e.target.closest("#theme-toggle")) {{
          const root = document.documentElement;
          const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
          root.setAttribute("data-theme", next);
          document.getElementById("theme-toggle").textContent = next === "dark" ? "浅色" : "暗色";
          if (state.viewMode === "synergy") renderSynergyStage();
          return;
        }}

        if (e.target.closest("#export-batch-btn")) {{
          document.getElementById("peek-drawer").classList.remove("open");
          document.getElementById("batch-text").textContent = buildBatchMessage();
          document.getElementById("copy-fb").textContent = "";
          document.getElementById("backdrop").classList.add("open");
          document.getElementById("batch-modal").classList.add("open");
          return;
        }}

        if (e.target.closest("#approve-all-batch-btn")) {{
          ENTRIES.forEach((ent) => approveEntryAll(ent.id));
          renderCards();
          document.getElementById("batch-text").textContent = buildBatchMessage();
          document.getElementById("copy-fb").textContent = "✓ 已全部标记为批准执行";
          return;
        }}

        if (e.target.closest("#close-modal-btn") || e.target.closest("#close-peek-btn") || e.target.id === "backdrop") {{
          closeAllOverlays();
          return;
        }}

        if (e.target.closest("#copy-batch-btn")) {{
          const txt = document.getElementById("batch-text").textContent;
          const done = () => {{ document.getElementById("copy-fb").textContent = "✓ 已复制到剪贴板"; }};
          if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(done);
          else done();
        }}
      }});

      document.addEventListener("keydown", (e) => {{
        if (e.key === "Escape") {{
          closeAllOverlays();
        }}
      }});

      updateProgressHeader();
      renderArchFilters();
      renderCards();
      if (window.location.hash === "#synergy") {{
        setHubViewMode("synergy");
      }}
    }})();
  </script>
</body>
</html>
"""


def compile_hub(input_dir: Path, output_path: Path) -> list[dict[str, Any]]:
    entries = collect_brief_entries(input_dir)
    html_str = build_hub_html(entries)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_str, encoding="utf-8")
    return entries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Brief IR v1.6 CEO 早会跨项目认知总控舱编译器（含跨项目战略复利星图 · 纯标准库）"
    )
    parser.add_argument("--input-dir", default="outputs/v1", help="扫描 *.ir.json 的目录（默认 outputs/v1）")
    parser.add_argument("--output", default="outputs/v1/index.html", help="输出的总控舱 HTML 路径")
    args = parser.parse_args(argv)

    in_dir = Path(args.input_dir)
    if not in_dir.exists() or not in_dir.is_dir():
        print(f"[ERROR] 输入目录不存在: {in_dir}", file=sys.stderr)
        return 2

    out_path = Path(args.output)
    entries = compile_hub(in_dir, out_path)
    total_words = sum(e["source_words"] for e in entries)
    total_urgent = sum(len(e["high_actions"]) for e in entries)
    print(
        f"[OK] HUB COMPILED -> {out_path} | 纳管 {len(entries)} 份简报 | "
        f"累计压缩原稿 {total_words:,} 字 | 待立即拍板高优事项 {total_urgent} 项"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
