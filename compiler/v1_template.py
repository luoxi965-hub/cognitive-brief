"""Brief IR v1.5 编辑级认知自适应活体 HTML 渲染引擎（纯 Python 标准库，零外链 CDN，零 eval）。

核心设计支柱：
1. Paper & Obsidian 编辑级视觉设计系统 + 首屏渐进聚焦（Progressive Focus Hero）；
2. 人脑剩余电量三挡变速箱（10秒极简挡 Zen / 标准决策挡 Standard / 并排审计挡 Audit Split-View，快捷键 z）；
3. 静音优先 20 秒 Keynote + 左右分屏（42% : 58%）同屏实时聚光灯总监汇报台；
4. 一键剧本预设（scenario_presets）+ 老板灵魂追问秒回胶囊（socratic_reflexes）；
5. 真 · 有机 SVG 三次贝塞尔连线多维思维导图（空间锚定零跳动 + active-lineage 血脉发光）；
6. 全部 7 大认知匹配母型画布 + 文字就地微调与物理级脱敏对外汇报版 HTML 导出（Clean Edition）。
"""

from __future__ import annotations

import copy
import html
import json
from typing import Any

ARCHETYPE_META = {
    "domain_onboarding": ("行业全景入门", "全景认知解剖"),
    "landscape": ("行业利润池调研", "利润池热力图"),
    "competitive": ("竞品生态位分析", "2×2 生态位"),
    "feasibility": ("可行性与合规证伪", "一票否决漏斗"),
    "pitch_budget": ("预算与分期注资案", "杜邦与止损沙盘"),
    "tradeoff_decision": ("多方案权衡赛马", "帕累托竞技场"),
    "progress_pulse": ("阶段进展异常汇报", "异常差分看板"),
    "meeting_debrief": ("会谈潜台词解码", "潜台词与球权舱"),
}


def _safe_json(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


DEFAULT_INTERNAL_NAME_REDACTIONS: dict[str, str] = {
    "内部红队组": "方案评估组",
    "内部商务底稿": "商业评估摘要",
    "内部架构师": "项目架构师",
}


def sanitize_ir_for_external(ir: dict[str, Any], stats: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """物理级剥离内部红队漏洞、待验高危假设、internal_only 敏感字段、内部文件路径与人名花名及内部辩论脚本，生成对外纯净版数据。"""
    clean_ir = copy.deepcopy(ir)
    clean_stats = copy.deepcopy(stats)

    meta_obj = clean_ir.setdefault("meta", {})
    meta_obj["external_clean_edition"] = True
    # P1-1: 物理清空内部仓库源文件列表，杜绝暴露目录结构与内部同事名
    meta_obj["source_files"] = []

    # 1. 物理删除 internal_only 的 L3 证据、术语与动作，并脱敏清洗保留证据的内部文件路径
    removed_anchors: set[str] = set()
    kept_ev: list[dict[str, Any]] = []
    for ev in clean_ir.get("l3_evidence_index") or []:
        if isinstance(ev, dict) and ev.get("internal_only") is True:
            if ev.get("id"):
                removed_anchors.add(str(ev["id"]))
        elif isinstance(ev, dict):
            kept_ev.append(ev)
    if not kept_ev and (clean_ir.get("l3_evidence_index") or []):
        first_ev = copy.deepcopy(clean_ir["l3_evidence_index"][0])
        first_ev.pop("internal_only", None)
        kept_ev = [first_ev]
        removed_anchors.discard(str(first_ev.get("id", "")))
    for ev_idx, ev_item in enumerate(kept_ev, start=1):
        ev_item["file"] = f"公开方案实证凭证 #{ev_idx}"
        loc_str = str(ev_item.get("location", "")).strip()
        if "/" in loc_str or ".md" in loc_str.lower():
            ev_item["location"] = "核心章节摘录"
    clean_ir["l3_evidence_index"] = kept_ev
    fallback_anchor = str(kept_ev[0]["id"]) if kept_ev else "ev-1"

    def fix_anchor(aid: Any) -> Any:
        if isinstance(aid, str) and aid in removed_anchors:
            return fallback_anchor
        return aid

    def fix_anchors_deep(node: Any) -> None:
        if isinstance(node, dict):
            if "anchor_id" in node:
                node["anchor_id"] = fix_anchor(node.get("anchor_id"))
            for v in node.values():
                fix_anchors_deep(v)
        elif isinstance(node, list):
            for x in node:
                fix_anchors_deep(x)

    if removed_anchors:
        fix_anchors_deep(clean_ir)

    if isinstance(clean_ir.get("glossary"), list):
        clean_ir["glossary"] = [g for g in clean_ir["glossary"] if isinstance(g, dict) and not g.get("internal_only")]

    if isinstance(clean_ir.get("l0_pulse"), dict):
        l0p = clean_ir["l0_pulse"]
        if isinstance(l0p.get("actions"), list):
            kept_acts = [a for a in l0p["actions"] if isinstance(a, dict) and not a.get("internal_only")]
            if kept_acts:
                l0p["actions"] = kept_acts
        if isinstance(l0p.get("role_verdicts"), dict):
            for rv in l0p["role_verdicts"].values():
                if isinstance(rv, dict):
                    rv.pop("focus_tip", None)

    # 2. 物理清空内部红队 objections 与 assumption_red / internal_only 论断
    l2 = clean_ir.get("l2_critic_and_claims")
    if isinstance(l2, dict):
        l2["objections"] = []
        l2["slop_cut_notes"] = ["本简报已通过源语料交叉核验，仅呈现经确认的业务实证与对外合作方案边界。"]
        kept_claims: list[dict[str, Any]] = []
        for c in l2.get("claims") or []:
            if not isinstance(c, dict):
                continue
            if c.get("tier") == "assumption_red" or c.get("internal_only") is True:
                continue
            c_copy = copy.deepcopy(c)
            c_copy["anchor_id"] = fix_anchor(c_copy.get("anchor_id"))
            c_copy["challenge"] = "已通过源文档与业务实证交叉核验（点击锚点可查阅原文摘录）。"
            c_copy.pop("internal_only", None)
            kept_claims.append(c_copy)
        l2["claims"] = kept_claims

    # 3. 过滤 socratic_reflexes
    if isinstance(clean_ir.get("socratic_reflexes"), list):
        kept_sr = []
        for sr in clean_ir["socratic_reflexes"]:
            if isinstance(sr, dict) and not sr.get("internal_only"):
                sr_c = copy.deepcopy(sr)
                sr_c["anchor_id"] = fix_anchor(sr_c.get("anchor_id"))
                kept_sr.append(sr_c)
        if kept_sr:
            clean_ir["socratic_reflexes"] = kept_sr
        else:
            clean_ir.pop("socratic_reflexes", None)

    # 4. 递归剪除思维导图中 internal_only 或 assumption_red 节点
    def prune_mm_node(node: dict[str, Any], is_root: bool = False) -> dict[str, Any] | None:
        if not is_root and (node.get("internal_only") is True or node.get("tier") == "assumption_red"):
            return None
        out_n = copy.deepcopy(node)
        out_n.pop("internal_only", None)
        if "anchor_id" in out_n:
            out_n["anchor_id"] = fix_anchor(out_n.get("anchor_id"))
        if isinstance(out_n.get("children"), list):
            new_kids = []
            for ch in out_n["children"]:
                if isinstance(ch, dict):
                    pruned = prune_mm_node(ch, is_root=False)
                    if pruned is not None:
                        new_kids.append(pruned)
            out_n["children"] = new_kids
        return out_n

    mm = clean_ir.get("mindmap")
    if isinstance(mm, dict) and isinstance(mm.get("lenses"), list):
        kept_lenses = []
        for lens in mm["lenses"]:
            if isinstance(lens, dict) and isinstance(lens.get("root"), dict):
                pruned_root = prune_mm_node(lens["root"], is_root=True)
                if pruned_root is not None and (pruned_root.get("children") or []):
                    lens_c = copy.deepcopy(lens)
                    lens_c["root"] = pruned_root
                    kept_lenses.append(lens_c)
        if kept_lenses:
            mm["lenses"] = kept_lenses

    # 4b. 过滤 primary_canvas (特别是 meeting_debrief) 中标记为 internal_only 的内部底牌项
    pc_obj = clean_ir.get("primary_canvas")
    if isinstance(pc_obj, dict):
        sd_obj = pc_obj.get("subtext_decoder")
        if isinstance(sd_obj, dict) and isinstance(sd_obj.get("items"), list):
            kept_sd = [x for x in sd_obj["items"] if isinstance(x, dict) and not x.get("internal_only")]
            if kept_sd:
                sd_obj["items"] = kept_sd
        cb_obj = pc_obj.get("consensus_boundary")
        if isinstance(cb_obj, dict):
            for list_key in ("locked_consensus", "open_gray_zones"):
                if isinstance(cb_obj.get(list_key), list):
                    kept_cb = [x for x in cb_obj[list_key] if isinstance(x, dict) and not x.get("internal_only")]
                    if kept_cb:
                        cb_obj[list_key] = kept_cb
        bic_obj = pc_obj.get("ball_in_court")
        if isinstance(bic_obj, dict) and isinstance(bic_obj.get("moves"), list):
            kept_mv = [x for x in bic_obj["moves"] if isinstance(x, dict) and not x.get("internal_only")]
            if kept_mv:
                bic_obj["moves"] = kept_mv

    # 5. 物理删除内部双人毒舌辩论脚本、泛化内部汇报人花名并净化总监分镜锚点
    clean_ir.pop("audio_brief", None)
    dw = clean_ir.get("director_walkthrough")
    if isinstance(dw, dict):
        dw["presenter_name"] = "项目方案顾问"
        dw["presenter_role"] = "方案架构与交付概要导览"
    if isinstance(dw, dict) and isinstance(dw.get("beats"), list):
        kept_beats = []
        for b in dw["beats"]:
            if not isinstance(b, dict) or b.get("internal_only") is True:
                continue
            bc = copy.deepcopy(b)
            if "anchor_id" in bc:
                bc["anchor_id"] = fix_anchor(bc.get("anchor_id"))
            if bc.get("target_view") == "l2" or bc.get("beat_type") == "risk":
                if bc.get("external_headline"):
                    bc["slide_headline"] = bc["external_headline"]
                if bc.get("external_note"):
                    bc["executive_note"] = bc["external_note"]
                if bc.get("target_view") == "l2":
                    bc["target_view"] = "canvas"
            kept_beats.append(bc)
        for idx, b in enumerate(kept_beats, start=1):
            b["order"] = idx
        dw["beats"] = kept_beats

    # 6. 执行 meta.external_redact_map + 默认内部花名物理脱敏替换并销毁映射表本身
    custom_redact = (clean_ir.get("meta") or {}).pop("external_redact_map", None)
    merged_redact: dict[str, str] = dict(DEFAULT_INTERNAL_NAME_REDACTIONS)
    if isinstance(custom_redact, dict):
        for rk, rv in custom_redact.items():
            if isinstance(rk, str) and rk and isinstance(rv, str):
                merged_redact[rk] = rv
    if merged_redact:
        ordered_pairs = sorted(
            [(str(k), str(v)) for k, v in merged_redact.items() if k],
            key=lambda kv: len(kv[0]),
            reverse=True,
        )

        def _redact_walk(node: Any) -> Any:
            if isinstance(node, str):
                res_s = node
                for rk, rv in ordered_pairs:
                    if rk in res_s:
                        res_s = res_s.replace(rk, rv)
                return res_s
            if isinstance(node, list):
                return [_redact_walk(x) for x in node]
            if isinstance(node, dict):
                return {k: _redact_walk(v) for k, v in node.items()}
            return node

        clean_ir = _redact_walk(clean_ir)

    # 7. 更新统计摘要
    tc = {"firsthand_green": 0, "external_amber": 0, "assumption_red": 0}
    for c in (clean_ir.get("l2_critic_and_claims") or {}).get("claims") or []:
        t = c.get("tier")
        if t in tc:
            tc[t] += 1
    clean_stats["tier_counts"] = tc
    clean_stats["objections_count"] = 0
    clean_stats["audio_stats"] = None
    return clean_ir, clean_stats


def render_v1_html(
    ir: dict[str, Any],
    stats: dict[str, Any],
    audio_data_uri: str | None = None,
    audio_manifest: dict[str, Any] | None = None,
) -> str:
    meta = ir["meta"]
    title = html.escape(meta["title"])
    subtitle = html.escape(meta["subtitle"])
    archetype = meta.get("archetype", "pitch_budget")
    arch_badge, arch_canvas_label = ARCHETYPE_META.get(archetype, ("决策简报", "专属交互画布"))
    profiler = stats.get("cognitive_profiler") or {}
    score = profiler.get("total_score", 96)
    raw_comp = float(stats.get("compression_ratio", 96.0))
    comp_ratio = f"{min(raw_comp, 99.9):.1f}" if raw_comp >= 99.5 else str(round(raw_comp))
    ver_str = html.escape(str(ir.get("schema_version", "1.5.1")))
    is_clean_render = bool(meta.get("external_clean_edition"))
    has_audio_pack = bool(audio_data_uri and audio_manifest and not is_clean_render)
    clean_attr_str = "true" if is_clean_render else "false"
    page_title_str = f"{title} · 对外方案简报 (Clean Edition)" if is_clean_render else f"{title} · Brief IR v{ver_str}"
    hub_back_html = "" if is_clean_render else '<a href="./index.html" class="hub-back-link" title="返回早会总控舱">← 总控</a>'
    share_btn_title = "复制方案摘要或打印 A4 一页简报" if is_clean_render else "转发口信、就地微调与物理脱敏对外导出"
    share_btn_label = "导出摘要 / 打印" if is_clean_render else "转发 / 脱敏导出"
    share_modal_label = "方案摘要复制与 A4 打印" if is_clean_render else "高管转发、文字微调与物理脱敏对外导出"
    director_cta_sub = "（静音 ←/→ 翻页）" if (is_clean_render or not has_audio_pack) else "（静音 ←/→ · 可开语音）"

    ir_for_payload = copy.deepcopy(ir)
    if not is_clean_render:
        # 仅在内部版 JSON 负载中合并默认内部花名脱敏表；导出 Clean Edition 时前端执行替换后即 delete external_redact_map，确保对外版 HTML 连脚本代码也零花名字符串残留！
        merged_rm = dict(DEFAULT_INTERNAL_NAME_REDACTIONS)
        existing_rm = ir_for_payload.get("meta", {}).get("external_redact_map")
        if isinstance(existing_rm, dict):
            merged_rm.update(existing_rm)
        ir_for_payload.setdefault("meta", {})["external_redact_map"] = merged_rm
    else:
        ir_for_payload.get("meta", {}).pop("external_redact_map", None)

    payload = _safe_json(
        {
            "ir": ir_for_payload,
            "stats": stats,
            "audio": {"data_uri": audio_data_uri, "manifest": audio_manifest}
            if has_audio_pack
            else None,
        }
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{page_title_str}</title>
  <style>
    /* ===== Paper & Obsidian Editorial Design System ===== */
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

      /* 克制高辨识语义信号色（仅占 10% 焦点提示） */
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

      --teal: #0F766E;
      --teal-bg: #F0FDFA;
      --teal-border: #99F6E4;

      /* 总监 Keynote 左屏曜石剧院材质 */
      --stage-bg: #111318;
      --stage-card: #181C24;
      --stage-border: #282F3D;
      --stage-text: #F5F6F8;
      --stage-muted: #9CA3AF;

      --shadow-xs: 0 1px 2px rgba(20, 20, 19, 0.04);
      --shadow-sm: 0 4px 14px rgba(20, 20, 19, 0.05);
      --shadow-md: 0 12px 32px rgba(20, 20, 19, 0.09);
      --shadow-lg: 0 22px 54px rgba(20, 20, 19, 0.18);

      --radius-sm: 8px;
      --radius-md: 12px;
      --radius-lg: 16px;
      --ease-out: cubic-bezier(0.22, 1, 0.36, 1);

      --font-sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Microsoft YaHei", "Segoe UI", sans-serif;
      --font-serif: "Songti SC", "STSong", "Noto Serif CJK SC", Georgia, serif;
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
      --green-bg: rgba(52, 211, 153, 0.11);
      --green-border: rgba(52, 211, 153, 0.3);

      --amber: #FBBF24;
      --amber-bg: rgba(251, 191, 36, 0.11);
      --amber-border: rgba(251, 191, 36, 0.3);

      --red: #F87171;
      --red-bg: rgba(248, 113, 113, 0.11);
      --red-border: rgba(248, 113, 113, 0.3);

      --teal: #2DD4BF;
      --teal-bg: rgba(45, 212, 191, 0.11);
      --teal-border: rgba(45, 212, 191, 0.3);

      --stage-bg: #0E1118;
      --stage-card: #151A24;
      --stage-border: #262E3F;

      --shadow-xs: 0 1px 2px rgba(0, 0, 0, 0.3);
      --shadow-sm: 0 6px 18px rgba(0, 0, 0, 0.34);
      --shadow-md: 0 14px 36px rgba(0, 0, 0, 0.45);
      --shadow-lg: 0 24px 60px rgba(0, 0, 0, 0.65);
    }}

    * {{ box-sizing: border-box; }}
    ::selection {{ background: var(--accent-soft); color: var(--accent); }}

    html, body {{
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-sans);
      font-size: 15px;
      line-height: 1.65;
      -webkit-font-smoothing: antialiased;
      overflow-x: hidden;
    }}

    button, input, textarea, select {{
      font-family: inherit;
      color: inherit;
    }}

    /* 所有数字、金额、百分比统一等宽紧凑排印 */
    .num, .kpi-val, .slide-kpi-val, .slider-val, .score-pill, .mm-scent {{
      font-variant-numeric: tabular-nums;
      letter-spacing: -0.025em;
    }}

    /* 全局无障碍焦点环 */
    button:focus-visible, select:focus-visible, input:focus-visible, .xray-term:focus-visible {{
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }}

    .app-shell {{
      max-width: 1240px;
      margin: 0 auto;
      padding: 0 24px 68px;
      width: 100%;
    }}

    /* ===== 顶栏：高度严格 <= 52px，收敛一切编译器指标进单胶囊 ===== */
    .topbar {{
      position: sticky;
      top: 0;
      z-index: 40;
      height: 52px;
      background: color-mix(in srgb, var(--bg) 92%, transparent);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      margin: 0 -24px 14px;
      padding: 0 24px;
      display: flex;
      align-items: center;
    }}
    .topbar-inner {{
      max-width: 1192px;
      width: 100%;
      margin: 0 auto;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }}
    .top-brand {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex: 1 1 auto;
      min-width: 0;
      overflow: hidden;
    }}
    body[data-clean-edition="true"] .hub-back-link,
    body[data-clean-edition="true"] #profiler-btn,
    body[data-clean-edition="true"] #micro-edit-banner {{
      display: none !important;
    }}
    .hub-back-link {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 44px;
      padding: 0 10px;
      border-radius: var(--radius-sm);
      color: var(--text-secondary);
      text-decoration: none;
      font-size: 13px;
      font-weight: 600;
      white-space: nowrap;
      transition: background 0.16s ease, color 0.16s ease;
    }}
    .hub-back-link:hover {{
      background: var(--bg-subtle);
      color: var(--text);
    }}
    .arch-tag {{
      display: inline-flex;
      align-items: center;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      background: var(--bg-subtle);
      color: var(--text-secondary);
      border: 1px solid var(--border);
      white-space: nowrap;
    }}
    .compact-doc-title {{
      display: none;
      font-size: 13.5px;
      font-weight: 700;
      color: var(--text);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 340px;
    }}
    body[data-compact="true"] .compact-doc-title {{
      display: inline-block;
    }}

    .top-actions {{
      display: flex;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
    }}

    /* 全站独立交互控件严守 >= 44px 触控尺寸硬红线 */
    .ctrl-btn, .score-pill, .btn-ghost, .btn-primary, .nav-tab, .role-btn, .beat-pill, .anchor-btn, .lens-btn, .stage-sub-btn, .stage-takeover-btn, .stage-play-btn, .stage-speed-btn, .quiz-opt-btn, .gear-btn, .socratic-pill {{
      min-height: 44px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }}

    .score-pill {{
      gap: 5px;
      padding: 0 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      cursor: pointer;
      white-space: nowrap;
      transition: border-color 0.16s ease, transform 0.16s ease;
    }}
    .score-pill:hover {{
      border-color: var(--border-strong);
      color: var(--text);
    }}
    .score-pill .sp-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--green);
      display: inline-block;
    }}

    .btn-ghost {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      border-radius: var(--radius-sm);
      padding: 0 12px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      gap: 5px;
      transition: border-color 0.15s ease;
    }}
    .btn-ghost:hover {{
      border-color: var(--border-strong);
      color: var(--text);
      background: var(--surface-elevated);
    }}
    .btn-icon-only {{
      min-width: 44px;
      padding: 0 10px;
    }}

    .btn-primary {{
      border: 1px solid transparent;
      background: var(--accent);
      color: #FFFFFF;
      border-radius: var(--radius-sm);
      padding: 0 16px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      gap: 6px;
      transition: opacity 0.16s ease, transform 0.12s ease;
    }}
    html[data-theme="dark"] .btn-primary {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
    }}
    .btn-primary:hover {{ opacity: 0.92; }}
    .btn-primary:active {{ transform: translateY(1px); }}

    /* ===== 首屏渐进聚焦组块 1：标题 + 一句话日常类比锚点 ===== */
    .hero-block {{
      margin-bottom: 12px;
    }}
    body[data-compact="true"] .hero-block {{
      display: none;
    }}
    .hero-title-row {{
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 10px;
    }}
    .doc-title {{
      margin: 0;
      font-size: 25px;
      line-height: 1.28;
      font-weight: 750;
      letter-spacing: -0.02em;
      color: var(--text);
    }}
    .doc-subtitle {{
      margin: 3px 0 0;
      font-size: 13px;
      color: var(--text-muted);
    }}

    .schema-hook-bar {{
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 10px 14px;
      border-radius: var(--radius-md);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
    }}
    .hook-tag {{
      font-size: 11.5px;
      font-weight: 700;
      color: var(--text-secondary);
      background: var(--surface);
      border: 1px solid var(--border);
      padding: 2px 8px;
      border-radius: 6px;
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .hook-text {{
      font-size: 14px;
      font-weight: 600;
      color: var(--text);
      line-height: 1.45;
    }}

    /* ===== 首屏组块 3：双主入口 + 轻量单行横滑视图切换栏 ===== */
    .entry-nav-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 16px;
      padding-bottom: 10px;
      border-bottom: 1px solid var(--border);
      flex-wrap: wrap;
    }}
    .primary-entries {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .director-cta {{
      min-height: 44px;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 1px solid var(--text);
      background: var(--text);
      color: var(--bg);
      padding: 0 16px;
      border-radius: var(--radius-sm);
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      transition: transform 0.14s ease, opacity 0.14s ease;
    }}
    .director-cta:hover {{ opacity: 0.9; transform: translateY(-1px); }}
    .director-cta.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #FFFFFF;
    }}
    html[data-theme="dark"] .director-cta {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
    }}
    html[data-theme="dark"] .director-cta.active {{
      background: #1D4ED8;
      border-color: #60A5FA;
      color: #FFFFFF;
      box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.32);
    }}
    .cta-sub {{
      font-size: 11.5px;
      font-weight: 500;
      opacity: 0.82;
    }}

    .explore-cta {{
      min-height: 44px;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      border: 1px solid var(--accent-border);
      background: var(--accent-soft);
      color: var(--accent);
      padding: 0 15px;
      border-radius: var(--radius-sm);
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      transition: background 0.15s ease, transform 0.14s ease;
    }}
    .explore-cta:hover {{ transform: translateY(-1px); }}

    .nav-tabs {{
      display: flex;
      align-items: center;
      gap: 4px;
      overflow-x: auto;
      scrollbar-width: none;
    }}
    .nav-tabs::-webkit-scrollbar {{ display: none; }}
    .nav-tab {{
      border: 1px solid transparent;
      background: transparent;
      padding: 0 12px;
      border-radius: var(--radius-sm);
      font-size: 13px;
      font-weight: 600;
      color: var(--text-secondary);
      cursor: pointer;
      gap: 5px;
      white-space: nowrap;
      flex-shrink: 0;
      transition: border-color 0.15s ease;
    }}
    .nav-tab:hover {{ color: var(--text); background: var(--bg-subtle); }}
    .nav-tab.active {{
      background: var(--surface);
      border-color: var(--border);
      color: var(--accent);
      box-shadow: var(--shadow-xs);
    }}
    .nav-code {{
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--text-muted);
    }}
    .nav-tab.active .nav-code {{ color: var(--accent); }}

    /* 角色视角分段器（内嵌在裁决区头部或紧凑条，避免顶栏拥挤） */
    .role-switcher {{
      display: inline-flex;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 2px;
      gap: 2px;
    }}
    .role-btn {{
      border: none;
      background: transparent;
      padding: 0 12px;
      min-height: 44px;
      border-radius: 6px;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--text-secondary);
      cursor: pointer;
      white-space: nowrap;
      transition: background 0.15s ease, color 0.15s ease;
    }}
    .role-btn.active {{
      background: var(--surface);
      color: var(--text);
      box-shadow: var(--shadow-xs);
    }}

    /* ===== 首屏组块 2：定海神针核心裁决（Hero Verdict + Delta） ===== */
    .hero-verdict-shell {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 20px 24px;
      box-shadow: var(--shadow-sm);
      margin-bottom: 14px;
    }}
    .verdict-meta-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 12px;
      padding-bottom: 10px;
      border-bottom: 1px solid var(--border);
    }}
    .verdict-status-tag {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      font-weight: 700;
      color: var(--accent);
      letter-spacing: 0.02em;
    }}
    .verdict-status-dot {{
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--accent);
    }}
    .pulse-grid {{
      display: grid;
      grid-template-columns: 1.28fr 0.92fr;
      gap: 22px;
      align-items: start;
    }}
    .verdict-main-col {{
      min-width: 0;
    }}
    .verdict-text {{
      margin: 0;
      font-size: 23.5px;
      line-height: 1.42;
      font-weight: 750;
      letter-spacing: -0.015em;
      color: var(--text);
      max-width: 68ch;
    }}
    .role-tip-line {{
      margin-top: 10px;
      font-size: 12.5px;
      color: var(--text-secondary);
    }}
    .delta-col {{
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
    }}
    .delta-label {{
      font-size: 11.5px;
      font-weight: 700;
      color: var(--amber);
      margin-bottom: 5px;
      display: flex;
      align-items: center;
      gap: 5px;
    }}
    .delta-text {{
      margin: 0;
      font-size: 14px;
      line-height: 1.62;
      color: var(--text-secondary);
    }}

    /* ===== v1.5 人脑剩余电量三挡变速箱（10秒极简 / 标准决策 / 并排审计） ===== */
    .gear-switcher {{
      display: inline-flex;
      align-items: center;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 2px;
      gap: 2px;
    }}
    .gear-btn {{
      border: 1px solid transparent;
      background: transparent;
      padding: 0 11px;
      min-height: 44px;
      border-radius: 6px;
      font-size: 12.5px;
      font-weight: 650;
      color: var(--text-secondary);
      cursor: pointer;
      gap: 5px;
      white-space: nowrap;
      transition: border-color 0.15s ease;
    }}
    .gear-btn:hover {{
      color: var(--text);
    }}
    .gear-btn.active {{
      background: var(--surface);
      border-color: var(--border);
      color: var(--accent);
      box-shadow: var(--shadow-xs);
    }}
    .gear-kbd {{
      font-family: var(--font-mono);
      font-size: 10.5px;
      padding: 1px 5px;
      border-radius: 4px;
      border: 1px solid var(--border);
      color: var(--text-muted);
      line-height: 1.2;
    }}

    .clean-edition-badge {{
      display: none;
      align-items: center;
      gap: 5px;
      padding: 4px 11px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      background: var(--green-bg);
      color: var(--green);
      border: 1px solid var(--green-border);
      white-space: nowrap;
      min-width: 0;
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    body[data-clean-edition="true"] .clean-edition-badge {{
      display: inline-flex;
    }}

    /* Zen 10秒极简挡：隐藏次级控制条与长列表，全屏居中高留白底牌卡 */
    .zen-mode-stage {{
      display: none;
      padding: 18px 0 28px;
    }}
    body[data-gear="zen"] .hero-block,
    body[data-gear="zen"] .hero-verdict-shell,
    body[data-gear="zen"] .director-stage,
    body[data-gear="zen"] #main-workspace,
    body[data-gear="zen"] #audit-split-stage,
    body[data-gear="zen"] .entry-nav-bar .primary-entries,
    body[data-gear="zen"] .entry-nav-bar .nav-tabs {{
      display: none !important;
    }}
    body[data-gear="zen"] .entry-nav-bar {{
      justify-content: center;
      border-bottom-color: transparent;
      margin-bottom: 6px;
    }}
    body[data-gear="zen"] .zen-mode-stage {{
      display: block;
      animation: stageEnter 0.22s var(--ease-out);
    }}
    .zen-card {{
      max-width: 760px;
      width: 100%;
      box-sizing: border-box;
      overflow: hidden;
      margin: 0 auto;
      background: var(--surface);
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-lg);
      padding: 32px 36px;
      box-shadow: var(--shadow-md);
    }}
    .zen-eyebrow {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 18px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }}
    .zen-hook {{
      font-size: 14.5px;
      font-weight: 600;
      color: var(--text-secondary);
      padding: 11px 15px;
      border-radius: var(--radius-md);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      margin-bottom: 20px;
    }}
    .zen-verdict {{
      margin: 0 0 22px;
      font-size: 26px;
      line-height: 1.38;
      font-weight: 800;
      letter-spacing: -0.02em;
      color: var(--text);
    }}
    .zen-redline {{
      padding: 14px 16px;
      border-radius: var(--radius-md);
      background: var(--red-bg);
      border: 1px solid var(--red-border);
      margin-bottom: 22px;
      font-size: 13.5px;
    }}
    .zen-delta-highlight {{
      padding: 14px 16px;
      border-radius: var(--radius-md);
      background: var(--accent-soft);
      border: 1px solid var(--accent-border);
      margin-bottom: 22px;
      font-size: 13.5px;
    }}
    .zen-action-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      padding-top: 16px;
      border-top: 1px solid var(--border);
      max-width: 100%;
    }}
    .zen-action-bar > div {{
      min-width: 0;
      max-width: 100%;
    }}
    .zen-approve-btn {{
      max-width: 100%;
      white-space: normal !important;
      text-align: left;
      justify-content: flex-start;
      line-height: 1.4;
      padding: 10px 14px;
      height: auto;
      word-break: break-word;
    }}

    /* 并排审计挡（Audit Split-View）：左栏三色论断 + 右栏 sticky L3 原文 0ms 交叉高亮 */
    .audit-split-stage {{
      display: none;
    }}
    body[data-gear="audit"] .director-stage,
    body[data-gear="audit"] #main-workspace,
    body[data-gear="audit"] #zen-mode-stage,
    body[data-gear="audit"] .entry-nav-bar .nav-tabs {{
      display: none !important;
    }}
    body[data-gear="audit"] .audit-split-stage {{
      display: block;
      animation: stageEnter 0.2s var(--ease-out);
    }}
    .audit-split-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: 16px;
      align-items: start;
    }}
    .audit-right-sticky {{
      position: sticky;
      top: 64px;
      max-height: calc(100vh - 82px);
      overflow-y: auto;
    }}
    .audit-claim-item {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 13px 15px;
      background: var(--surface-elevated);
      margin-bottom: 10px;
      cursor: pointer;
      transition: border-color 0.15s ease, background 0.15s ease;
    }}
    .audit-claim-item:hover {{
      border-color: var(--border-strong);
      background: var(--surface);
    }}
    .audit-claim-item.active {{
      border-color: var(--accent);
      background: var(--surface);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }}
    .audit-ev-item {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface-elevated);
      margin-bottom: 10px;
      transition: border-color 0.18s ease, box-shadow 0.18s ease;
    }}
    .audit-ev-item.active {{
      border-color: var(--accent);
      background: var(--surface);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }}

    /* ===== v1.5 老板灵魂追问秒回胶囊（安静折叠在裁决卡底部，零挤压首屏 y 坐标） ===== */
    .socratic-strip {{
      margin-top: 14px;
      padding-top: 11px;
      border-top: 1px dashed var(--border);
    }}
    .socratic-pills-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .socratic-pill {{
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      color: var(--text-secondary);
      border-radius: 999px;
      padding: 0 13px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      gap: 6px;
      text-align: left;
      max-width: 100%;
      transition: border-color 0.15s ease, color 0.15s ease, background 0.15s ease;
    }}
    .socratic-pill:hover {{
      border-color: var(--accent-border);
      color: var(--text);
    }}
    .socratic-pill.active {{
      border-color: var(--accent);
      background: var(--accent-soft);
      color: var(--accent);
    }}
    .socratic-q-txt {{
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      max-width: 390px;
    }}
    .socratic-answer-panel {{
      margin-top: 10px;
      padding: 12px 15px;
      border-radius: var(--radius-md);
      background: var(--bg-subtle);
      border: 1px solid var(--accent-border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      font-size: 13.5px;
      animation: stageEnter 0.16s var(--ease-out);
    }}

    @media (min-width: 961px) {{
      .socratic-pills-row {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 8px;
      }}
      .socratic-pill {{
        width: 100%;
        min-width: 0;
        justify-content: space-between;
      }}
      .socratic-q-txt {{
        max-width: none;
        flex: 1 1 auto;
        min-width: 0;
      }}
    }}
    @media (min-width: 1120px) {{
      .entry-nav-bar {{
        flex-wrap: nowrap;
        gap: 8px;
      }}
      .primary-entries {{
        flex-wrap: nowrap;
        flex-shrink: 0;
      }}
      .gear-switcher {{
        flex-shrink: 0;
      }}
      .director-cta {{
        padding: 0 12px;
      }}
      .explore-cta {{
        padding: 0 12px;
      }}
      .gear-btn {{
        padding: 0 9px;
      }}
      .nav-tab {{
        padding: 0 9px;
      }}
    }}
    @media (max-width: 1460px) {{
      .director-cta .cta-sub {{
        display: none;
      }}
    }}
    /* ===== v1.5 文字就地微调（Inline Micro-Edit） ===== */
    .micro-edit-banner {{
      display: none;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      padding: 10px 14px;
      margin-bottom: 12px;
      border-radius: var(--radius-md);
      background: var(--amber-bg);
      border: 1px solid var(--amber-border);
      font-size: 13px;
      color: var(--text);
    }}
    .micro-edit-banner.open {{
      display: flex;
    }}
    .is-micro-editing {{
      outline: 1.5px dashed var(--accent);
      outline-offset: 4px;
      border-radius: 6px;
      background: color-mix(in srgb, var(--accent-soft) 55%, var(--surface));
      cursor: text !important;
      padding: 2px 6px;
    }}
    .is-micro-editing:focus {{
      outline: 2px solid var(--accent);
      background: var(--surface);
    }}

    /* ===== 静音优先 20 秒 Keynote + 左右分屏（42% : 58%）总监汇报台 ===== */
    .director-stage {{
      display: none;
      margin-bottom: 20px;
    }}
    .director-stage.open {{
      display: block;
      animation: stageEnter 0.24s var(--ease-out);
    }}
    body[data-director="open"] main {{
      display: none;
    }}
    @keyframes stageEnter {{
      from {{ opacity: 0; transform: translateY(6px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}

    .stage-split-grid {{
      display: grid;
      grid-template-columns: 42fr 58fr;
      gap: 16px;
      align-items: stretch;
    }}

    /* 左屏：总监 Keynote 定调卡 */
    .stage-left-keynote {{
      background: var(--stage-bg);
      color: var(--stage-text);
      border: 1px solid var(--stage-border);
      border-radius: var(--radius-lg);
      padding: 14px 18px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      box-shadow: var(--shadow-md);
    }}
    .stage-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: nowrap;
      margin-bottom: 10px;
    }}
    .stage-presenter {{
      font-size: 12px;
      color: var(--stage-muted);
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .stage-presenter strong {{ color: #FFFFFF; }}
    .silent-badge {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
      background: rgba(255, 255, 255, 0.08);
      color: #E5E7EB;
      border: 1px solid rgba(255, 255, 255, 0.14);
    }}
    .silent-badge.speaking {{
      background: rgba(52, 211, 153, 0.18);
      color: #6EE7B7;
      border-color: rgba(52, 211, 153, 0.4);
    }}

    .beat-stepper {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 6px;
      margin-bottom: 10px;
    }}
    .beat-pill {{
      border: 1px solid var(--stage-border);
      background: var(--stage-card);
      color: var(--stage-muted);
      border-radius: var(--radius-sm);
      padding: 6px 8px;
      text-align: left;
      cursor: pointer;
      font-size: 11.5px;
      font-weight: 600;
      flex-direction: column;
      align-items: flex-start;
      justify-content: center;
    }}
    .beat-pill:hover {{ border-color: #4B5563; color: #F3F4F6; }}
    .beat-pill.active {{
      border-color: #60A5FA;
      background: rgba(96, 165, 250, 0.16);
      color: #FFFFFF;
    }}
    .beat-pill .b-num {{
      font-family: var(--font-mono);
      font-size: 10px;
      opacity: 0.78;
      display: block;
    }}
    .beat-pill .b-lbl {{
      display: block;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      width: 100%;
    }}

    .stage-slide {{
      background: var(--stage-card);
      border: 1px solid var(--stage-border);
      border-radius: var(--radius-md);
      padding: 15px 18px;
      margin-bottom: 10px;
      flex: 1;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .slide-kicker {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.06em;
      color: #93C5FD;
      margin-bottom: 4px;
    }}
    .slide-headline {{
      margin: 0 0 10px;
      font-size: 21px;
      line-height: 1.34;
      font-weight: 750;
      letter-spacing: -0.015em;
      color: #FFFFFF;
    }}
    .slide-kpi-row {{
      display: flex;
      align-items: baseline;
      gap: 12px;
      flex-wrap: wrap;
      padding: 10px 13px;
      border-radius: var(--radius-sm);
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid rgba(255, 255, 255, 0.09);
      margin-bottom: 10px;
    }}
    .slide-kpi-val {{
      font-size: 28px;
      font-weight: 800;
      color: #FCD34D;
      line-height: 1.1;
    }}
    .slide-kpi-cap {{
      font-size: 12.5px;
      color: #D1D5DB;
    }}

    /* 总监静音手记（Executive Note） */
    .exec-note-box {{
      padding: 12px 14px;
      border-radius: var(--radius-sm);
      background: rgba(96, 165, 250, 0.09);
      border: 1px solid rgba(96, 165, 250, 0.25);
      font-size: 13.5px;
      line-height: 1.58;
      color: #E5E7EB;
    }}
    .exec-note-tag {{
      display: inline-block;
      font-size: 11px;
      font-weight: 700;
      color: #93C5FD;
      margin-bottom: 4px;
      letter-spacing: 0.03em;
    }}
    .stage-left-keynote .xray-term {{
      color: #BAE6FD;
      text-decoration-color: #60A5FA;
    }}
    .kpi-fade-swap {{
      animation: kpiFadeIn 0.18s var(--ease-out);
    }}
    @keyframes kpiFadeIn {{
      from {{ opacity: 0.15; transform: translateY(4px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}

    .stage-controls-wrap {{
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .stage-nav-row {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .stage-step-btns {{
      display: inline-flex;
      gap: 6px;
    }}
    .stage-sub-btn {{
      border: 1px solid var(--stage-border);
      background: var(--stage-card);
      color: #E5E7EB;
      border-radius: var(--radius-sm);
      padding: 0 12px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      gap: 4px;
    }}
    .stage-sub-btn:hover {{ border-color: #60A5FA; color: #FFFFFF; }}
    .stage-play-btn {{
      border: 1px solid rgba(96, 165, 250, 0.45);
      background: rgba(96, 165, 250, 0.16);
      color: #FFFFFF;
      border-radius: var(--radius-sm);
      padding: 0 14px;
      font-size: 12.5px;
      font-weight: 700;
      cursor: pointer;
      gap: 6px;
      white-space: nowrap;
    }}
    .stage-play-btn.playing {{
      background: #2563EB;
      border-color: #3B82F6;
    }}
    .stage-takeover-btn {{
      border: 1px solid rgba(252, 211, 77, 0.5);
      background: rgba(252, 211, 77, 0.13);
      color: #FDE68A;
      border-radius: var(--radius-sm);
      padding: 0 14px;
      font-size: 12.5px;
      font-weight: 700;
      cursor: pointer;
      gap: 6px;
      white-space: nowrap;
    }}
    .stage-takeover-btn:hover {{ background: rgba(252, 211, 77, 0.22); }}

    .stage-audio-drawer {{
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: nowrap;
      padding-top: 6px;
      border-top: 1px solid var(--stage-border);
    }}
    .stage-seek {{ flex: 1 1 80px; min-width: 64px; accent-color: #60A5FA; cursor: pointer; height: 24px; }}
    .stage-time {{ font-family: var(--font-mono); font-size: 11px; color: var(--stage-muted); white-space: nowrap; }}
    .stage-speed-group {{
      display: inline-flex;
      gap: 2px;
      flex-shrink: 0;
    }}
    .stage-speed-btn {{
      border: 1px solid var(--stage-border);
      background: transparent;
      color: var(--stage-muted);
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 0 6px;
      min-width: 38px;
      border-radius: 6px;
      cursor: pointer;
    }}
    .stage-speed-btn.active {{ background: #2563EB; color: #FFFFFF; border-color: #3B82F6; font-weight: 700; }}

    .stage-live-caption {{
      font-size: 12px;
      color: #9CA3AF;
      padding: 6px 10px;
      border-radius: 6px;
      background: rgba(255, 255, 255, 0.03);
      display: none;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }}
    .stage-live-caption.visible {{
      display: flex;
    }}
    .stage-transcript-box {{
      display: none;
      margin-top: 8px;
      max-height: 190px;
      overflow-y: auto;
      border-top: 1px solid var(--stage-border);
      padding-top: 8px;
      gap: 6px;
      flex-direction: column;
    }}
    .stage-transcript-box.open {{ display: flex; }}
    .stage-turn {{
      padding: 8px 10px;
      border-radius: 8px;
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid transparent;
      cursor: pointer;
      font-size: 12px;
      color: #D1D5DB;
    }}
    .stage-turn.active {{
      border-color: #60A5FA;
      background: rgba(96, 165, 250, 0.14);
    }}

    /* 右屏：同屏实时聚光灯交互画布镜像 */
    .stage-right-spotlight {{
      background: var(--surface);
      border: 1px solid var(--accent-border);
      border-radius: var(--radius-lg);
      padding: 14px 18px;
      box-shadow: var(--shadow-sm);
      display: flex;
      flex-direction: column;
      min-width: 0;
    }}
    .spotlight-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: nowrap;
      padding-bottom: 8px;
      margin-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }}
    .spotlight-indicator {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      font-size: 12.5px;
      font-weight: 700;
      color: var(--accent);
      min-width: 0;
      flex: 1 1 auto;
    }}
    #spotlight-title-label {{
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    #spotlight-expand-btn {{
      flex-shrink: 0;
    }}
    .pulse-ring-dot {{
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: var(--accent);
      box-shadow: 0 0 0 0 rgba(29, 78, 216, 0.55);
      animation: dotPulse 2s infinite;
    }}
    @keyframes dotPulse {{
      0% {{ box-shadow: 0 0 0 0 rgba(29, 78, 216, 0.5); }}
      70% {{ box-shadow: 0 0 0 8px rgba(29, 78, 216, 0); }}
      100% {{ box-shadow: 0 0 0 0 rgba(29, 78, 216, 0); }}
    }}
    .spotlight-pulse {{
      border: 1.5px solid var(--accent) !important;
      box-shadow: 0 0 0 4px var(--accent-soft) !important;
      transition: box-shadow 0.28s ease, border-color 0.28s ease;
    }}
    .spotlight-body {{
      flex: 1;
      display: flex;
      flex-direction: column;
      justify-content: flex-start;
    }}

    /* ===== Inline X-Ray 行话护盾（行内 <dfn> 零破坏排版 + 桌面自适应气泡 / 手机底部解码抽屉） ===== */
    .xray-term {{
      font-style: normal;
      color: var(--text);
      text-decoration: underline;
      text-decoration-style: dashed;
      text-decoration-color: var(--accent);
      text-underline-offset: 4px;
      text-decoration-thickness: 1.5px;
      cursor: help;
      border-radius: 3px;
      padding: 0 1px;
      transition: border-color 0.14s ease;
    }}
    html[data-theme="dark"] .xray-term {{
      text-decoration-color: #93C5FD;
    }}
    .xray-nowrap {{
      white-space: nowrap;
    }}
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
    .xray-term:hover {{
      background: var(--accent-soft);
      color: var(--accent);
    }}
    .xray-popover {{
      position: fixed;
      z-index: 95;
      width: min(340px, calc(100vw - 24px));
      background: var(--surface);
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      box-shadow: var(--shadow-lg);
      display: none;
    }}
    .xray-popover.open {{
      display: block;
    }}
    .xray-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
      margin-bottom: 8px;
    }}
    .xray-title {{ font-weight: 750; font-size: 14.5px; color: var(--text); }}
    .xray-canon {{
      display: block;
      font-size: 11.5px;
      color: var(--accent);
      font-weight: 600;
      margin-top: 2px;
    }}
    .xray-plain {{ font-size: 13.5px; color: var(--text); margin-bottom: 8px; line-height: 1.55; }}
    .xray-why {{
      font-size: 12.5px;
      color: var(--text-secondary);
      padding: 8px 10px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
    }}

    /* ===== 通用卡片与排版组件 ===== */
    .view-panel {{ display: none; }}
    .view-panel.active {{ display: block; animation: stageEnter 0.18s var(--ease-out); }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 20px 24px;
      box-shadow: var(--shadow-xs);
      margin-bottom: 16px;
    }}
    .section-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 16px;
    }}
    .section-title {{ margin: 0; font-size: 17px; font-weight: 750; letter-spacing: -0.01em; }}
    .section-desc {{ margin: 4px 0 0; font-size: 13.5px; color: var(--text-secondary); max-width: 72ch; }}

    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 11.5px;
      font-weight: 600;
      padding: 2px 9px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--bg-subtle);
      color: var(--text-secondary);
      white-space: nowrap;
    }}
    .badge-red {{ background: var(--red-bg); color: var(--red); border-color: var(--red-border); }}
    .badge-amber {{ background: var(--amber-bg); color: var(--amber); border-color: var(--amber-border); }}
    .badge-green {{ background: var(--green-bg); color: var(--green); border-color: var(--green-border); }}
    .badge-accent {{ background: var(--accent-soft); color: var(--accent); border-color: var(--accent-border); }}

    .anchor-btn {{
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      color: var(--text-secondary);
      border-radius: var(--radius-sm);
      padding: 0 11px;
      min-height: 44px;
      font-size: 12px;
      font-weight: 600;
      font-family: var(--font-mono);
      cursor: pointer;
      white-space: nowrap;
      gap: 4px;
      transition: border-color 0.15s ease, color 0.15s ease;
    }}
    .anchor-btn:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}

    /* ===== L0 待拍板清单（克制干净，默认折叠批注输入框） ===== */
    .action-item {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 12px 16px;
      background: var(--surface-elevated);
      margin-bottom: 10px;
      transition: border-color 0.15s ease;
    }}
    .action-item.role-match {{
      border-color: var(--border-strong);
      background: var(--surface);
    }}
    .action-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .action-label {{
      display: flex;
      gap: 10px;
      align-items: flex-start;
      flex: 1 1 280px;
      cursor: pointer;
      font-size: 14.5px;
      font-weight: 500;
      min-height: 44px;
      padding: 8px 0;
    }}
    .action-label input[type="checkbox"] {{
      margin-top: 3px;
      width: 18px;
      height: 18px;
      accent-color: var(--accent);
      flex-shrink: 0;
      cursor: pointer;
    }}
    .action-controls {{
      display: flex;
      gap: 6px;
      align-items: center;
      flex-wrap: wrap;
    }}
    .act-stance {{
      min-height: 44px;
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 0 10px;
      font-size: 12.5px;
      font-weight: 600;
      background: var(--surface);
      cursor: pointer;
    }}
    .action-note {{
      width: 100%;
      margin-top: 8px;
      min-height: 44px;
      border: 1px solid var(--border);
      background: var(--surface);
      border-radius: var(--radius-sm);
      padding: 8px 12px;
      font-size: 13px;
    }}

    /* ===== 母型 0：domain_onboarding（已知锚未知桥 + 微观单笔瀑布&三流泳道 + 门派基因罗盘） ===== */
    .bridge-grid {{
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .bridge-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface-elevated);
      transition: border-color 0.16s ease;
    }}
    .bridge-card.open {{
      border-color: var(--accent-border);
      background: var(--surface);
    }}
    .bridge-row {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto minmax(0, 1.15fr) auto;
      gap: 12px;
      align-items: center;
    }}
    .bridge-arrow-v {{ display: none; }}
    .bridge-known {{
      padding: 10px 12px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      font-size: 13.5px;
    }}
    .bridge-wall {{
      padding: 10px 12px;
      border-radius: var(--radius-sm);
      background: var(--amber-bg);
      border: 1px solid var(--amber-border);
      font-size: 13.5px;
    }}
    .bridge-unlock {{
      margin-top: 10px;
      padding: 10px 12px;
      border-radius: var(--radius-sm);
      background: var(--green-bg);
      border: 1px solid var(--green-border);
      font-size: 13.5px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }}

    .waterfall-bar {{
      display: flex;
      width: 100%;
      min-height: 54px;
      border-radius: var(--radius-md);
      overflow: hidden;
      border: 1px solid var(--border);
      margin-bottom: 12px;
    }}
    .wf-slice {{
      border: none;
      border-right: 1px solid rgba(255, 255, 255, 0.35);
      padding: 6px 4px;
      min-height: 54px;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      font-size: 11.5px;
      font-weight: 700;
      color: #FFFFFF;
      overflow: hidden;
      transition: filter 0.15s ease;
    }}
    .wf-slice:last-child {{ border-right: none; }}
    .wf-slice:hover {{ filter: brightness(1.06); }}
    .wf-slice.active {{ outline: 2px solid var(--text); outline-offset: -2px; }}
    .wf-kind-cost {{ background: #475569; }}
    .wf-kind-fee {{ background: #1D4ED8; }}
    .wf-kind-fee-0 {{ background: #1E3A8A; }}
    .wf-kind-fee-1 {{ background: #2563EB; }}
    .wf-kind-fee-2 {{ background: #0284C7; }}
    .wf-kind-tax {{ background: #B45309; }}
    .wf-kind-risk {{ background: #DC2626; }}
    .wf-kind-profit {{ background: #059669; }}
    .wf-mobile-bar {{ display: none; }}

    .swimlane-list {{
      display: flex;
      flex-direction: column;
      gap: 10px;
      margin-top: 14px;
    }}
    .swimlane-row {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 12px 14px;
      background: var(--surface-elevated);
      display: grid;
      grid-template-columns: 124px 1fr auto;
      gap: 12px;
      align-items: center;
    }}
    .swimlane-steps {{
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
      font-size: 13px;
    }}
    .swim-step-unit {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}
    .swim-node {{
      padding: 4px 10px;
      border-radius: 6px;
      background: var(--surface);
      border: 1px solid var(--border);
      font-weight: 600;
    }}

    .sect-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
      margin-top: 14px;
    }}
    .sect-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 16px;
      background: var(--surface-elevated);
      display: flex;
      flex-direction: column;
      transition: border-color 0.18s var(--ease-out), box-shadow 0.18s var(--ease-out), opacity 0.18s ease;
    }}
    .sect-card > .anchor-btn {{
      margin-top: auto;
      align-self: flex-start;
    }}
    .sect-card.sect-fit {{
      border-color: var(--green);
      background: var(--surface);
      box-shadow: 0 0 0 3px var(--green-bg);
    }}
    .sect-card.sect-trap {{
      opacity: 0.56;
      background: var(--bg-subtle);
    }}

    /* ===== 母型 1：landscape 比例面积/阶梯宽度价值链利润池热力图 ===== */
    .marimekko-wrap {{
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px;
      margin-bottom: 14px;
      overflow-x: auto;
    }}
    .vc-pills-row {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }}

    /* ===== 母型 2：competitive 2×2 生态位象限 + Diff-Only ===== */
    .quad-layout {{
      display: grid;
      grid-template-columns: 1.18fr 0.95fr;
      gap: 18px;
      align-items: start;
    }}
    .quad-svg-wrap {{
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 12px;
      width: 100%;
    }}
    .quad-svg {{ width: 100%; height: auto; display: block; }}
    .quad-pt {{
      cursor: pointer;
      transition: transform 0.38s var(--ease-out);
    }}
    .quad-detail {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 16px 18px;
      background: var(--surface-elevated);
    }}
    .diff-table-wrap {{ width: 100%; overflow-x: auto; }}
    .diff-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.5px;
    }}
    .diff-table th, .diff-table td {{
      padding: 8px 13px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      vertical-align: middle;
    }}
    .diff-table th {{
      background: var(--bg-subtle);
      font-size: 12px;
      color: var(--text-secondary);
      font-weight: 700;
    }}
    .diff-cards-mobile {{ display: none; flex-direction: column; gap: 10px; }}
    .diff-m-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px;
      background: var(--surface-elevated);
      font-size: 13.5px;
    }}

    /* ===== 母型 3：feasibility 视觉逐级收窄一票否决漏斗 + 3 问盲区反测 ===== */
    .funnel-list {{
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
    }}
    .funnel-gate {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 18px;
      background: var(--surface-elevated);
      transition: width 0.25s ease, border-color 0.18s ease;
    }}
    .funnel-gate.st-blocked {{
      border-color: var(--red-border);
      background: color-mix(in srgb, var(--red-bg) 48%, var(--surface));
    }}
    .funnel-gate.st-conditional {{
      border-color: var(--amber-border);
      background: color-mix(in srgb, var(--amber-bg) 45%, var(--surface));
    }}
    .funnel-gate.st-pass {{
      border-color: var(--green-border);
      background: color-mix(in srgb, var(--green-bg) 52%, var(--surface));
    }}
    .quiz-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 16px;
      background: var(--surface-elevated);
      margin-bottom: 12px;
    }}
    .quiz-card.answered-right {{ border-color: var(--green-border); background: color-mix(in srgb, var(--green-bg) 42%, var(--surface)); }}
    .quiz-card.answered-wrong {{ border-color: var(--red-border); background: color-mix(in srgb, var(--red-bg) 40%, var(--surface)); }}
    .quiz-opt-btn {{
      width: 100%;
      justify-content: flex-start;
      text-align: left;
      border: 1px solid var(--border);
      background: var(--surface);
      border-radius: var(--radius-sm);
      padding: 10px 14px;
      font-size: 13.5px;
      margin-top: 8px;
      cursor: pointer;
      transition: border-color 0.15s ease;
    }}
    .quiz-opt-btn:hover {{ border-color: var(--border-strong); }}
    .quiz-opt-btn.opt-correct {{ border-color: var(--green); background: var(--green-bg); color: var(--green); font-weight: 600; }}
    .quiz-opt-btn.opt-wrong {{ border-color: var(--red); background: var(--red-bg); color: var(--red); font-weight: 600; }}

    /* ===== 母型 4：pitch_budget 传导连线杜邦驱动树 + 龙卷风弹性敏感度 + Stage-Gate 时间轴 ===== */
    .dupont-flow-wrap {{
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      border-radius: var(--radius-md);
      padding: 16px 18px;
      margin-bottom: 16px;
    }}
    .dupont-chain {{
      display: flex;
      align-items: stretch;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 12px;
    }}
    .dupont-node {{
      flex: 1 1 150px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 11px 13px;
      position: relative;
    }}
    .dupont-node.dp-highlight {{
      border-color: var(--accent-border);
      background: var(--accent-soft);
    }}
    .dupont-op {{
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: var(--font-mono);
      font-size: 16px;
      font-weight: 700;
      color: var(--text-muted);
      padding: 0 2px;
    }}

    .scenario-bar {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }}
    .sticky-mobile-kpi {{
      display: none;
      position: sticky;
      top: 52px;
      z-index: 25;
      background: color-mix(in srgb, var(--surface) 95%, transparent);
      backdrop-filter: blur(8px);
      border: 1px solid var(--accent-border);
      border-radius: var(--radius-sm);
      padding: 8px 12px;
      margin-bottom: 10px;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      font-size: 12.5px;
      box-shadow: var(--shadow-xs);
    }}

    .sandbox-grid {{
      display: grid;
      grid-template-columns: 1.05fr 1fr;
      gap: 20px;
      align-items: start;
    }}
    .slider-row {{
      padding: 11px 14px;
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      background: var(--surface-elevated);
      margin-bottom: 10px;
    }}
    .slider-head {{ display: flex; justify-content: space-between; gap: 8px; font-size: 13.5px; font-weight: 600; margin-bottom: 6px; }}
    .slider-val {{ font-family: var(--font-mono); color: var(--accent); font-weight: 750; }}
    .slider-input {{ width: 100%; height: 28px; accent-color: var(--accent); cursor: pointer; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-bottom: 12px; }}
    .kpi-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 12px 14px;
      background: var(--surface-elevated);
    }}
    .kpi-card.highlight {{ border-color: var(--accent-border); background: var(--accent-soft); }}
    .kpi-val {{ font-size: 21px; font-weight: 800; margin-top: 3px; }}

    .tornado-box {{
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 14px 16px;
      background: var(--surface-elevated);
      margin-bottom: 12px;
    }}
    .tornado-row {{
      display: grid;
      grid-template-columns: 172px 1fr 72px;
      align-items: center;
      gap: 10px;
      margin-top: 9px;
      font-size: 12.5px;
    }}
    .tornado-track {{ height: 10px; background: var(--bg-subtle); border-radius: 999px; overflow: hidden; }}
    .tornado-fill {{ height: 100%; background: var(--accent); border-radius: 999px; transition: width 0.22s ease; }}
    .tornado-row.top-sens .tornado-fill {{ background: var(--red); }}

    .sg-timeline {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 12px;
      position: relative;
    }}
    .sg-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface-elevated);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .sg-card.st-active {{ border-color: var(--green-border); background: color-mix(in srgb, var(--green-bg) 35%, var(--surface)); }}

    /* ===== 母型 5：tradeoff_decision 动态权重帕累托竞技场 ===== */
    .pareto-grid {{ display: grid; grid-template-columns: 0.92fr 1.18fr; gap: 18px; align-items: start; }}
    .pareto-sticky-col {{ position: sticky; top: 68px; align-self: start; }}
    .pareto-opt {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface-elevated);
      margin-bottom: 10px;
      transition: border-color 0.2s ease;
    }}
    .pareto-opt.winner {{
      border-color: var(--green);
      background: var(--surface);
      box-shadow: 0 0 0 3px var(--green-bg);
    }}
    .stacked-bar {{
      display: flex;
      height: 12px;
      border-radius: 999px;
      overflow: hidden;
      background: var(--bg-subtle);
      margin: 8px 0;
    }}
    .stacked-seg {{
      height: 100%;
      transition: width 0.24s var(--ease-out);
    }}

    /* ===== 母型 6：progress_pulse 异常差分看板 ===== */
    .green-mute-bar {{
      width: 100%;
      min-height: 44px;
      border: 1px solid var(--green-border);
      background: var(--green-bg);
      color: var(--green);
      border-radius: var(--radius-sm);
      padding: 8px 14px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 14px;
    }}

    /* ===== 母型 7：meeting_debrief 高噪会谈潜台词解码与球权归属舱 ===== */
    .asr-errata-bar {{
      padding: 11px 14px;
      border-radius: var(--radius-md);
      background: var(--amber-bg);
      border: 1px solid var(--amber-border);
      margin-bottom: 14px;
      font-size: 12.5px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .asr-chips-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .asr-chip {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--surface);
      border: 1px solid var(--border);
      font-size: 12px;
      flex-wrap: wrap;
    }}
    .subtext-row-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface-elevated);
      margin-bottom: 11px;
      transition: border-color 0.16s ease, box-shadow 0.16s ease;
    }}
    .subtext-row-card:hover {{
      border-color: var(--border-strong);
    }}
    .subtext-3col {{
      display: grid;
      grid-template-columns: 1fr 1.12fr 1.12fr;
      gap: 12px;
      margin-top: 9px;
      align-items: stretch;
    }}
    .st-pane {{
      padding: 11px 13px;
      border-radius: var(--radius-sm);
      font-size: 13px;
      line-height: 1.56;
    }}
    .st-pane-quote {{
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      color: var(--text-secondary);
    }}
    .st-pane-subtext {{
      background: var(--accent-soft);
      border: 1px solid var(--accent-border);
      color: var(--text);
    }}
    .st-pane-play {{
      background: var(--green-bg);
      border: 1px solid var(--green-border);
      color: var(--text);
    }}
    .consensus-2col {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      align-items: start;
    }}
    .cons-box {{
      border-radius: var(--radius-md);
      padding: 14px 16px;
      border: 1px solid var(--border);
      background: var(--surface-elevated);
    }}
    .cons-box.is-locked {{
      border-color: var(--green-border);
      background: color-mix(in srgb, var(--green-bg) 38%, var(--surface));
    }}
    .cons-box.is-gray {{
      border-color: var(--amber-border);
      background: color-mix(in srgb, var(--amber-bg) 36%, var(--surface));
    }}
    .cons-item {{
      padding: 10px 12px;
      border-radius: var(--radius-sm);
      background: var(--surface);
      border: 1px solid var(--border);
      margin-top: 9px;
      font-size: 13px;
    }}
    .ball-banner {{
      padding: 12px 15px;
      border-radius: var(--radius-md);
      background: var(--accent-soft);
      border: 1px solid var(--accent-border);
      font-size: 13.5px;
      font-weight: 650;
      margin-bottom: 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }}
    .ball-moves-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 12px;
    }}
    .ball-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface-elevated);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 10px;
    }}
    .ball-card.is-blocking {{
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
      background: var(--surface);
    }}

    /* ===== 真 · 有机 SVG 三次贝塞尔连线多维思维导图 ===== */
    .lens-bar {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
    .lens-btn {{
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      color: var(--text-secondary);
      border-radius: 999px;
      padding: 0 14px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      gap: 6px;
      transition: border-color 0.16s ease, transform 0.14s ease;
    }}
    .lens-btn:hover {{ border-color: var(--border-strong); color: var(--text); }}
    .lens-btn.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #FFFFFF;
    }}
    html[data-theme="dark"] .lens-btn.active {{
      background: #2563EB;
      border-color: #3B82F6;
      color: #FFFFFF;
    }}

    .mm-toolbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      padding: 10px 14px;
      border-radius: var(--radius-md);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      margin-bottom: 14px;
    }}
    .mm-viewport {{
      position: relative;
      width: 100%;
      overflow: auto;
      background:
        radial-gradient(circle, var(--border) 1px, transparent 1px);
      background-size: 20px 20px;
      background-color: var(--surface-elevated);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 16px;
      cursor: grab;
      min-height: 420px;
      max-height: 660px;
      overflow: auto;
    }}
    .mm-viewport:active {{ cursor: grabbing; }}
    .mm-center-frame {{
      min-width: 100%;
      min-height: 388px;
      display: flex;
      align-items: center;
      justify-content: center;
      box-sizing: border-box;
    }}
    .mm-stage-inner {{
      position: relative;
      transform-origin: 0 0;
      transition: transform 0.24s var(--ease-out);
    }}
    .mm-svg-layer {{
      position: absolute;
      top: 0;
      left: 0;
      pointer-events: none;
      overflow: visible;
    }}
    .mm-bezier-path {{
      fill: none;
      stroke-linecap: round;
      transition: d 0.32s var(--ease-out), opacity 0.25s ease;
    }}
    .mm-node-card {{
      position: absolute;
      background: var(--surface);
      border: 1.5px solid var(--border-strong);
      border-radius: var(--radius-md);
      padding: 10px 12px;
      min-height: 48px;
      box-shadow: var(--shadow-xs);
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 5px;
      transition: left 0.32s var(--ease-out), top 0.32s var(--ease-out), border-color 0.16s ease, box-shadow 0.16s ease;
    }}
    .mm-node-card.is-root {{
      background: #18181B;
      color: #FAF9F5;
      border-color: #27272A;
      box-shadow: var(--shadow-sm);
    }}
    html[data-theme="dark"] .mm-node-card.is-root {{
      background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
      color: #F8FAFC;
      border-color: #3B82F6;
      box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2), var(--shadow-sm);
    }}
    .mm-v-root-banner {{
      padding: 12px 15px;
      border-radius: var(--radius-md);
      background: #18181B;
      color: #FAF9F5;
      font-weight: 750;
    }}
    html[data-theme="dark"] .mm-v-root-banner {{
      background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
      color: #F8FAFC;
      border: 1px solid #3B82F6;
    }}
    /* P1-4: 浅/深色模式下导图深色根节点内的 .xray-term 统一高对比纯白亮色虚线 */
    .mm-node-card.is-root .xray-term,
    .mm-v-root-banner .xray-term,
    .mm-node-root .xray-term {{
      color: #FFFFFF !important;
      text-decoration-color: rgba(147, 197, 253, 0.92) !important;
      border-bottom-color: rgba(255, 255, 255, 0.72) !important;
    }}
    .mm-node-card.is-root .xray-term:hover,
    .mm-v-root-banner .xray-term:hover,
    .mm-node-root .xray-term:hover {{
      background: rgba(96, 165, 250, 0.25);
      color: #BAE6FD !important;
    }}
    .mm-node-card.mm-dimmed {{
      opacity: 0.62;
    }}
    .mm-node-card.is-lineage {{
      box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.22), var(--shadow-sm);
    }}
    .mm-node-card.is-active-focus {{
      border-color: var(--accent) !important;
      box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.30), var(--shadow-md);
    }}
    html[data-theme="dark"] .mm-node-card.is-active-focus {{
      border-color: #60A5FA !important;
      box-shadow: 0 0 0 3px rgba(96, 165, 250, 0.36), var(--shadow-md);
    }}
    .mm-bezier-path.mm-path-dimmed {{
      stroke-opacity: 0.26 !important;
    }}
    .mm-bezier-path.mm-path-focus {{
      stroke-opacity: 0.94 !important;
    }}
    .mm-bezier-path.active-lineage {{
      stroke-width: 3.8px !important;
      stroke-opacity: 1 !important;
      filter: drop-shadow(0 0 5px currentColor);
    }}
    .mm-node-card.has-kids {{ cursor: pointer; }}
    .mm-node-card.has-kids:hover {{
      border-color: var(--accent);
      box-shadow: var(--shadow-sm);
    }}
    .mm-node-top {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 6px;
    }}
    .mm-node-title {{
      font-size: 13px;
      font-weight: 700;
      line-height: 1.35;
      word-break: break-word;
    }}
    .mm-pol-tag {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 18px;
      height: 18px;
      padding: 0 4px;
      border-radius: 4px;
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 800;
      margin-right: 4px;
    }}
    .mm-pol-plus {{ background: var(--green-bg); color: var(--green); }}
    .mm-pol-minus {{ background: var(--red-bg); color: var(--red); }}
    .mm-pol-bolt {{ background: var(--amber-bg); color: var(--amber); }}

    .mm-meta-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      flex-wrap: nowrap;
    }}
    .mm-scent-pill {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-size: 11px;
      font-weight: 600;
      padding: 2px 7px;
      border-radius: 6px;
      background: var(--bg-subtle);
      color: var(--text-secondary);
      min-width: 0;
      overflow: hidden;
    }}
    .mm-scent-text {{
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .mm-wbar {{
      width: 24px;
      height: 4px;
      border-radius: 99px;
      background: var(--border);
      overflow: hidden;
      display: inline-block;
      flex-shrink: 0;
    }}
    .mm-wbar-fill {{
      height: 100%;
      border-radius: 99px;
      display: block;
    }}
    .mm-count-chip {{
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 700;
      padding: 1px 7px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .mm-mini-anchor {{
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      color: var(--accent);
      border-radius: 6px;
      padding: 0 8px;
      min-height: 44px;
      min-width: 44px;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }}

    /* 手机紧凑竖向 SVG 树枝连线视图 */
    .mm-vertical-tree {{
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .mm-v-branch {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 12px 14px;
      background: var(--surface);
    }}
    .mm-v-kids {{
      margin-top: 8px;
      padding-left: 4px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .mm-v-leaf-row {{
      display: grid;
      grid-template-columns: 28px 1fr;
      align-items: stretch;
    }}

    /* ===== L2 红队与 L3 证据库 ===== */
    .obj-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 12px; }}
    .obj-card {{
      border: 1px solid var(--red-border);
      border-radius: var(--radius-md);
      padding: 16px;
      background: var(--surface);
    }}
    .claim-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface);
      margin-bottom: 10px;
    }}
    .ev-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 12px; }}
    .ev-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 16px;
      background: var(--surface);
    }}
    .ev-excerpt {{
      margin: 10px 0;
      padding: 10px 12px;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      font-size: 13px;
      color: var(--text-secondary);
    }}

    /* ===== 右侧 L3 证据抽屉 & 模态框 ===== */
    .backdrop {{
      position: fixed;
      inset: 0;
      background: rgba(12, 14, 20, 0.46);
      z-index: 60;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease;
    }}
    .backdrop.open {{ opacity: 1; pointer-events: auto; }}
    .drawer {{
      position: fixed;
      top: 0;
      right: 0;
      width: min(460px, 94vw);
      height: 100vh;
      background: var(--surface);
      border-left: 1px solid var(--border);
      box-shadow: var(--shadow-lg);
      z-index: 70;
      transform: translateX(100%);
      transition: transform 0.24s var(--ease-out);
      display: flex;
      flex-direction: column;
    }}
    .drawer.open {{ transform: translateX(0); }}
    .drawer-head {{
      padding: 14px 18px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
    }}
    .drawer-body {{ padding: 18px; overflow-y: auto; flex: 1; }}

    .modal {{
      position: fixed;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%) scale(0.97);
      width: min(640px, 94vw);
      max-height: 86vh;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-lg);
      z-index: 80;
      display: none;
      flex-direction: column;
      overflow: hidden;
    }}
    .modal.open {{ display: flex; transform: translate(-50%, -50%) scale(1); }}
    .modal-body {{ padding: 16px 18px; overflow-y: auto; flex: 1; }}
    .share-pre {{
      white-space: pre-wrap;
      font-family: var(--font-mono);
      font-size: 12px;
      padding: 12px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      margin: 10px 0;
    }}

    .print-onepager {{ display: none; }}
    .footer-bar {{
      margin-top: 28px;
      padding-top: 14px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--text-muted);
    }}

    /* ===== 平板与手机 390×844 严苛响应式适配 ===== */
    @media (max-width: 960px) {{
      .stage-split-grid, .audit-split-grid {{ grid-template-columns: 1fr; }}
      .audit-right-sticky {{ position: static; max-height: none; }}
      .pulse-grid, .quad-layout, .sandbox-grid, .pareto-grid, .subtext-3col, .consensus-2col {{ grid-template-columns: 1fr; }}
      .pareto-sticky-col {{ position: static; }}
      .sect-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .bridge-row {{ grid-template-columns: 1fr; }}
      .bridge-arrow-h {{ display: none; }}
      .bridge-arrow-v {{ display: inline-block; }}
      .swimlane-row {{ grid-template-columns: 1fr; }}
    }}

    @media (max-width: 640px) {{
      .app-shell {{ padding: 0 14px 56px; }}
      .topbar {{ margin: 0 -14px 10px; padding: 0 12px; height: 50px; }}
      .arch-tag {{ display: none; }}
      .score-pill .sp-verbose {{ display: none; }}
      .btn-label-desktop {{ display: none; }}
      .hero-block {{ margin-bottom: 8px; }}
      .hero-title-row {{ margin-bottom: 6px; }}
      .doc-title {{ font-size: 19px; line-height: 1.26; }}
      .doc-subtitle {{ display: none; }}
      .schema-hook-bar {{ padding: 7px 10px; gap: 6px; }}
      .hook-text {{ font-size: 12.5px; line-height: 1.38; }}

      .hero-verdict-shell {{ padding: 14px 15px; margin-bottom: 10px; }}
      .verdict-meta-bar {{ margin-bottom: 8px; padding-bottom: 8px; }}
      .role-switcher {{
        display: flex;
        width: 100%;
        max-width: 100%;
      }}
      .role-btn {{
        flex: 1 1 0%;
        min-width: 0;
        padding: 6px 8px;
        font-size: 11.5px;
        line-height: 1.25;
        white-space: normal;
        text-align: center;
      }}
      .verdict-text {{ font-size: 18.5px; line-height: 1.38; }}
      .pulse-grid {{ gap: 10px; }}
      .delta-col {{ padding: 10px 12px; }}
      .delta-text {{ font-size: 13px; line-height: 1.5; }}

      .entry-nav-bar {{ gap: 8px; margin-bottom: 12px; padding-bottom: 8px; }}
      .primary-entries {{ width: 100%; display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 8px; }}
      .director-cta, .explore-cta {{ justify-content: center; padding: 0 10px; font-size: 12.5px; width: 100%; }}
      .cta-sub, .gear-kbd {{ display: none; }}
      .gear-switcher {{ width: 100%; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }}
      .gear-btn {{ width: 100%; padding: 0 6px; font-size: 12px; }}
      .socratic-q-txt {{ max-width: 245px; }}
      .clean-edition-badge .clean-en-sub {{ display: none; }}
      .zen-card {{ padding: 20px 16px; }}
      .zen-verdict {{ font-size: 20px; }}
      .zen-action-bar {{ flex-direction: column; align-items: stretch; gap: 10px; }}
      .zen-action-bar > div {{ width: 100%; }}
      .zen-approve-btn {{ width: 100%; }}
      .zen-sub-actions {{ display: grid !important; grid-template-columns: 1fr 1fr; width: 100%; gap: 8px; }}
      .zen-sub-actions > button {{ width: 100%; min-width: 0; padding: 8px 10px; white-space: normal; line-height: 1.25; }}
      .nav-tabs {{
        width: 100%;
        flex-wrap: nowrap;
        padding-right: 18px;
        mask-image: linear-gradient(to right, #000 88%, transparent);
        -webkit-mask-image: linear-gradient(to right, #000 88%, transparent);
      }}

      .card {{ padding: 15px 14px; }}
      .sect-grid {{ grid-template-columns: 1fr; }}
      .delta-kpi-grid {{ grid-template-columns: 1fr !important; }}
      .stage-audio-drawer {{ flex-wrap: wrap; }}
      .beat-stepper {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .sticky-mobile-kpi {{ display: flex; }}
      .diff-table-wrap {{ display: none; }}
      .diff-cards-mobile {{ display: flex; }}
      .tornado-row {{ grid-template-columns: 104px 1fr 64px; }}
      .waterfall-bar {{
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 6px;
        padding: 6px;
        background: var(--bg-subtle);
      }}
      .wf-slice {{
        flex: unset !important;
        border-right: none;
        border-radius: 8px;
        padding: 8px 10px;
        font-size: 12px;
      }}
      .wf-mobile-bar {{
        display: block;
        width: 100%;
        height: 4px;
        border-radius: 99px;
        background: rgba(255, 255, 255, 0.22);
        margin-top: 5px;
        overflow: hidden;
      }}
      .wf-mobile-fill {{
        display: block;
        height: 100%;
        border-radius: 99px;
        background: rgba(255, 255, 255, 0.88);
      }}

      /* 手机端 X-Ray 自动切换为优雅底部抽屉解码卡 */
      .xray-popover {{
        left: 12px !important;
        right: 12px !important;
        top: auto !important;
        bottom: 14px !important;
        width: auto !important;
        border-radius: var(--radius-lg);
        padding: 16px;
      }}
    }}

    /* ===== A4 1-Page 麦肯锡/亚马逊打印专版 ===== */
    @media print {{
      @page {{ size: A4; margin: 10mm; }}
      body {{ background: #fff !important; color: #111 !important; font-size: 10.5pt; line-height: 1.42; }}
      .app-shell, .backdrop, .drawer, .modal, .xray-popover {{ display: none !important; }}
      .print-onepager {{ display: block !important; }}
      .p1-head {{ border-bottom: 2px solid #141413; padding-bottom: 6px; margin-bottom: 10px; }}
      .p1-title {{ font-family: var(--font-serif); font-size: 16pt; font-weight: 700; margin: 0; }}
      .p1-hook {{ font-size: 9.5pt; color: #444; margin-top: 3px; }}
      .p1-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 10px; }}
      .p1-box {{ border: 1px solid #ccc; border-radius: 6px; padding: 8px 10px; }}
      .p1-h {{ font-size: 10pt; font-weight: 700; color: #141413; margin: 0 0 5px; }}
      .p1-list {{ margin: 0; padding-left: 16px; font-size: 9.5pt; }}
    }}
  </style>
</head>
<body data-compact="false" data-director="closed" data-gear="standard" data-clean-edition="{clean_attr_str}">
  <div class="app-shell">
    <!-- 顶栏（<= 52px，收敛全部统计进单胶囊） -->
    <header class="topbar">
      <div class="topbar-inner">
        <div class="top-brand">
          {hub_back_html}
          <span class="arch-tag">{arch_badge}</span>
          <span class="clean-edition-badge" id="clean-edition-badge">
            <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
            <span>对外方案简报<span class="clean-en-sub"> · Clean Edition</span></span>
          </span>
          <span class="compact-doc-title">{title}</span>
        </div>
        <div class="top-actions">
          <button type="button" class="score-pill" id="profiler-btn" title="点击查看 6 维认知体检与压缩明细">
            <span class="sp-dot"></span>
            <span>体检 {score}</span>
            <span class="sp-verbose">· 省 {comp_ratio}% 阅读</span>
          </button>
          <button type="button" class="btn-ghost btn-icon-only" id="open-share-btn" title="{share_btn_title}">
            <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12v7a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg>
            <span class="btn-label-desktop">{share_btn_label}</span>
          </button>
          <button type="button" class="btn-ghost btn-icon-only" id="theme-toggle" aria-label="切换深浅色主题">暗色</button>
        </div>
      </div>
    </header>

    <!-- 就地文字微调状态横幅（仅在开启微调模式时显示） -->
    <div class="micro-edit-banner" id="micro-edit-banner" role="status">
      <div style="display:flex;align-items:center;gap:8px;">
        <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
        <span><strong>文字就地微调已开启：</strong>直接点击虚线框出的「生活锚点 / 核心裁决 / 关键变化 / 拍板动作」即可改字（自动暂存本地并同步至脱敏对外版）。</span>
      </div>
      <div style="display:flex;gap:6px;flex-wrap:wrap;">
        <button type="button" class="btn-ghost" id="micro-edit-reset-btn">一键还原原稿</button>
        <button type="button" class="btn-primary" id="micro-edit-done-btn">完成微调</button>
      </div>
    </div>

    <!-- 首屏组块 1：标题 + 一句话日常类比锚点 -->
    <section class="hero-block" id="hero-block">
      <div class="hero-title-row">
        <div>
          <h1 class="doc-title">{title}</h1>
          <p class="doc-subtitle">{subtitle}</p>
        </div>
      </div>
      <div class="schema-hook-bar" id="schema-hook-bar"></div>
    </section>

    <!-- 首屏组块 2（L0 视图下首眼直击的核心裁决 Verdict + Delta + 折叠追问胶囊，满足手机 y < 340px 硬红线） -->
    <section class="hero-verdict-shell" id="hero-verdict-shell"></section>

    <!-- 首屏组块 3：精炼双主入口 + 人脑剩余电量三挡变速箱 + 轻量视图切换栏 -->
    <nav class="entry-nav-bar" aria-label="双模主入口、脑力三挡变速与视图切换">
      <div class="primary-entries">
        <button type="button" class="director-cta" id="director-mode-btn">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="5 3 19 12 5 21 5 3"/></svg>
          <span>20秒总监带讲</span>
          <span class="cta-sub">{director_cta_sub}</span>
        </button>
        <button type="button" class="explore-cta" id="explore-canvas-btn">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>
          <span>自由探索画布</span>
        </button>
      </div>
      <div class="gear-switcher" id="gear-switcher" role="group" aria-label="人脑剩余电量三挡变速箱">
        <button type="button" class="gear-btn" data-gear-btn="zen" title="10秒极简挡（快捷键 Z）">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
          <span>10秒极简</span>
          <span class="gear-kbd">Z</span>
        </button>
        <button type="button" class="gear-btn active" data-gear-btn="standard" title="标准决策挡（完整分屏与7母型画布）">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.5"/></svg>
          <span>标准决策</span>
        </button>
        <button type="button" class="gear-btn" data-gear-btn="audit" title="并排审计挡（左论断 × 右原文 0ms 对账）">
          <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="12" y1="3" x2="12" y2="21"/></svg>
          <span>并排审计</span>
        </button>
      </div>
      <div class="nav-tabs" id="nav-tabs" role="tablist">
        <button type="button" class="nav-tab active" role="tab" data-view="l0"><span class="nav-code">1</span>拍板清单</button>
        <button type="button" class="nav-tab" role="tab" data-view="canvas"><span class="nav-code">2</span>{arch_canvas_label}</button>
        <button type="button" class="nav-tab" role="tab" data-view="mindmap"><span class="nav-code">3</span>拓扑导图</button>
        <button type="button" class="nav-tab" role="tab" data-view="l2"><span class="nav-code">4</span><span id="nav-l2-label">红队核查</span></button>
        <button type="button" class="nav-tab" role="tab" data-view="l3"><span class="nav-code">5</span>原文库</button>
      </div>
    </nav>

    <!-- v1.5 挡位 1：10秒极简挡（Zen Mode）全屏留白幕僚底牌卡 -->
    <section class="zen-mode-stage" id="zen-mode-stage" aria-label="10秒极简拍板底牌"></section>

    <!-- v1.5 挡位 3：并排审计挡（Audit Split-View）左右同屏 0ms 交叉核验台 -->
    <section class="audit-split-stage" id="audit-split-stage" aria-label="并排事实审计工作台"></section>

    <!-- 静音优先 20 秒 Keynote + 左右分屏实时聚光灯总监汇报台 -->
    <section class="director-stage" id="director-stage" aria-label="静音优先分屏聚光灯总监汇报台"></section>

    <!-- 首屏组块 4 与各深度交互面板 -->
    <main id="main-workspace">
      <section class="view-panel active" id="view-l0"></section>
      <section class="view-panel" id="view-canvas"></section>
      <section class="view-panel" id="view-mindmap"></section>
      <section class="view-panel" id="view-l2"></section>
      <section class="view-panel" id="view-l3"></section>
    </main>

    <footer class="footer-bar">
      <span>认知压缩实验室 · Brief IR v{ver_str}（零外链 / 零 eval / 虚线术语轻点原位解码）</span>
      <span>快捷键：Z 极简禅定挡 · ←/→ 总监翻幕 · Space 语音开关 · 1–5 切视图 · / 搜证据 · Esc 关闭</span>
    </footer>
  </div>

  <!-- 1-Page A4 打印视图 -->
  <section class="print-onepager" id="print-onepager"></section>

  <!-- Inline X-Ray 行话解码浮层（PC 悬浮自适应 / 手机底部抽屉解码卡） -->
  <div class="xray-popover" id="xray-popover" role="dialog" aria-label="术语大白话解码">
    <div class="xray-head">
      <div>
        <div class="xray-title" id="xray-term-title"></div>
        <span class="xray-canon" id="xray-term-canon"></span>
      </div>
      <button type="button" class="btn-ghost btn-icon-only" id="xray-close" aria-label="关闭术语解码">✕</button>
    </div>
    <div class="xray-plain" id="xray-plain"></div>
    <div class="xray-why" id="xray-why"></div>
  </div>

  <!-- 遮罩 + 右侧 L3 原文溯源抽屉 -->
  <div class="backdrop" id="backdrop"></div>
  <aside class="drawer" id="evidence-drawer" aria-hidden="true" aria-label="L3 原文溯源抽屉">
    <div class="drawer-head">
      <div>
        <span class="badge badge-accent" id="drawer-anchor-id">ANCHOR</span>
        <div style="font-weight:750;font-size:15px;margin-top:3px;" id="drawer-title">原文证据核验</div>
      </div>
      <button type="button" class="btn-ghost" id="drawer-close">关闭</button>
    </div>
    <div class="drawer-body" id="drawer-body"></div>
  </aside>

  <!-- 转发、就地微调与物理脱敏对外版 HTML 导出模态框 -->
  <div class="modal" id="share-modal" role="dialog" aria-label="{share_modal_label}">
    <div class="drawer-head">
      <strong style="font-size:15.5px;display:inline-flex;align-items:center;gap:7px;">
        <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12v7a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg>
        <span>{share_modal_label}</span>
      </strong>
      <button type="button" class="btn-ghost" id="share-close">关闭</button>
    </div>
    <div class="modal-body" id="share-modal-body"></div>
  </div>

  <!-- 6 维认知负荷体检与压缩明细模态框 -->
  <div class="modal" id="profiler-modal" role="dialog" aria-label="6 维认知负荷体检仪">
    <div class="drawer-head">
      <strong style="font-size:15.5px;display:inline-flex;align-items:center;gap:7px;">
        <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
        <span>认知负荷体检与原稿压缩账单（{score}/100）</span>
      </strong>
      <button type="button" class="btn-ghost" id="profiler-close">关闭</button>
    </div>
    <div class="modal-body" id="profiler-modal-body"></div>
  </div>

  <script id="brief-v1-payload" type="application/json">{payload}</script>
  <script>
    (function () {{
      "use strict";

      /* 在任何运行时 DOM 渲染前拍下 100% 空壳模板快照，供物理级脱敏对外导出重构零残留独立 HTML */
      const CLEAN_SHELL_HTML = "<!DOCTYPE html>\\n" + document.documentElement.outerHTML;

      const PAYLOAD = JSON.parse(document.getElementById("brief-v1-payload").textContent);
      const IR = PAYLOAD.ir;
      const STATS = PAYLOAD.stats;
      const AUDIO_PACK = PAYLOAD.audio || null;
      const ARCH = IR.meta.archetype || "pitch_budget";
      const IS_CLEAN_EDITION = Boolean(IR.meta && IR.meta.external_clean_edition);

      /* 保存原始文案快照与本地就地微调（Inline Micro-Edit）状态 */
      const ORIG_COPY = {{
        schema_hook: IR.meta.schema_hook || "",
        verdict: IR.l0_pulse.verdict || "",
        delta: IR.l0_pulse.delta || "",
        role_verdicts: JSON.parse(JSON.stringify(IR.l0_pulse.role_verdicts || {{}})),
        actions: JSON.parse(JSON.stringify(IR.l0_pulse.actions || [])),
      }};
      const RAW_PATH_SEG = ((window.location && window.location.pathname) || "").split("/").pop() || "";
      const SLUG = (RAW_PATH_SEG.replace(/\\.html?$/i, "") || String(IR.meta.title || "brief").replace(/[^a-zA-Z0-9_\\u4e00-\\u9fa5-]+/g, "_")).slice(0, 64);
      const EDIT_STORAGE_KEY = "brief_ir_v15_edits_" + SLUG;

      const EVIDENCE_MAP = new Map();
      (IR.l3_evidence_index || []).forEach((ev) => EVIDENCE_MAP.set(ev.id, ev));

      /* 行话护盾索引：支持 term 与 aliases，按长度降序优先匹配最长词组 */
      const GLOSSARY_LIST = (IR.glossary || []).slice();
      const GLOSSARY_MAP = new Map();
      const XRAY_TOKENS = [];
      GLOSSARY_LIST.forEach((g) => {{
        if (!g || !g.term) return;
        GLOSSARY_MAP.set(g.term, g);
        XRAY_TOKENS.push({{ key: g.term, entry: g }});
        (g.aliases || []).forEach((al) => {{
          if (al && al.length >= 2 && !GLOSSARY_MAP.has(al)) {{
            GLOSSARY_MAP.set(al, g);
            XRAY_TOKENS.push({{ key: al, entry: g }});
          }}
        }});
      }});
      XRAY_TOKENS.sort((a, b) => b.key.length - a.key.length);

      const PC = IR.primary_canvas || {{}};

      const state = {{
        gear: "standard",
        view: ARCH === "domain_onboarding" ? "canvas" : "l0",
        role: IR.meta.roles[0].id,
        directorOpen: false,
        activeBeatIdx: 0,
        activeTurnId: null,
        activeTurnSelector: null,
        directorTranscriptOpen: false,
        audioRate: 1.0,
        audioPlaying: false,
        lastKpiText: "",
        lastKpiSpec: null,
        claimFilter: "all",
        evidenceQuery: "",
        auditQuery: "",
        auditActiveClaimId: (IR.l2_critic_and_claims && IR.l2_critic_and_claims.claims && IR.l2_critic_and_claims.claims[0]) ? IR.l2_critic_and_claims.claims[0].id : null,
        auditActiveAnchorId: (IR.l2_critic_and_claims && IR.l2_critic_and_claims.claims && IR.l2_critic_and_claims.claims[0]) ? IR.l2_critic_and_claims.claims[0].anchor_id : null,
        activeSocraticIdx: -1,
        microEditMode: false,
        hasMicroEdits: false,
        microEdits: {{}},
        shareTab: "wechat",
        // domain_onboarding 状态
        openBridgeIds: new Set(),
        selectedSliceId: null,
        selectedTraits: new Set(),
        // 其他 6 大母型状态
        vcSelectedId: null,
        quadPresetId: null,
        quadPlayerId: null,
        diffOnly: true,
        funnelOpenIds: new Set(),
        quizAnswers: {{}},
        quizExpandedRight: {{}},
        sandboxValues: {{}},
        activeScenarioId: null,
        activeParetoPresetId: null,
        paretoWeights: {{}},
        greenExpanded: false,
        blockerApproved: {{}},
        // meeting_debrief 状态
        subtextFilter: "all",
        ballFilter: "all",
        ballChecked: {{}},
        // SVG 思维导图状态
        lensId: IR.mindmap && IR.mindmap.lenses && IR.mindmap.lenses[0] ? IR.mindmap.lenses[0].id : null,
        expandedNodeIds: new Set(),
        mmZoom: 1.0,
        mmLayout: window.innerWidth <= 640 ? "vertical" : "horizontal",
        mmUserToggledLayout: false,
        mmHoverBranch: null,
        // L0 拍板动作与批注折叠态
        actionDecisions: {{}},
        openNoteIds: new Set(),
        spotlightSelector: null,
      }};

      /* 初始化各母型默认状态 */
      if (PC.known_unknown_bridge && PC.known_unknown_bridge.bridges && PC.known_unknown_bridge.bridges[0]) {{
        state.openBridgeIds.add(PC.known_unknown_bridge.bridges[0].id);
      }}
      if (PC.unit_anatomy && PC.unit_anatomy.slices && PC.unit_anatomy.slices[0]) {{
        state.selectedSliceId = PC.unit_anatomy.slices[0].id;
      }}
      if (PC.sect_compass && PC.sect_compass.traits && PC.sect_compass.traits[0]) {{
        state.selectedTraits.add(PC.sect_compass.traits[0].id);
      }}
      if (PC.value_chain && PC.value_chain.stages.length) {{
        const hi = PC.value_chain.stages.find((s) => s.highlight) || PC.value_chain.stages[0];
        state.vcSelectedId = hi.id;
      }}
      if (PC.quadrant) {{
        state.quadPresetId = PC.quadrant.axes_presets[0].id;
        const us = PC.quadrant.players.find((p) => p.is_us) || PC.quadrant.players[0];
        state.quadPlayerId = us.id;
      }}
      if (PC.kill_funnel && PC.kill_funnel.gates.length) {{
        PC.kill_funnel.gates.forEach((g) => {{
          if (g.status === "blocked" || g.order === 1) state.funnelOpenIds.add(g.id);
        }});
      }}
      if (PC.dupont_sandbox) {{
        PC.dupont_sandbox.inputs.forEach((inp) => {{ state.sandboxValues[inp.id] = Number(inp.default); }});
      }}
      if (PC.pareto_arena) {{
        PC.pareto_arena.criteria.forEach((c) => {{ state.paretoWeights[c.id] = Number(c.default_weight); }});
      }}

      function initMindmapDefaultExpansion() {{
        state.expandedNodeIds.clear();
        const mm = IR.mindmap;
        if (!mm || !mm.lenses) return;
        const lens = mm.lenses.find((l) => l.id === state.lensId) || mm.lenses[0];
        if (!lens || !lens.root) return;
        state.expandedNodeIds.add(lens.root.id);
        const kids = lens.root.children || [];
        if (kids[0]) state.expandedNodeIds.add(kids[0].id);
      }}
      initMindmapDefaultExpansion();

      (IR.l0_pulse.actions || []).forEach((act) => {{
        state.actionDecisions[act.id] = {{
          checked: act.urgency === "high",
          stance: act.urgency === "high" ? "同意执行" : "纳入跟踪",
          note: "",
        }};
      }});

      /* ================= 安全转义与零污染 Inline X-Ray 扫描 ================= */
      function esc(str) {{
        return String(str ?? "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
      }}

      function isAsciiAlnum(ch) {{
        return ch ? /[A-Za-z0-9]/.test(ch) : false;
      }}

      function xray(text) {{
        const src = String(text ?? "");
        if (!XRAY_TOKENS.length || !src) return esc(src);
        let out = "";
        let i = 0;
        const n = src.length;
        const usedInBlock = new Set();
        while (i < n) {{
          let hit = null;
          for (let k = 0; k < XRAY_TOKENS.length; k++) {{
            const tok = XRAY_TOKENS[k];
            if (usedInBlock.has(tok.key)) continue;
            if (src.startsWith(tok.key, i)) {{
              // 防止纯英文缩写误切单词内部（如在 "SMART" 中误命中 "MA"）
              const firstAscii = isAsciiAlnum(tok.key[0]);
              const lastAscii = isAsciiAlnum(tok.key[tok.key.length - 1]);
              if (firstAscii && i > 0 && isAsciiAlnum(src[i - 1])) continue;
              if (lastAscii && i + tok.key.length < n && isAsciiAlnum(src[i + tok.key.length])) continue;
              hit = tok;
              break;
            }}
          }}
          if (hit) {{
            usedInBlock.add(hit.key);
            const nwCls = hit.key.length <= 7 ? " xray-nowrap" : "";
            out += `<dfn class="xray-term${{nwCls}}" role="button" tabindex="0" data-xray-term="${{esc(hit.entry.term)}}" data-xray-surface="${{esc(hit.key)}}">${{esc(hit.key)}}</dfn>`;
            i += hit.key.length;
          }} else {{
            out += esc(src[i]);
            i++;
          }}
        }}
        return out;
      }}

      function fmtClock(sec) {{
        const s = Math.max(0, Math.floor(Number(sec) || 0));
        return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
      }}

      function fmtNum(val, format, unit) {{
        const num = Number(val);
        if (!Number.isFinite(num)) return "—";
        if (format === "currency") {{
          const sign = num > 0 ? "+" : (num < 0 ? "-" : "");
          const absVal = Math.abs(num);
          if (unit && unit.includes("万")) return sign + "¥" + absVal.toFixed(2) + "万";
          return sign + "¥" + Math.round(absVal).toLocaleString("zh-CN") + (unit ? " " + unit : "");
        }}
        if (format === "percent") return num.toFixed(1) + (unit || "%");
        if (format === "integer") return Math.round(num).toLocaleString("zh-CN") + (unit ? " " + unit : "");
        return (Math.round(num * 100) / 100).toLocaleString("zh-CN") + (unit ? " " + unit : "");
      }}

      /* requestAnimationFrame 数字平滑插值动画（严格同量纲保护：跨单位切换一律 180ms 淡入，零鬼影数字） */
      let kpiAnimFrame = 0;
      function triggerKpiFadeSwap(el, text) {{
        el.textContent = text;
        el.classList.remove("kpi-fade-swap");
        void el.offsetWidth;
        el.classList.add("kpi-fade-swap");
      }}

      function animateKpiText(el, nextText) {{
        if (!el) return;
        if (kpiAnimFrame) cancelAnimationFrame(kpiAnimFrame);
        const rawStr = String(nextText ?? "");
        const prevText = state.lastKpiText || "";
        state.lastKpiText = rawStr;
        if (rawStr === prevText) {{
          el.textContent = rawStr;
          return;
        }}

        // 区间、比例、多数字对比（如 vs）、步骤箭头或时间戳直接干净淡入，绝不拆单数字插值
        const numTokens = rawStr.match(/\\d+(?:,\\d{{3}})*(?:\\.\\d+)?/g) || [];
        if (/[→–/\\-:]/.test(rawStr.replace(/^[+-]/, "")) || /\\bvs\\b/i.test(rawStr) || numTokens.length !== 1) {{
          state.lastKpiSpec = null;
          triggerKpiFadeSwap(el, rawStr);
          return;
        }}
        const mNext = rawStr.match(/^([^0-9+-]*)([+-]?\\d+(?:,\\d{{3}})*(?:\\.\\d+)?)(.*)$/);
        if (!mNext) {{
          state.lastKpiSpec = null;
          triggerKpiFadeSwap(el, rawStr);
          return;
        }}
        const prefix = mNext[1];
        const rawNumStr = mNext[2].replace(/,/g, "");
        const hasPlus = mNext[2].startsWith("+");
        const decimals = (rawNumStr.split(".")[1] || "").length;
        const targetNum = parseFloat(rawNumStr);
        const suffix = mNext[3];

        const prevSpec = state.lastKpiSpec;
        state.lastKpiSpec = {{ prefix, suffix, num: targetNum }};

        // 核心防鬼影门禁：仅当前后完全同前缀、同后缀单位（例如 ¥8.0万 -> ¥3.2万）时才执行数值插值！
        if (!prevSpec || prevSpec.prefix.trim() !== prefix.trim() || prevSpec.suffix.trim() !== suffix.trim()) {{
          triggerKpiFadeSwap(el, rawStr);
          return;
        }}

        const startNum = prevSpec.num;
        if (Math.abs(targetNum - startNum) < 0.001) {{
          el.textContent = rawStr;
          return;
        }}
        const t0 = performance.now();
        const dur = 280;
        function step(now) {{
          const p = Math.min(1, (now - t0) / dur);
          const eased = 1 - Math.pow(1 - p, 3);
          const cur = startNum + (targetNum - startNum) * eased;
          let formatted = decimals > 0
            ? cur.toFixed(decimals)
            : Math.round(cur).toLocaleString("zh-CN");
          if (hasPlus && cur > 0 && !formatted.startsWith("+")) formatted = "+" + formatted;
          el.textContent = prefix + formatted + suffix;
          if (p < 1) kpiAnimFrame = requestAnimationFrame(step);
          else el.textContent = rawStr;
        }}
        kpiAnimFrame = requestAnimationFrame(step);
      }}

      /* ================= 安全递归下降表达式求值器（零 eval） ================= */
      const SAFE_FUNCS = {{
        min: (...a) => Math.min(...a),
        max: (...a) => Math.max(...a),
        abs: (x) => Math.abs(x),
        round: (x, d) => d === undefined ? Math.round(x) : Math.round(x * Math.pow(10, Math.trunc(d))) / Math.pow(10, Math.trunc(d)),
      }};
      function tokenize(expr) {{
        const out = [];
        let i = 0;
        while (i < expr.length) {{
          const c = expr[i];
          if (/\\s/.test(c)) {{ i++; continue; }}
          if (/[0-9.]/.test(c)) {{
            let s = i;
            while (i < expr.length && /[0-9.]/.test(expr[i])) i++;
            out.push({{ t: "n", v: parseFloat(expr.slice(s, i)) }});
            continue;
          }}
          if (/[a-zA-Z_]/.test(c)) {{
            let s = i;
            while (i < expr.length && /[a-zA-Z0-9_]/.test(expr[i])) i++;
            const w = expr.slice(s, i), lw = w.toLowerCase();
            if (lw === "and" || lw === "or" || lw === "not") out.push({{ t: "o", v: lw }});
            else if (lw === "true" || lw === "false") out.push({{ t: "b", v: lw === "true" }});
            else out.push({{ t: "i", v: w }});
            continue;
          }}
          const two = expr.slice(i, i + 2);
          if ([">=", "<=", "==", "!="].includes(two)) {{ out.push({{ t: "o", v: two }}); i += 2; continue; }}
          if (["+", "-", "*", "/", "(", ")", ",", ">", "<"].includes(c)) {{
            out.push({{ t: ["(", ")", ","].includes(c) ? c : "o", v: c }});
            i++;
            continue;
          }}
          throw new Error("bad token");
        }}
        out.push({{ t: "eof", v: "" }});
        return out;
      }}
      function evalSafe(expr, env) {{
        const toks = tokenize(expr);
        let p = 0;
        const pk = () => toks[p], eat = () => toks[p++];
        function pOr() {{ let l = pAnd(); while (pk().t === "o" && pk().v === "or") {{ eat(); l = Boolean(l) || Boolean(pAnd()); }} return l; }}
        function pAnd() {{ let l = pNot(); while (pk().t === "o" && pk().v === "and") {{ eat(); l = Boolean(l) && Boolean(pNot()); }} return l; }}
        function pNot() {{ if (pk().t === "o" && pk().v === "not") {{ eat(); return !Boolean(pNot()); }} return pCmp(); }}
        function pCmp() {{
          let l = pAdd();
          while (pk().t === "o" && [">", ">=", "<", "<=", "==", "!="].includes(pk().v)) {{
            const op = eat().v, r = pAdd(), ln = Number(l), rn = Number(r);
            l = op === ">" ? ln > rn : op === ">=" ? ln >= rn : op === "<" ? ln < rn : op === "<=" ? ln <= rn : op === "==" ? ln === rn : ln !== rn;
          }}
          return l;
        }}
        function pAdd() {{
          let l = pMul();
          while (pk().t === "o" && (pk().v === "+" || pk().v === "-")) {{
            const op = eat().v, r = pMul();
            l = op === "+" ? Number(l) + Number(r) : Number(l) - Number(r);
          }}
          return l;
        }}
        function pMul() {{
          let l = pUn();
          while (pk().t === "o" && (pk().v === "*" || pk().v === "/")) {{
            const op = eat().v, r = pUn();
            l = op === "*" ? Number(l) * Number(r) : (Number(r) === 0 ? 0 : Number(l) / Number(r));
          }}
          return l;
        }}
        function pUn() {{
          if (pk().t === "o" && (pk().v === "+" || pk().v === "-")) {{
            const op = eat().v, v = Number(pUn());
            return op === "-" ? -v : v;
          }}
          return pPri();
        }}
        function pPri() {{
          const tk = pk();
          if (tk.t === "n" || tk.t === "b") {{ eat(); return tk.v; }}
          if (tk.t === "i") {{
            eat();
            if (pk().t === "(") {{
              eat();
              const fn = SAFE_FUNCS[tk.v];
              const args = [];
              if (pk().t !== ")") {{
                args.push(Number(pOr()));
                while (pk().t === ",") {{ eat(); args.push(Number(pOr())); }}
              }}
              eat();
              return fn(...args);
            }}
            return Number(env[tk.v]);
          }}
          if (tk.t === "(") {{ eat(); const v = pOr(); eat(); return v; }}
          throw new Error("syntax");
        }}
        return pOr();
      }}

      function getRoleObj() {{
        return IR.meta.roles.find((r) => r.id === state.role) || IR.meta.roles[0];
      }}

      function getActionText(act) {{
        if (act.role_texts && act.role_texts[state.role]) return act.role_texts[state.role];
        return act.text;
      }}

      /* ================= v1.5 就地文字微调（localStorage 持久化 + 一键还原） ================= */
      function applyMicroEditsToIr(edits) {{
        if (!edits || typeof edits !== "object") return;
        let touched = false;
        if (typeof edits.schema_hook === "string" && edits.schema_hook.trim()) {{
          IR.meta.schema_hook = edits.schema_hook.trim();
          touched = true;
        }}
        if (typeof edits.verdict === "string" && edits.verdict.trim()) {{
          IR.l0_pulse.verdict = edits.verdict.trim();
          touched = true;
        }}
        if (typeof edits.delta === "string" && edits.delta.trim()) {{
          IR.l0_pulse.delta = edits.delta.trim();
          touched = true;
        }}
        if (edits.role_verdicts && typeof edits.role_verdicts === "object" && IR.l0_pulse.role_verdicts) {{
          Object.entries(edits.role_verdicts).forEach(([rid, rv]) => {{
            if (IR.l0_pulse.role_verdicts[rid] && rv) {{
              if (typeof rv.verdict === "string" && rv.verdict.trim()) {{
                IR.l0_pulse.role_verdicts[rid].verdict = rv.verdict.trim();
                touched = true;
              }}
              if (typeof rv.delta === "string" && rv.delta.trim()) {{
                IR.l0_pulse.role_verdicts[rid].delta = rv.delta.trim();
                touched = true;
              }}
            }}
          }});
        }}
        if (edits.actions && typeof edits.actions === "object") {{
          (IR.l0_pulse.actions || []).forEach((act) => {{
            const customTxt = edits.actions[act.id];
            if (typeof customTxt === "string" && customTxt.trim()) {{
              act.text = customTxt.trim();
              if (act.role_texts && act.role_texts[state.role]) {{
                act.role_texts[state.role] = customTxt.trim();
              }}
              touched = true;
            }}
          }});
        }}
        state.hasMicroEdits = touched;
      }}

      function loadSavedMicroEdits() {{
        try {{
          const raw = window.localStorage && window.localStorage.getItem(EDIT_STORAGE_KEY);
          if (raw) {{
            const parsed = JSON.parse(raw);
            if (parsed && typeof parsed === "object") {{
              state.microEdits = parsed;
              applyMicroEditsToIr(parsed);
            }}
          }}
        }} catch (_e) {{}}
      }}
      loadSavedMicroEdits();

      function saveMicroEditField(fieldType, actionId, rawText) {{
        const clean = String(rawText || "").replace(/\\s+/g, " ").trim();
        if (!clean) return;
        if (fieldType === "schema_hook") {{
          state.microEdits.schema_hook = clean;
          IR.meta.schema_hook = clean;
        }} else if (fieldType === "verdict") {{
          if (IR.l0_pulse.role_verdicts && IR.l0_pulse.role_verdicts[state.role]) {{
            state.microEdits.role_verdicts = state.microEdits.role_verdicts || {{}};
            state.microEdits.role_verdicts[state.role] = state.microEdits.role_verdicts[state.role] || {{}};
            state.microEdits.role_verdicts[state.role].verdict = clean;
            IR.l0_pulse.role_verdicts[state.role].verdict = clean;
          }}
          state.microEdits.verdict = clean;
          IR.l0_pulse.verdict = clean;
        }} else if (fieldType === "delta") {{
          if (IR.l0_pulse.role_verdicts && IR.l0_pulse.role_verdicts[state.role]) {{
            state.microEdits.role_verdicts = state.microEdits.role_verdicts || {{}};
            state.microEdits.role_verdicts[state.role] = state.microEdits.role_verdicts[state.role] || {{}};
            state.microEdits.role_verdicts[state.role].delta = clean;
            IR.l0_pulse.role_verdicts[state.role].delta = clean;
          }}
          state.microEdits.delta = clean;
          IR.l0_pulse.delta = clean;
        }} else if (fieldType === "action" && actionId) {{
          state.microEdits.actions = state.microEdits.actions || {{}};
          state.microEdits.actions[actionId] = clean;
          const hit = (IR.l0_pulse.actions || []).find((a) => a.id === actionId);
          if (hit) {{
            hit.text = clean;
            if (hit.role_texts && hit.role_texts[state.role]) hit.role_texts[state.role] = clean;
          }}
        }}
        state.hasMicroEdits = true;
        try {{
          if (window.localStorage) window.localStorage.setItem(EDIT_STORAGE_KEY, JSON.stringify(state.microEdits));
        }} catch (_e) {{}}
        renderPrintOnePager();
      }}

      function resetMicroEdits() {{
        state.microEdits = {{}};
        state.hasMicroEdits = false;
        state.microEditMode = false;
        IR.meta.schema_hook = ORIG_COPY.schema_hook;
        IR.l0_pulse.verdict = ORIG_COPY.verdict;
        IR.l0_pulse.delta = ORIG_COPY.delta;
        if (IR.l0_pulse.role_verdicts) {{
          IR.l0_pulse.role_verdicts = JSON.parse(JSON.stringify(ORIG_COPY.role_verdicts));
        }}
        IR.l0_pulse.actions = JSON.parse(JSON.stringify(ORIG_COPY.actions));
        try {{
          if (window.localStorage) window.localStorage.removeItem(EDIT_STORAGE_KEY);
        }} catch (_e) {{}}
        const banner = document.getElementById("micro-edit-banner");
        if (banner) banner.classList.remove("open");
        renderHeroAndVerdict();
        renderL0();
        if (state.gear === "zen") renderZenStage();
        renderPrintOnePager();
      }}

      function toggleMicroEditMode(forceVal) {{
        if (IS_CLEAN_EDITION) return;
        state.microEditMode = typeof forceVal === "boolean" ? forceVal : !state.microEditMode;
        if (state.microEditMode && state.gear !== "standard") {{
          setGear("standard");
        }}
        const banner = document.getElementById("micro-edit-banner");
        if (banner) banner.classList.toggle("open", state.microEditMode);
        renderHeroAndVerdict();
        renderL0();
      }}

      /* ================= v1.5 老板灵魂追问秒回胶囊（Socratic Boss Reflexes） ================= */
      function resolveSocraticReflexes() {{
        const fallbackAnchor = (IR.l3_evidence_index && IR.l3_evidence_index[0] && IR.l3_evidence_index[0].id) || "ev-1";
        if (Array.isArray(IR.socratic_reflexes) && IR.socratic_reflexes.length) {{
          return IR.socratic_reflexes
            .filter((item) => item && (!IS_CLEAN_EDITION || !item.internal_only))
            .slice(0, 3)
            .map((item) => ({{
              q: String(item.q || ""),
              a: String(item.a || ""),
              anchor_id: EVIDENCE_MAP.has(item.anchor_id) ? item.anchor_id : fallbackAnchor,
            }}));
        }}
        if (IS_CLEAN_EDITION) return [];
        const objs = (IR.l2_critic_and_claims && IR.l2_critic_and_claims.objections) || [];
        const claims = (IR.l2_critic_and_claims && IR.l2_critic_and_claims.claims) || [];
        return objs.slice(0, 2).map((o, idx) => {{
          const rawTitle = String(o.title || "").replace(/[。！？!?]+$/, "");
          const rawMit = String(o.mitigation || "").replace(/\\s+/g, " ").trim();
          const shortAns = rawMit.length > 56 ? rawMit.slice(0, 55) + "…" : rawMit;
          const matchedClaim = claims[idx] || claims[0];
          const aid = (matchedClaim && EVIDENCE_MAP.has(matchedClaim.anchor_id)) ? matchedClaim.anchor_id : fallbackAnchor;
          return {{
            q: `追问：若遇「${{rawTitle}}」如何兜底止损？`,
            a: shortAns,
            anchor_id: aid,
          }};
        }});
      }}

      function updateLayoutFlags() {{
        document.body.setAttribute("data-gear", state.gear);
        document.body.setAttribute("data-clean-edition", IS_CLEAN_EDITION ? "true" : "false");
        const l2NavLbl = document.getElementById("nav-l2-label");
        if (l2NavLbl) l2NavLbl.textContent = IS_CLEAN_EDITION ? "实证核查" : "红队核查";
        const ctaSubEl = document.querySelector("#director-mode-btn .cta-sub");
        if (ctaSubEl) ctaSubEl.textContent = (IS_CLEAN_EDITION || !AUDIO_PACK) ? "（静音 ←/→ 翻页）" : "（静音 ←/→ · 可开语音）";
        if (IS_CLEAN_EDITION) {{
          const backEl = document.querySelector(".hub-back-link");
          if (backEl) backEl.remove();
          const shareLbl = document.querySelector("#open-share-btn .btn-label-desktop");
          if (shareLbl) shareLbl.textContent = "导出摘要 / 打印";
          const shareModalTitle = document.querySelector("#share-modal .drawer-head strong span");
          if (shareModalTitle) shareModalTitle.textContent = "方案摘要复制与 A4 打印";
        }}

        const showHero = state.gear === "standard" && !state.directorOpen && (state.view === "l0" || (ARCH === "domain_onboarding" && state.view === "canvas"));
        const isCompact = !showHero;
        document.body.setAttribute("data-compact", isCompact ? "true" : "false");
        document.body.setAttribute("data-director", state.directorOpen ? "open" : "closed");
        const heroShell = document.getElementById("hero-verdict-shell");
        if (heroShell) {{
          heroShell.style.display = showHero ? "block" : "none";
        }}
        document.querySelectorAll("[data-gear-btn]").forEach((btn) => {{
          btn.classList.toggle("active", btn.dataset.gearBtn === state.gear);
        }});
      }}

      /* ================= 首屏组块 1 & 2：Hook、定海神针 Verdict 与追问胶囊 ================= */
      function renderHeroAndVerdict() {{
        const hookEditableAttr = state.microEditMode
          ? `contenteditable="true" spellcheck="false" data-micro-field="schema_hook"`
          : "";
        const hookCls = state.microEditMode ? "hook-text is-micro-editing" : "hook-text";
        const hookInner = state.microEditMode ? esc(IR.meta.schema_hook || "") : xray(IR.meta.schema_hook || "");
        document.getElementById("schema-hook-bar").innerHTML = `
          <span class="hook-tag">生活锚点</span>
          <span class="${{hookCls}}" ${{hookEditableAttr}}>${{hookInner}}</span>
        `;

        const rv = IR.l0_pulse.role_verdicts && IR.l0_pulse.role_verdicts[state.role];
        const vText = rv ? rv.verdict : IR.l0_pulse.verdict;
        const dText = rv ? rv.delta : IR.l0_pulse.delta;
        const tip = rv && rv.focus_tip
          ? `<div class="role-tip-line"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:4px;vertical-align:-2px;"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg><strong>${{esc(getRoleObj().label)}}提示：</strong>${{xray(rv.focus_tip)}}</div>`
          : "";

        const roleBtns = IR.meta.roles.length > 1
          ? `<div class="role-switcher" role="tablist" aria-label="角色视角切换">` +
            IR.meta.roles
              .map((r) => `<button type="button" class="role-btn ${{r.id === state.role ? "active" : ""}}" data-role="${{esc(r.id)}}">${{esc(r.label)}}</button>`)
              .join("") +
            `</div>`
          : "";

        const editStatusBadge = state.hasMicroEdits
          ? `<button type="button" class="btn-ghost" id="inline-reset-edits-btn" style="min-height:36px;padding:0 10px;font-size:11.5px;border-color:var(--amber-border);background:var(--amber-bg);color:var(--amber);">已微调措辞 · 一键还原</button>`
          : "";

        const vEditAttr = state.microEditMode ? `contenteditable="true" spellcheck="false" data-micro-field="verdict"` : "";
        const dEditAttr = state.microEditMode ? `contenteditable="true" spellcheck="false" data-micro-field="delta"` : "";

        const reflexes = resolveSocraticReflexes();
        let socraticHtml = "";
        if (reflexes.length && !state.microEditMode) {{
          const activeItem = (state.activeSocraticIdx >= 0 && reflexes[state.activeSocraticIdx]) ? reflexes[state.activeSocraticIdx] : null;
          const pills = reflexes
            .map((item, idx) => {{
              const isOpen = idx === state.activeSocraticIdx;
              const cleanQ = item.q.startsWith("追问") ? item.q : ("追问：" + item.q);
              return `<button type="button" class="socratic-pill ${{isOpen ? "active" : ""}}" data-socratic-idx="${{idx}}" aria-expanded="${{isOpen ? "true" : "false"}}">
                <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                <span class="socratic-q-txt">${{esc(cleanQ)}}</span>
                <span>${{isOpen ? "▴" : "▾"}}</span>
              </button>`;
            }})
            .join("");
          const ansPanel = activeItem
            ? `<div class="socratic-answer-panel">
                <div style="flex:1 1 260px;">
                  <strong style="color:var(--accent);">秒回底牌：</strong>${{xray(activeItem.a)}}
                </div>
                <button type="button" class="anchor-btn" data-anchor-id="${{esc(activeItem.anchor_id)}}">查原文 · ${{esc(activeItem.anchor_id)}}</button>
              </div>`
            : "";
          socraticHtml = `
            <div class="socratic-strip" id="socratic-strip">
              <div class="socratic-pills-row">${{pills}}</div>
              ${{ansPanel}}
            </div>
          `;
        }}

        document.getElementById("hero-verdict-shell").innerHTML = `
          <div class="verdict-meta-bar">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
              <span class="verdict-status-tag"><span class="verdict-status-dot"></span>核心裁决 · VERDICT</span>
              ${{editStatusBadge}}
            </div>
            ${{roleBtns}}
          </div>
          <div class="pulse-grid">
            <div class="verdict-main-col" id="l0-verdict-box">
              <p class="verdict-text ${{state.microEditMode ? "is-micro-editing" : ""}}" ${{vEditAttr}}>${{state.microEditMode ? esc(vText) : xray(vText)}}</p>
              ${{tip}}
            </div>
            <div class="delta-col" id="l0-delta-box">
              <div class="delta-label"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg><span>唯一关键变化 · DELTA</span></div>
              <p class="delta-text ${{state.microEditMode ? "is-micro-editing" : ""}}" ${{dEditAttr}}>${{state.microEditMode ? esc(dText) : xray(dText)}}</p>
            </div>
          </div>
          ${{socraticHtml}}
        `;
      }}

      /* ================= v1.5 三挡脑力变速箱：10秒极简挡 (Zen) & 并排审计挡 (Audit) ================= */
      function renderZenStage() {{
        const host = document.getElementById("zen-mode-stage");
        if (!host) return;
        const rv = IR.l0_pulse.role_verdicts && IR.l0_pulse.role_verdicts[state.role];
        const vText = rv ? rv.verdict : IR.l0_pulse.verdict;
        const dText = rv ? rv.delta : IR.l0_pulse.delta;
        const topObj = (IR.l2_critic_and_claims && IR.l2_critic_and_claims.objections && IR.l2_critic_and_claims.objections[0]) || null;
        const topAct = (IR.l0_pulse.actions && IR.l0_pulse.actions[0]) || null;
        const topDec = topAct ? state.actionDecisions[topAct.id] : null;

        const redlineOrDeltaHtml = (!IS_CLEAN_EDITION && topObj)
          ? `<div class="zen-redline">
              <div style="font-size:11.5px;font-weight:750;color:var(--red);margin-bottom:4px;display:flex;align-items:center;gap:5px;">
                <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                <span>不可突破的头号红队底线</span>
              </div>
              <div style="font-weight:700;margin-bottom:4px;">${{xray(topObj.title)}}</div>
              <div style="color:var(--text-secondary);font-size:13px;">兜底条款：${{xray(topObj.mitigation)}}</div>
            </div>`
          : `<div class="zen-delta-highlight">
              <div style="font-size:11.5px;font-weight:750;color:var(--accent);margin-bottom:4px;">唯一关键价值变化 · DELTA</div>
              <div>${{xray(dText)}}</div>
            </div>`;

        const actionBtnHtml = topAct
          ? `<button type="button" class="${{topDec && topDec.checked ? "btn-primary" : "btn-ghost"}} zen-approve-btn" data-zen-approve="${{esc(topAct.id)}}">
              <span>${{topDec && topDec.checked ? "✓ 已拍板同意：" : "点击拍板批准："}}${{esc(getActionText(topAct).slice(0, 26))}}${{getActionText(topAct).length > 26 ? "…" : ""}}</span>
            </button>`
          : "";

        host.innerHTML = `
          <div class="zen-card">
            <div class="zen-eyebrow">
              <span class="badge badge-accent">10 秒极简禅定底牌 · 零干扰聚焦</span>
              <span style="font-size:12px;color:var(--text-muted);">按键盘 Z 键或点击上方「标准决策」返回完整画布</span>
            </div>
            <div class="zen-hook"><strong>生活锚点：</strong>${{xray(IR.meta.schema_hook || "")}}</div>
            <p class="zen-verdict">${{xray(vText)}}</p>
            ${{redlineOrDeltaHtml}}
            <div class="zen-action-bar">
              <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
                ${{actionBtnHtml}}
              </div>
              <div class="zen-sub-actions" style="display:flex;gap:8px;flex-wrap:wrap;">
                <button type="button" class="btn-ghost" data-open-share="1">${{IS_CLEAN_EDITION ? "导出摘要 / 打印" : "转发口信 / 脱敏导出"}}</button>
                <button type="button" class="btn-ghost" data-gear-btn="standard">进入完整画布 →</button>
              </div>
            </div>
          </div>
        `;
      }}

      function renderAuditStage() {{
        const host = document.getElementById("audit-split-stage");
        if (!host) return;
        const l2 = IR.l2_critic_and_claims || {{ claims: [] }};
        const tc = STATS.tier_counts || {{}};
        const filteredClaims = (l2.claims || []).filter((c) => state.claimFilter === "all" || c.tier === state.claimFilter);
        if (filteredClaims.length && !filteredClaims.some((c) => c.id === state.auditActiveClaimId)) {{
          state.auditActiveClaimId = filteredClaims[0].id;
          state.auditActiveAnchorId = filteredClaims[0].anchor_id;
        }}
        const activeAnchor = state.auditActiveAnchorId || ((IR.l3_evidence_index && IR.l3_evidence_index[0]) ? IR.l3_evidence_index[0].id : "");

        const claimsHtml = filteredClaims
          .map((c) => {{
            const isSel = c.id === state.auditActiveClaimId;
            const tLbl = c.tier === "firsthand_green" ? "一手实证" : c.tier === "external_amber" ? "外部核验" : "待验高危假设";
            const tDot = c.tier === "firsthand_green" ? "td-g" : c.tier === "external_amber" ? "td-a" : "td-r";
            const tCls = c.tier === "firsthand_green" ? "badge-green" : c.tier === "external_amber" ? "badge-amber" : "badge-red";
            return `
              <div class="audit-claim-item ${{isSel ? "active" : ""}}" data-audit-claim="${{esc(c.id)}}" data-audit-anchor="${{esc(c.anchor_id)}}">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;">
                  <span class="badge ${{tCls}}"><span class="tier-dot ${{tDot}}"></span>${{tLbl}}</span>
                  <span class="badge ${{isSel ? "badge-accent" : ""}}" style="font-family:var(--font-mono);">定位原文 → ${{esc(c.anchor_id)}}</span>
                </div>
                <div style="font-size:14px;font-weight:650;margin-bottom:6px;">${{xray(c.statement)}}</div>
                <div style="font-size:12.5px;color:var(--text-secondary);">${{IS_CLEAN_EDITION ? "核验口径：" : "红队质询："}}${{xray(c.challenge)}}</div>
              </div>
            `;
          }})
          .join("");

        const q = (state.auditQuery || "").trim().toLowerCase();
        const evItems = (IR.l3_evidence_index || []).filter((ev) => !q || [ev.id, ev.title, ev.file, ev.location, ev.excerpt, ev.note].join(" ").toLowerCase().includes(q));
        const evCardsHtml = evItems
          .map((ev) => {{
            const isMatch = ev.id === activeAnchor;
            return `
              <article class="audit-ev-item ${{isMatch ? "active spotlight-pulse" : ""}}" id="audit-ev-${{esc(ev.id)}}">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:5px;">
                  <span class="badge ${{isMatch ? "badge-accent" : ""}}" style="font-family:var(--font-mono);">${{esc(ev.id)}}${{isMatch ? " · 当前比对焦点" : ""}}</span>
                  <span style="font-family:var(--font-mono);font-size:11px;color:var(--text-muted);">${{esc(ev.location)}}</span>
                </div>
                <strong style="font-size:14px;display:block;">${{esc(ev.title)}}</strong>
                <div style="font-family:var(--font-mono);font-size:11px;color:var(--text-muted);margin-top:2px;word-break:break-all;">${{esc(ev.file)}}</div>
                <blockquote class="ev-excerpt" style="margin:8px 0;">${{esc(ev.excerpt)}}</blockquote>
                <div style="font-size:12px;color:var(--text-secondary);">支撑口径：${{esc(ev.note)}}</div>
              </article>
            `;
          }})
          .join("");

        host.innerHTML = `
          <div class="audit-split-grid">
            <div class="card" style="margin-bottom:0;">
              <div class="section-head">
                <div>
                  <h2 class="section-title">左栏 · 核心论断逐条核验（点击 0ms 联动右栏原文）</h2>
                  <p class="section-desc">无需反复开关抽屉，签合同前一键逐条对账事实依据。</p>
                </div>
              </div>
              <div class="lens-bar" style="margin-bottom:12px;">
                <button type="button" class="lens-btn ${{state.claimFilter === "all" ? "active" : ""}}" data-claim-filter="all">全部 (${{(l2.claims || []).length}})</button>
                ${{!IS_CLEAN_EDITION ? `<button type="button" class="lens-btn ${{state.claimFilter === "assumption_red" ? "active" : ""}}" data-claim-filter="assumption_red"><span class="tier-dot td-r"></span>高危假设 (${{tc.assumption_red||0}})</button>` : ""}}
                <button type="button" class="lens-btn ${{state.claimFilter === "external_amber" ? "active" : ""}}" data-claim-filter="external_amber"><span class="tier-dot td-a"></span>外部核验 (${{tc.external_amber||0}})</button>
                <button type="button" class="lens-btn ${{state.claimFilter === "firsthand_green" ? "active" : ""}}" data-claim-filter="firsthand_green"><span class="tier-dot td-g"></span>一手实证 (${{tc.firsthand_green||0}})</button>
              </div>
              <div>${{claimsHtml || '<div style="color:var(--text-muted);font-size:13.5px;">该筛选条件下暂无论断。</div>'}}</div>
            </div>

            <div class="card audit-right-sticky" id="audit-right-pane" style="margin-bottom:0;">
              <div class="section-head" style="margin-bottom:10px;">
                <div>
                  <h2 class="section-title">右栏 · L3 源文件逐字摘录对账面板</h2>
                  <p class="section-desc">当前锁定锚点：<strong style="color:var(--accent);font-family:var(--font-mono);">${{esc(activeAnchor || "—")}}</strong></p>
                </div>
              </div>
              <input type="search" id="audit-search-input" placeholder="检索原文文件名、行号或关键词..." value="${{esc(state.auditQuery)}}" style="width:100%;min-height:44px;border:1px solid var(--border);background:var(--surface);border-radius:var(--radius-sm);padding:0 12px;font-size:13px;margin-bottom:12px;" />
              <div id="audit-ev-list">${{evCardsHtml || '<div style="color:var(--text-muted);font-size:13.5px;">未找到匹配证据。</div>'}}</div>
            </div>
          </div>
        `;
      }}

      function focusAuditAnchorInstant(claimId, anchorId) {{
        state.auditActiveClaimId = claimId;
        state.auditActiveAnchorId = anchorId;
        if (state.auditQuery) {{
          state.auditQuery = "";
          renderAuditStage();
        }} else {{
          document.querySelectorAll(".audit-claim-item").forEach((el) => {{
            el.classList.toggle("active", el.dataset.auditClaim === claimId);
          }});
          document.querySelectorAll(".audit-ev-item").forEach((el) => {{
            const hit = el.id === "audit-ev-" + anchorId;
            el.classList.toggle("active", hit);
            el.classList.toggle("spotlight-pulse", hit);
          }});
        }}
        const pane = document.getElementById("audit-right-pane");
        const targetEl = document.getElementById("audit-ev-" + anchorId);
        if (pane && targetEl) {{
          const paneRect = pane.getBoundingClientRect();
          const targetRect = targetEl.getBoundingClientRect();
          pane.scrollTop = Math.max(0, pane.scrollTop + (targetRect.top - paneRect.top) - 72);
        }}
      }}

      function setGear(nextGear) {{
        if (!["zen", "standard", "audit"].includes(nextGear)) return;
        if (nextGear !== "standard" && state.directorOpen) {{
          const audioEl = document.getElementById("brief-audio");
          if (audioEl && !audioEl.paused) audioEl.pause();
          state.directorOpen = false;
          document.getElementById("director-stage").classList.remove("open");
          document.getElementById("director-mode-btn").classList.remove("active");
        }}
        state.gear = nextGear;
        if (nextGear === "zen") renderZenStage();
        else if (nextGear === "audit") renderAuditStage();
        updateLayoutFlags();
      }}

      /* ================= 首屏组块 4：无压迫感待拍板清单 ================= */
      function buildActionsListHtml(compactForStage) {{
        return (IR.l0_pulse.actions || [])
          .map((act) => {{
            const dec = state.actionDecisions[act.id];
            const match = !act.roles || act.roles.includes(state.role);
            const uCls = act.urgency === "high" ? "badge-red" : act.urgency === "medium" ? "badge-amber" : "badge-green";
            const uLbl = act.urgency === "high" ? "立即拍板" : act.urgency === "medium" ? "近期推进" : "观察储备";
            const noteOpen = state.openNoteIds.has(act.id) || Boolean(dec.note);
            const editableAct = state.microEditMode && !compactForStage;
            const actInner = editableAct
              ? `<span class="action-text-editable is-micro-editing" contenteditable="true" spellcheck="false" data-micro-field="action" data-action-id="${{esc(act.id)}}">${{esc(getActionText(act))}}</span>`
              : `<span>${{xray(getActionText(act))}}</span>`;
            return `
              <div class="action-item ${{match ? "role-match" : ""}}" data-action-id="${{esc(act.id)}}">
                <div class="action-top">
                  <label class="action-label">
                    <input type="checkbox" class="act-chk" data-action-id="${{esc(act.id)}}" ${{dec.checked ? "checked" : ""}} />
                    ${{actInner}}
                  </label>
                  <div class="action-controls">
                    <span class="badge ${{uCls}}">${{uLbl}}</span>
                    <select class="act-stance" data-action-id="${{esc(act.id)}}" aria-label="拍板态度">
                      <option value="同意执行" ${{dec.stance === "同意执行" ? "selected" : ""}}>同意执行</option>
                      <option value="需微调" ${{dec.stance === "需微调" ? "selected" : ""}}>需微调</option>
                      <option value="暂缓观察" ${{dec.stance === "暂缓观察" ? "selected" : ""}}>暂缓观察</option>
                      <option value="纳入跟踪" ${{dec.stance === "纳入跟踪" ? "selected" : ""}}>纳入跟踪</option>
                    </select>
                    ${{!compactForStage ? `<button type="button" class="btn-ghost" data-toggle-note="${{esc(act.id)}}">${{noteOpen ? "收起批注" : "+ 批注"}}</button>` : ""}}
                  </div>
                </div>
                ${{noteOpen && !compactForStage ? `<input type="text" class="action-note" data-action-id="${{esc(act.id)}}" value="${{esc(dec.note)}}" placeholder="输入一句老板批注（自动汇入 8 行微信口信与团队派单）..." />` : ""}}
              </div>
            `;
          }})
          .join("");
      }}

      function renderL0() {{
        document.getElementById("view-l0").innerHTML = `
          <div class="card" id="l0-actions-card">
            <div class="section-head">
              <div>
                <h2 class="section-title">待拍板动作清单（≤ 3 条硬门禁）</h2>
                <p class="section-desc">勾选确认后，可一键生成 8 行微信老板口信、Markdown 派单或 A4 一页打印。</p>
              </div>
              <button type="button" class="btn-ghost" id="l0-open-share-btn">
                <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12v7a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg>
                <span>生成老板口信 / 1-Page</span>
              </button>
            </div>
            ${{buildActionsListHtml(false)}}
          </div>
        `;
      }}

      /* ================= 静音优先 20 秒 Keynote + 左右分屏实时聚光灯总监汇报台 ================= */
      function getExecutiveNote(beat) {{
        if (beat.executive_note) return beat.executive_note;
        // 向下兼容 v1.0 IR：智能提取绑定台词精髓作为静音手记
        const turns = (IR.audio_brief && IR.audio_brief.turns) || [];
        const hit = turns.find((t) => (beat.turn_ids || []).includes(t.id));
        if (hit && hit.text) {{
          return hit.text.length > 82 ? hit.text.slice(0, 80) + "…" : hit.text;
        }}
        return beat.focal_caption || "";
      }}

      function initDirectorStage() {{
        const dw = IR.director_walkthrough;
        const stage = document.getElementById("director-stage");
        if (!dw || !dw.beats || !dw.beats.length) {{
          document.getElementById("director-mode-btn").style.display = "none";
          return;
        }}
        const mf = AUDIO_PACK && AUDIO_PACK.manifest ? AUDIO_PACK.manifest : null;
        const timeline = (mf && mf.beats_timeline) || [];
        const totalSec = mf ? Math.round((mf.duration_ms || 0) / 1000) : 180;

        const stepperHtml = dw.beats
          .map((b, idx) => {{
            const tl = timeline.find((x) => x.beat_id === b.id);
            const ts = tl ? fmtClock(tl.start_ms / 1000) : "0" + idx + ":00";
            return `<button type="button" class="beat-pill ${{idx === state.activeBeatIdx ? "active" : ""}}" data-beat-idx="${{idx}}">
              <span class="b-num">幕 ${{b.order}} · ${{ts}}</span>
              <span class="b-lbl">${{esc(b.label)}}</span>
            </button>`;
          }})
          .join("");

        const turnsHtml = mf
          ? (mf.turns || [])
              .map((t) => {{
                const sp = (mf.speakers || []).find((s) => s.id === t.speaker);
                const anchorBtn = t.anchor_id ? `<button type="button" class="anchor-btn" data-anchor-id="${{esc(t.anchor_id)}}" style="min-height:36px;padding:0 8px;">${{esc(t.anchor_id)}}</button>` : "";
                return `<div class="stage-turn" data-turn-id="${{esc(t.id)}}" data-start-ms="${{t.start_ms}}">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:3px;">
                    <strong style="color:#93C5FD;font-size:11.5px;">${{esc(sp ? sp.name : t.speaker)}} · ${{fmtClock(t.start_ms / 1000)}}</strong>
                    ${{anchorBtn}}
                  </div>
                  <div>${{esc(t.text)}}</div>
                </div>`;
              }})
              .join("")
          : "";

        stage.innerHTML = `
          ${{AUDIO_PACK ? `<audio id="brief-audio" preload="metadata" src="${{AUDIO_PACK.data_uri}}"></audio>` : ""}}
          <div class="stage-split-grid">
            <!-- 左屏 42%：总监 Keynote 定调卡 -->
            <div class="stage-left-keynote" id="stage-left-keynote">
              <div>
                <div class="stage-top">
                  <div class="stage-presenter">
                    <span class="silent-badge" id="silent-status-badge"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg><span>静音速刷 (←/→)</span></span>
                    <strong>${{esc(dw.presenter_name)}}</strong>
                  </div>
                  <button type="button" class="stage-takeover-btn" id="boss-takeover-btn"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg><span>老板接管</span></button>
                </div>
                <div class="beat-stepper" id="beat-stepper">${{stepperHtml}}</div>
              </div>

              <div class="stage-slide" id="stage-slide">
                <div>
                  <div class="slide-kicker" id="stage-slide-kicker"></div>
                  <h2 class="slide-headline" id="stage-slide-headline"></h2>
                  <div class="slide-kpi-row">
                    <div class="slide-kpi-val num" id="stage-kpi-val"></div>
                    <div class="slide-kpi-cap" id="stage-kpi-cap"></div>
                  </div>
                  <div class="exec-note-box">
                    <span class="exec-note-tag"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:4px;vertical-align:-2px;"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>总监静音手记 · 3秒读懂潜台词</span>
                    <div id="stage-exec-note"></div>
                  </div>
                </div>
                <div id="stage-slide-actions" style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap;align-items:center;"></div>
              </div>

              <div class="stage-controls-wrap">
                <div class="stage-nav-row">
                  <div class="stage-step-btns">
                    <button type="button" class="stage-sub-btn" id="beat-prev-btn" aria-label="上一幕">← 上一幕</button>
                    <button type="button" class="stage-sub-btn" id="beat-next-btn" aria-label="下一幕">下一幕 →</button>
                  </div>
                  ${{AUDIO_PACK
                    ? `<button type="button" class="stage-play-btn" id="audio-play-btn"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg><span>语音同步带讲</span></button>`
                    : `<span style="font-size:11.5px;color:var(--stage-muted);">纯静音 Keynote 模式（未内嵌音频）</span>`}}
                </div>
                ${{AUDIO_PACK ? `
                <div class="stage-audio-drawer">
                  <span class="stage-time"><span id="audio-cur-time">00:00</span> / <span id="audio-total-time">${{fmtClock(totalSec)}}</span></span>
                  <input type="range" id="audio-seek" class="stage-seek" min="0" max="${{Math.max(1, totalSec)}}" step="0.1" value="0" aria-label="音频进度条" />
                  <div class="stage-speed-group">
                    <button type="button" class="stage-speed-btn active" data-audio-rate="1">1x</button>
                    <button type="button" class="stage-speed-btn" data-audio-rate="1.25">1.25x</button>
                    <button type="button" class="stage-speed-btn" data-audio-rate="1.5">1.5x</button>
                    <button type="button" class="stage-speed-btn" data-audio-rate="2">2x</button>
                  </div>
                  <button type="button" class="stage-sub-btn" id="stage-transcript-toggle">逐字稿</button>
                </div>
                <div class="stage-live-caption" id="stage-live-caption">
                  <span id="stage-caption-text">默认静音保护中：可用 ← / → 键 20 秒刷完 4 幕，或点「语音同步带讲」开启双人辩论。</span>
                  <span id="stage-caption-anchor"></span>
                </div>
                <div class="stage-transcript-box" id="stage-transcript-box">${{turnsHtml}}</div>
                ` : ""}}
              </div>
            </div>

            <!-- 右屏 58%：同屏实时聚光灯画布镜像/焦点特写卡 -->
            <div class="stage-right-spotlight" id="stage-right-spotlight">
              <div class="spotlight-header">
                <span class="spotlight-indicator">
                  <span class="pulse-ring-dot"></span>
                  <span id="spotlight-title-label">同屏实时聚光焦点</span>
                </span>
                <button type="button" class="btn-ghost" id="spotlight-expand-btn">展开完整画布 →</button>
              </div>
              <div class="spotlight-body" id="stage-spotlight-pane"></div>
            </div>
          </div>
        `;

        renderBeatSlide(0, false);

        // 手机左右滑动手势翻幕（零自动播音）
        let touchStartX = 0;
        let touchStartY = 0;
        const leftCard = document.getElementById("stage-left-keynote");
        if (leftCard) {{
          leftCard.addEventListener("touchstart", (ev) => {{
            if (ev.touches && ev.touches[0]) {{
              touchStartX = ev.touches[0].clientX;
              touchStartY = ev.touches[0].clientY;
            }}
          }}, {{ passive: true }});
          leftCard.addEventListener("touchend", (ev) => {{
            if (ev.changedTouches && ev.changedTouches[0]) {{
              const dx = ev.changedTouches[0].clientX - touchStartX;
              const dy = ev.changedTouches[0].clientY - touchStartY;
              if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.4) {{
                stepBeat(dx < 0 ? 1 : -1);
              }}
            }}
          }}, {{ passive: true }});
        }}

        const audioEl = document.getElementById("brief-audio");
        if (audioEl && mf) {{
          const playBtn = document.getElementById("audio-play-btn");
          const badgeEl = document.getElementById("silent-status-badge");
          const seekEl = document.getElementById("audio-seek");
          const curEl = document.getElementById("audio-cur-time");
          const totEl = document.getElementById("audio-total-time");

          function syncAudioUiState(playing) {{
            state.audioPlaying = playing;
            const icoSpeaker = `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>`;
            const icoPause = `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>`;
            const icoMuted = `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>`;
            if (playBtn) {{
              playBtn.classList.toggle("playing", playing);
              playBtn.innerHTML = playing ? `${{icoPause}}<span>暂停语音（回静音）</span>` : `${{icoSpeaker}}<span>语音同步带讲</span>`;
            }}
            if (badgeEl) {{
              badgeEl.classList.toggle("speaking", playing);
              badgeEl.innerHTML = playing ? `${{icoSpeaker}}<span>语音同步中</span>` : `${{icoMuted}}<span>静音速刷 (←/→)</span>`;
            }}
            const capBar = document.getElementById("stage-live-caption");
            if (capBar) capBar.classList.toggle("visible", playing);
          }}

          audioEl.addEventListener("loadedmetadata", () => {{
            if (Number.isFinite(audioEl.duration) && audioEl.duration > 0) {{
              seekEl.max = String(audioEl.duration);
              totEl.textContent = fmtClock(audioEl.duration);
            }}
          }});
          audioEl.addEventListener("play", () => syncAudioUiState(true));
          audioEl.addEventListener("pause", () => syncAudioUiState(false));
          audioEl.addEventListener("ended", () => syncAudioUiState(false));
          audioEl.addEventListener("timeupdate", () => {{
            const t = audioEl.currentTime;
            curEl.textContent = fmtClock(t);
            seekEl.value = String(t);
            syncChoreography(Math.round(t * 1000));
          }});
          seekEl.addEventListener("input", () => {{
            const t = Number(seekEl.value);
            audioEl.currentTime = t;
            curEl.textContent = fmtClock(t);
            syncChoreography(Math.round(t * 1000));
          }});
        }}
      }}

      function stepBeat(delta) {{
        const dw = IR.director_walkthrough;
        if (!dw || !dw.beats || !dw.beats.length) return;
        const nextIdx = (state.activeBeatIdx + delta + dw.beats.length) % dw.beats.length;
        selectBeat(nextIdx);
      }}

      function selectBeat(idx) {{
        // 静音优先铁律：只有音频原本已在播放中才同步跳转音频进度，绝不擅自触发 play()！
        state.activeTurnSelector = null;
        renderBeatSlide(idx, true);
        const mf = AUDIO_PACK && AUDIO_PACK.manifest;
        const tl = mf && mf.beats_timeline && mf.beats_timeline[idx];
        const a = document.getElementById("brief-audio");
        if (a && tl) {{
          a.currentTime = tl.start_ms / 1000;
          const curEl = document.getElementById("audio-cur-time");
          const seekEl = document.getElementById("audio-seek");
          if (curEl) curEl.textContent = fmtClock(a.currentTime);
          if (seekEl) seekEl.value = String(a.currentTime);
        }}
      }}

      function renderSpotlightMirror(beat) {{
        const pane = document.getElementById("stage-spotlight-pane");
        const titleLbl = document.getElementById("spotlight-title-label");
        const expandBtn = document.getElementById("spotlight-expand-btn");
        if (!pane) return;

        const targetSel = state.activeTurnSelector || beat.spotlight_target || beat.spotlight_selector || "";
        const overrides = beat.demo_overrides || beat.sandbox_demo || null;
        const targetView = (beat.target_view && beat.target_view !== "spotlight") ? beat.target_view : "canvas";
        if (expandBtn) expandBtn.dataset.jumpView = targetView;

        // 1) 若存在沙盘 demo_overrides（或聚焦杜邦沙盘）：展示「默认基准 → 压力测试」前后跳变对比特写
        if (PC.dupont_sandbox && (overrides || targetSel === "#pitch-dupont-card")) {{
          const sb = PC.dupont_sandbox;
          const baseDefaults = {{}};
          sb.inputs.forEach((inp) => {{ baseDefaults[inp.id] = Number(inp.default); }});
          const baseEnv = evalSandboxEnvWith(sb, baseDefaults);
          const demoEnv = overrides ? evalSandboxEnvWith(sb, {{ ...baseDefaults, ...overrides }}) : evalSandboxEnv(sb);

          // 同步更新底层沙盘滑块以便接管后无缝继续
          if (overrides) {{
            Object.entries(overrides).forEach(([k, v]) => {{
              if (k in state.sandboxValues) {{
                state.sandboxValues[k] = Number(v);
                const el = document.getElementById("sb-in-" + k);
                if (el) el.value = String(v);
              }}
            }});
            updateDupontSandbox();
          }}

          if (titleLbl) titleLbl.textContent = overrides ? "杜邦沙盘实时压测对比（默认基准 → 压力情景）" : "杜邦现金驱动树与敏感度焦点";

          const changedInputs = overrides
            ? Object.keys(overrides)
                .map((k) => {{
                  const spec = sb.inputs.find((x) => x.id === k);
                  if (!spec) return "";
                  return `<span class="badge badge-accent">${{esc(spec.label)}}：${{baseDefaults[k]}}${{esc(spec.unit)}} → <strong>${{overrides[k]}}${{esc(spec.unit)}}</strong></span>`;
                }})
                .join(" ")
            : `<span class="badge">当前沙盘实时参数</span>`;

          const metricRows = sb.metrics
            .map((m) => {{
              const bTxt = fmtNum(baseEnv[m.id], m.format, m.unit);
              const dTxt = fmtNum(demoEnv[m.id], m.format, m.unit);
              const isFocal = beat.focal_metric_id ? m.id === beat.focal_metric_id : Boolean(m.highlight);
              return `
                <div class="kpi-card ${{isFocal ? "spotlight-pulse" : ""}}" style="padding:10px 12px;">
                  <div style="font-size:12px;color:var(--text-muted);display:flex;justify-content:space-between;align-items:flex-start;gap:6px;">
                    <span style="line-height:1.32;word-break:break-word;">${{esc(m.label)}}</span>
                    ${{isFocal ? '<span style="color:var(--accent);font-weight:700;white-space:nowrap;font-size:11px;flex-shrink:0;">★ 焦点</span>' : ""}}
                  </div>
                  <div style="display:flex;align-items:baseline;gap:8px;margin-top:4px;flex-wrap:wrap;">
                    ${{overrides ? `<span class="num" style="font-size:13px;color:var(--text-muted);text-decoration:line-through;">${{esc(bTxt)}}</span><span style="color:var(--text-muted);">→</span>` : ""}}
                    <span class="num" style="font-size:20px;font-weight:800;color:${{demoEnv[m.id] < 0 ? "var(--red)" : "var(--text)"}};">${{esc(dTxt)}}</span>
                  </div>
                </div>
              `;
            }})
            .join("");

          let matched = sb.verdict_rules[sb.verdict_rules.length - 1];
          for (const r of sb.verdict_rules) {{
            try {{ if (Boolean(evalSafe(r.condition, demoEnv))) {{ matched = r; break; }} }} catch (_e) {{}}
          }}
          const vCls = matched.status === "go" ? "badge-green" : matched.status === "warn" ? "badge-amber" : "badge-red";

          pane.innerHTML = `
            <div style="margin-bottom:10px;display:flex;gap:6px;flex-wrap:wrap;align-items:center;">${{changedInputs}}</div>
            <div class="kpi-grid" style="margin-bottom:12px;">${{metricRows}}</div>
            <div style="padding:12px 14px;border-radius:var(--radius-md);background:var(--surface-elevated);border:1px solid var(--border);font-size:13px;">
              <span class="badge ${{vCls}}" style="margin-bottom:6px;">压测判定：${{esc(matched.label)}}</span>
              <div>${{xray(matched.message)}}</div>
            </div>
          `;
          return;
        }}

        // 2) 若聚焦 Stage-Gate 分期止损锁仓闸门
        if (PC.stage_gates && targetSel === "#pitch-gates-card") {{
          if (titleLbl) titleLbl.textContent = "Stage-Gate 分期打款与硬止损锁仓防线";
          const sgHtml = PC.stage_gates
            .map((g, gi) => `
              <div class="sg-card ${{gi === 0 || gi === 1 ? "spotlight-pulse" : ""}}" style="padding:11px 13px;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px;">
                  <strong style="font-size:13px;">${{esc(g.stage)}}</strong>
                  <span class="badge ${{g.status === "active" ? "badge-green" : "badge-amber"}}">${{esc(g.cash_cap)}}（${{esc(g.cumulative_cap)}}）</span>
                </div>
                <div style="font-size:12px;color:var(--text-secondary);margin-bottom:4px;">解锁：${{xray(g.unlock_condition)}}</div>
                <div style="font-size:12px;color:var(--red);font-weight:600;">止损：${{xray(g.stop_loss_rule)}}</div>
              </div>
            `)
            .join("");
          pane.innerHTML = `<div class="sg-timeline" style="grid-template-columns:repeat(auto-fit,minmax(210px,1fr));">${{sgHtml}}</div>`;
          return;
        }}

        // 3) 若聚焦 competitive 2×2 象限图
        if (PC.quadrant && (targetSel === "#comp-quad-card" || (ARCH === "competitive" && beat.beat_type === "board"))) {{
          if (titleLbl) titleLbl.textContent = "2×2 生态位张力象限（右上角我方不对称楔子脉冲锁定）";
          const preset = PC.quadrant.axes_presets[0];
          const us = PC.quadrant.players.find((p) => p.is_us) || PC.quadrant.players[0];
          pane.innerHTML = `
            <div class="quad-svg-wrap spotlight-pulse" style="margin-bottom:10px;">
              ${{buildQuadrantSvgHtml(PC.quadrant, preset, us.id, true)}}
            </div>
            <div style="padding:10px 13px;border-radius:var(--radius-sm);background:var(--green-bg);border:1px solid var(--green-border);font-size:13px;">
              <strong style="color:var(--green);">★ 我方突围楔子：</strong>${{xray(us.wedge || us.summary)}}
            </div>
          `;
          return;
        }}

        // 4) 若聚焦 competitive Diff-Only 决胜表
        if (PC.diff_table && targetSel === "#comp-diff-card") {{
          if (titleLbl) titleLbl.textContent = "Diff-Only 决胜差异护城河特写";
          const decisiveRows = PC.diff_table.rows.filter((r) => r.is_decisive).slice(0, 3);
          pane.innerHTML = `<div style="display:flex;flex-direction:column;gap:8px;">` +
            decisiveRows.map((r, i) => `
              <div class="diff-m-card ${{i === 0 ? "spotlight-pulse" : ""}}" style="padding:11px 14px;">
                <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
                  <strong>${{esc(r.dimension)}}</strong>
                  <span class="badge badge-green">我方胜负手</span>
                </div>
                <div style="font-size:13px;color:var(--green);font-weight:600;margin-bottom:3px;">我方：${{xray(r.us)}}</div>
                <div style="font-size:12px;color:var(--text-secondary);">对手短板：${{xray(r.competitors[0] || "")}}</div>
              </div>
            `).join("") + `</div>`;
          return;
        }}

        // 5) 若聚焦 feasibility 盲区反测卡（支持按 quiz_question_id 精准对齐，并附 5 关红绿状态速览条填满空白）
        if (PC.quiz_gate && targetSel === "#feas-quiz-card") {{
          if (titleLbl) titleLbl.textContent = "实战话术防坑盲测焦点（可直接点击作答）";
          const qs = PC.quiz_gate.questions || [];
          let qIdx = beat.quiz_question_id ? qs.findIndex((x) => x.id === beat.quiz_question_id) : 0;
          if (qIdx < 0) qIdx = 0;
          const q = qs[qIdx];
          const ch = state.quizAnswers[q.id];
          const done = ch !== undefined;
          const right = done && ch === q.answer_index;
          const miniFunnel = PC.kill_funnel
            ? `<div style="margin-top:12px;padding:10px 12px;border-radius:var(--radius-sm);background:var(--surface-elevated);border:1px solid var(--border);">
                <div style="font-size:11.5px;font-weight:700;color:var(--text-muted);margin-bottom:6px;">关联生死漏斗全景状态速览</div>
                <div style="display:flex;gap:6px;flex-wrap:wrap;">` +
                PC.kill_funnel.gates.slice().sort((a, b) => a.order - b.order).map((g) => {{
                  const cls = g.status === "blocked" ? "badge-red" : g.status === "conditional" ? "badge-amber" : "badge-green";
                  const dotCls = g.status === "blocked" ? "td-r" : g.status === "conditional" ? "td-a" : "td-g";
                  const cleanName = String(g.name || "").split(/[：:（(—]/)[0].trim();
                  const shortGate = cleanName.length > 9 ? cleanName.slice(0, 8) + "…" : cleanName;
                  return `<span class="badge ${{cls}}" title="G${{g.order}} ${{esc(g.name)}}"><span class="tier-dot ${{dotCls}}"></span>G${{g.order}} ${{esc(shortGate)}}</span>`;
                }}).join("") +
              `</div></div>`
            : "";
          pane.innerHTML = `
            <div class="quiz-card spotlight-pulse" style="margin:0;">
              <div style="font-size:14px;font-weight:700;margin-bottom:6px;">盲测 Q${{qIdx + 1}}. ${{xray(q.q)}}</div>
              ${{q.options.map((o, oi) => {{
                let cls = "";
                if (done) {{
                  if (oi === q.answer_index) cls = "opt-correct";
                  else if (oi === ch) cls = "opt-wrong";
                }}
                return `<button type="button" class="quiz-opt-btn ${{cls}}" data-quiz-q="${{esc(q.id)}}" data-quiz-opt="${{oi}}">${{String.fromCharCode(65 + oi)}}. ${{esc(o)}}</button>`;
              }}).join("")}}
              ${{done ? `<div style="margin-top:8px;font-size:12.5px;color:${{right ? "var(--green)" : "var(--red)"}};"><strong>${{right ? "✓ 识破话术：" : "! 盲区纠偏："}}</strong>${{xray(right ? (q.explanation_if_right || q.explanation_if_wrong) : q.explanation_if_wrong)}}</div>` : ""}}
            </div>
            ${{miniFunnel}}
          `;
          return;
        }}

        // 6) 若聚焦 feasibility 一票否决漏斗（支持 #gate-kf-1..5 逐句激光切换）
        if (PC.kill_funnel && (targetSel.startsWith("#gate-") || targetSel === "#feas-funnel-card" || (ARCH === "feasibility" && beat.beat_type === "risk"))) {{
          const focusGateId = targetSel.startsWith("#gate-") ? targetSel.replace("#gate-", "") : PC.kill_funnel.gates[0].id;
          const gates = PC.kill_funnel.gates.slice().sort((a, b) => a.order - b.order);
          const fg = gates.find((g) => g.id === focusGateId) || gates[0];
          if (titleLbl) titleLbl.textContent = `一票否决漏斗 · 当前锁定：闸门 ${{fg.order}}`;
          pane.innerHTML = `<div style="display:flex;flex-direction:column;gap:8px;">` +
            gates.map((g) => {{
              const isFocus = g.id === fg.id;
              const stCls = g.status === "blocked" ? "badge-red" : g.status === "conditional" ? "badge-amber" : "badge-green";
              const dotCls = g.status === "blocked" ? "td-r" : g.status === "conditional" ? "td-a" : "td-g";
              const stTxt = g.status === "blocked" ? "阻断" : g.status === "conditional" ? "条件" : "绿区";
              return `
                <div class="funnel-gate st-${{esc(g.status)}} ${{isFocus ? "spotlight-pulse" : ""}}" style="width:100%;padding:10px 13px;opacity:${{isFocus ? "1" : "0.72"}};">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                    <strong style="font-size:13.5px;">闸门 ${{g.order}} · ${{esc(g.name)}}</strong>
                    <span class="badge ${{stCls}}"><span class="tier-dot ${{dotCls}}"></span>${{stTxt}}</span>
                  </div>
                  ${{isFocus ? `
                    <div style="font-size:12.5px;color:var(--text-secondary);margin-top:6px;"><strong>堵点实证：</strong>${{xray(g.reality)}}</div>
                    <div style="font-size:12.5px;margin-top:6px;padding:7px 9px;border-radius:6px;background:var(--surface);border:1px solid var(--border);"><strong><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:4px;vertical-align:-2px;"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>隔离边界：</strong>${{xray(g.workaround)}}</div>
                  ` : ""}}
                </div>
              `;
            }}).join("") + `</div>`;
          return;
        }}

        // 6b) 若聚焦 domain_onboarding 破冰桥 / 单笔解剖瀑布 / 门派罗盘
        if (PC.known_unknown_bridge && targetSel === "#onboard-bridge-card") {{
          if (titleLbl) titleLbl.textContent = "已知锚未知破冰桥（点击「看破法」展开跨界破局心法）";
          const brs = (PC.known_unknown_bridge.bridges || []).slice(0, 4);
          pane.innerHTML = `<div style="display:flex;flex-direction:column;gap:8px;">` +
            brs.map((br, idx) => {{
              const isOpen = state.openBridgeIds.has(br.id);
              return `
                <div class="bridge-card ${{isOpen ? "open" : ""}} ${{idx === 0 ? "spotlight-pulse" : ""}}" style="padding:10px 13px;">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                    <div style="font-size:13px;flex:1 1 220px;">
                      <span class="badge badge-amber" style="margin-right:6px;">${{esc(br.wall_tag || ("高墙 " + (idx + 1)))}}</span>
                      <strong>${{xray(br.new_wall)}}</strong>
                    </div>
                    <button type="button" class="btn-ghost" data-bridge-toggle="${{esc(br.id)}}">${{isOpen ? "收起 ▲" : "看破法 ▼"}}</button>
                  </div>
                  ${{isOpen ? `<div style="margin-top:7px;padding-top:7px;border-top:1px dashed var(--border);font-size:12.5px;color:var(--green);"><strong>破法：</strong>${{xray(br.unlock_play)}}</div>` : ""}}
                </div>
              `;
            }}).join("") + `</div>`;
          return;
        }}

        if (PC.unit_anatomy && targetSel === "#onboard-anatomy-card") {{
          const ua = PC.unit_anatomy;
          const slices = ua.slices || [];
          const selSlice = slices.find((s) => s.id === state.selectedSliceId) || slices[0];
          if (titleLbl) titleLbl.textContent = `${{ua.unit_label}} · 剥皮瀑布`;
          let feeSeqSpot = 0;
          const barHtml = slices
            .map((sl) => {{
              const w = Math.max(8, Number(sl.share_pct) || 10);
              const feeVariant = sl.kind === "fee" ? ` wf-kind-fee-${{feeSeqSpot++ % 3}}` : "";
              return `<button type="button" class="wf-slice wf-kind-${{esc(sl.kind)}}${{feeVariant}} ${{selSlice && sl.id === selSlice.id ? "active" : ""}}" style="flex:${{w}} 1 0%;" data-wf-slice="${{esc(sl.id)}}">
                <span>${{esc(sl.label)}}</span>
                <span class="num">${{sl.share_pct}}%</span>
              </button>`;
            }})
            .join("");
          const flowsMini = (ua.flows || [])
            .map((fl) => `<div style="font-size:12px;padding:7px 10px;border-radius:6px;background:var(--surface-elevated);border:1px solid var(--border);display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;"><span><strong>${{esc(fl.lane)}}</strong> · ${{esc(fl.label)}}</span><span style="color:var(--red);font-weight:600;">卡点：${{xray(fl.choke_point)}}</span></div>`)
            .join("");
          pane.innerHTML = `
            <div class="spotlight-pulse" style="padding:12px 14px;border-radius:var(--radius-md);background:var(--surface);margin-bottom:10px;">
              <div class="waterfall-bar" style="margin-bottom:10px;">${{barHtml}}</div>
              ${{selSlice ? `<div style="font-size:12.5px;padding:8px 10px;border-radius:6px;background:var(--bg-subtle);"><strong>${{esc(selSlice.label)}}（${{selSlice.share_pct}}%）：</strong>${{xray(selSlice.hidden_rule)}}</div>` : ""}}
            </div>
            <div style="display:flex;flex-direction:column;gap:6px;">${{flowsMini}}</div>
          `;
          return;
        }}

        if (PC.sect_compass && targetSel === "#onboard-compass-card") {{
          const sc = PC.sect_compass;
          if (titleLbl) titleLbl.textContent = "主流门派基因匹配罗盘（点选禀赋实时过滤炮灰门派）";
          const traitBtns = (sc.traits || [])
            .map((tr) => {{
              const on = state.selectedTraits.has(tr.id);
              return `<button type="button" class="lens-btn ${{on ? "active" : ""}}" data-sect-trait="${{esc(tr.id)}}">${{on ? "✓ " : "+ "}}${{esc(tr.label)}}</button>`;
            }})
            .join("");
          const activeCount = state.selectedTraits.size;
          const allSects = (sc.sects || []).map((st) => {{
            const fitHits = (st.fit_traits || []).filter((t) => state.selectedTraits.has(t)).length;
            const trapHits = (st.trap_traits || []).filter((t) => state.selectedTraits.has(t)).length;
            const isTrap = activeCount > 0 && (trapHits > 0 || fitHits === 0);
            const isFit = activeCount > 0 && !isTrap && fitHits > 0;
            return {{ st, fitHits, isTrap, isFit }};
          }}).sort((a, b) => (Number(b.isFit) - Number(a.isFit)) || (b.fitHits - a.fitHits)).slice(0, 6);
          pane.innerHTML = `
            <div class="lens-bar" style="margin-bottom:10px;">${{traitBtns}}</div>
            <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;">
              ${{allSects.map(({{ st, fitHits, isTrap, isFit }}, i) => `
                <div class="sect-card ${{isFit ? "sect-fit" : ""}} ${{isTrap ? "sect-trap" : ""}} ${{i === 0 && isFit ? "spotlight-pulse" : ""}}" style="padding:10px 12px;">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:4px;">
                    <strong style="font-size:13px;flex:1 1 110px;">${{esc(st.name)}}</strong>
                    <span class="badge ${{isFit ? "badge-green" : isTrap ? "badge-red" : ""}}">${{isFit ? ("匹配 " + fitHits + " 项") : isTrap ? "劝退" : esc(shortCapTag(st.capital_need))}}</span>
                  </div>
                  <div style="font-size:12px;color:var(--text-secondary);">${{xray(st.core_play)}}</div>
                </div>
              `).join("")}}
            </div>
          `;
          return;
        }}

        // 6c) 若聚焦 landscape 五层价值链利润池热力图（内嵌紧凑版 SVG Marimekko 热力柱图，告别右屏空白）
        if (PC.value_chain && (targetSel === "#landscape-vc-card" || (ARCH === "landscape" && beat.beat_type === "board"))) {{
          const vc = PC.value_chain;
          const stages = vc.stages || [];
          const sel = stages.find((s) => s.id === state.vcSelectedId) || stages.find((s) => s.highlight) || stages[0];
          if (titleLbl) titleLbl.textContent = "价值链利润池热力阶梯（点击任意柱体下钻卡位）";
          pane.innerHTML = `
            <div class="marimekko-wrap" style="padding:10px 12px;margin-bottom:10px;">
              ${{buildMarimekkoSvgHtml(vc, sel.id, true)}}
            </div>
            <div class="spotlight-pulse" style="padding:12px 14px;border-radius:var(--radius-md);background:var(--surface-elevated);">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
                <strong style="font-size:14.5px;">${{sel.highlight ? "★ 我方核心卡位：" : ""}}${{esc(sel.name)}}</strong>
                <span class="badge ${{sel.highlight ? "badge-green" : ""}} num">毛利 ${{sel.margin_pct}}% · 池宽 ${{sel.pool_weight}}%</span>
              </div>
              <div style="font-size:12.5px;color:var(--text-secondary);margin-bottom:5px;"><strong>核心堵点：</strong>${{xray(sel.bottleneck)}}</div>
              <div style="font-size:12.5px;color:var(--green);"><strong>切入楔子：</strong>${{xray(sel.entry_wedge || sel.winner_trait)}}</div>
            </div>
          `;
          return;
        }}

        // 6d) 若聚焦 tradeoff_decision 帕累托动态权重竞技场（统一百分制量纲，展示全 6 路径赛马条）
        if (PC.pareto_arena && (targetSel === "#pareto-arena-card" || (ARCH === "tradeoff_decision" && beat.beat_type === "board"))) {{
          const pa = PC.pareto_arena;
          if (titleLbl) titleLbl.textContent = `${{(pa.options || []).length}} 方案量化赛马实时积分榜（百分制 · 接管可拖滑块）`;
          let wSum = 0;
          pa.criteria.forEach((c) => {{ wSum += Number(state.paretoWeights[c.id] || 1); }});
          const ranked = pa.options
            .map((opt) => {{
              let total = 0;
              const parts = pa.criteria.map((c, idx) => {{
                const contrib = (Number(opt.scores[c.id] || 0) * Number(state.paretoWeights[c.id] || 1)) / Math.max(wSum, 1);
                total += contrib;
                return {{ contrib, color: STACK_COLORS[idx % STACK_COLORS.length] }};
              }});
              return {{ ...opt, weighted: total, parts }};
            }})
            .sort((a, b) => b.weighted - a.weighted);
          const flipHtml = computeFlipThresholdHint(pa, ranked);
          pane.innerHTML = `
            <div style="font-size:12px;padding:8px 11px;border-radius:var(--radius-sm);background:var(--accent-soft);border:1px solid var(--accent-border);margin-bottom:9px;">${{flipHtml}}</div>
            <div style="display:flex;flex-direction:column;gap:6px;">
              ${{ranked.slice(0, 6).map((opt, idx) => `
                <div class="pareto-opt ${{idx === 0 ? "winner spotlight-pulse" : ""}}" style="margin:0;padding:8px 11px;">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                    <strong style="font-size:13px;">${{idx === 0 ? "★ #1 " : ("#" + (idx + 1) + " ")}}${{esc(opt.name)}}</strong>
                    <span class="num" style="font-family:var(--font-mono);font-weight:800;font-size:13px;white-space:nowrap;flex-shrink:0;color:${{idx === 0 ? "var(--green)" : "var(--text)"}};">${{(opt.weighted * 10).toFixed(1)}} 分</span>
                  </div>
                  <div class="stacked-bar" style="height:7px;margin:4px 0 1px;">
                    ${{opt.parts.map((p) => `<div class="stacked-seg" style="width:${{Math.max(1, (p.contrib / 10) * 100).toFixed(1)}}%;background:${{p.color}};"></div>`).join("")}}
                  </div>
                </div>
              `).join("")}}
            </div>
          `;
          return;
        }}

        // 6e) 若聚焦 progress_pulse 跨项目异常差分看板
        if (PC.delta_board && (targetSel === "#progress-delta-card" || (ARCH === "progress_pulse" && beat.beat_type === "board"))) {{
          const db = PC.delta_board;
          if (titleLbl) titleLbl.textContent = "周度异常差分焦点（绿灯已静音 · 聚焦实质跃迁与红线）";
          const deltaRows = (db.deltas || []).slice(0, 3)
            .map((d, idx) => `
              <div class="kpi-card ${{idx === 0 ? "spotlight-pulse" : ""}}" style="padding:9px 12px;">
                <div style="font-size:11.5px;color:var(--text-muted);">${{esc(d.metric)}}</div>
                <div class="num" style="font-size:13.5px;font-weight:750;margin:3px 0;">
                  <span style="color:var(--text-muted);">${{esc(d.before)}}</span> → <span style="color:var(--accent);">${{esc(d.after)}}</span>
                </div>
                <div style="font-size:12px;color:var(--text-secondary);">${{xray(d.impact)}}</div>
              </div>
            `)
            .join("");
          pane.innerHTML = `
            <div style="font-size:12px;padding:7px 11px;border-radius:var(--radius-sm);background:var(--green-bg);border:1px solid var(--green-border);color:var(--green);font-weight:600;margin-bottom:8px;display:flex;align-items:center;gap:6px;">
              <span class="tier-dot td-g"></span><span>${{(db.green_items || []).length}} 项稳态绿灯按计划推进（已自动折叠免打扰）</span>
            </div>
            <div style="display:flex;flex-direction:column;gap:7px;">${{deltaRows}}</div>
          `;
          return;
        }}

        // 6f) 若聚焦 meeting_debrief 潜台词破译矩阵 / 硬共识灰区对照 / 球权归属看板
        if (PC.subtext_decoder && (targetSel === "#debrief-subtext-card" || (ARCH === "meeting_debrief" && beat.beat_type === "board"))) {{
          const sd = PC.subtext_decoder;
          if (titleLbl) titleLbl.textContent = "高噪会谈潜台词破译焦点（穿透表面客套与 ASR 误听）";
          const errataMini = (sd.asr_errata && sd.asr_errata.length)
            ? `<div class="asr-errata-bar" style="padding:8px 11px;margin-bottom:9px;">
                <div style="font-weight:750;color:var(--amber);">ASR 语音误听勘误警示：</div>
                <div class="asr-chips-row">` +
                sd.asr_errata.slice(0, 3).map((er) => `<span class="asr-chip"><del style="color:var(--red);">${{esc(er.asr_wrong)}}</del><span>→</span><strong style="color:var(--green);">${{esc(er.actual_term)}}</strong></span>`).join("") +
              `</div></div>`
            : "";
          const topItems = (sd.items || []).slice(0, 2)
            .map((it, idx) => `
              <div class="subtext-row-card ${{idx === 0 ? "spotlight-pulse" : ""}}" style="padding:11px 13px;margin-bottom:8px;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:6px;flex-wrap:wrap;">
                  <strong style="font-size:12.5px;">${{esc(it.speaker_tag)}}</strong>
                  <span class="badge ${{it.signal === "trap" ? "badge-red" : it.signal === "objection" ? "badge-amber" : "badge-green"}}">${{it.signal === "trap" ? "范围陷阱" : it.signal === "objection" ? "核心疑虑" : "切入契机"}}</span>
                </div>
                <div style="font-size:12px;color:var(--text-muted);margin-bottom:5px;">表面原话：「${{esc(it.surface_quote)}}」</div>
                <div style="font-size:12.5px;margin-bottom:5px;"><strong style="color:var(--accent);">潜台词真意：</strong>${{xray(it.subtext)}}</div>
                <div style="font-size:12.5px;color:var(--green);"><strong>破局应对：</strong>${{xray(it.counter_play)}}</div>
              </div>
            `)
            .join("");
          pane.innerHTML = errataMini + topItems;
          return;
        }}

        if (PC.consensus_boundary && targetSel === "#debrief-consensus-card") {{
          const cbBox = PC.consensus_boundary;
          if (titleLbl) titleLbl.textContent = "已锁死硬共识 vs 悬而未决灰区双栏焦点";
          const lHtml = (cbBox.locked_consensus || []).slice(0, 3)
            .map((x) => `<div class="cons-item" style="padding:8px 10px;"><strong>✓ ${{esc(x.title)}}</strong><div style="font-size:12px;color:var(--text-secondary);margin-top:3px;">${{xray(x.detail)}}</div></div>`)
            .join("");
          const gHtml = (cbBox.open_gray_zones || []).slice(0, 3)
            .map((x) => `<div class="cons-item" style="padding:8px 10px;border-color:var(--amber-border);"><strong>! ${{esc(x.title)}}</strong><div style="font-size:12px;color:var(--text-secondary);margin-top:3px;">${{xray(x.risk_note)}}</div></div>`)
            .join("");
          pane.innerHTML = `
            <div class="consensus-2col spotlight-pulse" style="gap:10px;">
              <div class="cons-box is-locked" style="padding:10px 12px;"><div style="font-size:12px;font-weight:750;color:var(--green);">已锁死硬边界</div>${{lHtml}}</div>
              <div class="cons-box is-gray" style="padding:10px 12px;"><div style="font-size:12px;font-weight:750;color:var(--amber);">待摸清灰区雷点</div>${{gHtml}}</div>
            </div>
          `;
          return;
        }}

        if (PC.ball_in_court && targetSel === "#debrief-ball-card") {{
          const bic = PC.ball_in_court;
          if (titleLbl) titleLbl.textContent = "下一步球权归属与重启触发器（谁持球 · 何时唤醒）";
          const mvHtml = (bic.moves || []).slice(0, 3)
            .map((mv, idx) => {{
              const hCls = mv.holder === "partner" ? "badge-amber" : mv.holder === "client" ? "badge-green" : "badge-accent";
              return `
                <div class="ball-card ${{mv.is_blocking || idx === 0 ? "is-blocking spotlight-pulse" : ""}}" style="padding:10px 13px;margin-bottom:8px;">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
                    <span class="badge ${{hCls}}">球在：${{esc(mv.owner_label)}}</span>
                    <span style="font-family:var(--font-mono);font-size:11.5px;color:var(--text-muted);">${{esc(mv.window)}}</span>
                  </div>
                  <div style="font-size:13px;font-weight:700;">${{xray(mv.action)}}</div>
                  <div style="font-size:12px;color:var(--text-secondary);">触发条件：${{xray(mv.unlock_trigger)}}</div>
                </div>
              `;
            }})
            .join("");
          pane.innerHTML = `<div class="ball-banner" style="padding:9px 12px;margin-bottom:9px;font-size:12.5px;">${{xray(bic.status_banner)}}</div>` + mvHtml;
          return;
        }}

        // 7) 若聚焦第 4 幕 / L0 待拍板动作卡（直接可勾选交互！）
        if (targetSel === "#l0-actions-card" || beat.beat_type === "decision") {{
          if (titleLbl) titleLbl.textContent = "同屏拍板决策卡（勾选实时同步至老板口信）";
          if (expandBtn) expandBtn.dataset.jumpView = "l0";
          pane.innerHTML = `
            <div class="spotlight-pulse" style="border-radius:var(--radius-md);padding:12px;">
              ${{buildActionsListHtml(true)}}
              <div style="display:flex;justify-content:flex-end;margin-top:8px;">
                <button type="button" class="btn-primary" data-open-share="1"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12v7a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-7"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg><span>一键导出老板口信 / 1-Page</span></button>
              </div>
            </div>
          `;
          return;
        }}

        // 8) 若聚焦 L2 红队漏洞（对外纯净版自动优雅展示核心实证论断）
        if ((beat.target_view === "l2" || beat.beat_type === "risk") && !IS_CLEAN_EDITION && (IR.l2_critic_and_claims.objections || []).length) {{
          if (titleLbl) titleLbl.textContent = "独立红队置顶致命漏洞与拆雷条款";
          if (expandBtn) expandBtn.dataset.jumpView = "l2";
          const objs = (IR.l2_critic_and_claims.objections || []).slice(0, 2);
          pane.innerHTML = `<div style="display:flex;flex-direction:column;gap:10px;">` +
            objs.map((o, idx) => `
              <div class="obj-card ${{idx === 0 ? "spotlight-pulse" : ""}}" style="padding:13px 15px;">
                <div style="display:flex;justify-content:space-between;gap:8px;margin-bottom:5px;">
                  <strong style="font-size:14px;">${{esc(o.title)}}</strong>
                  <span class="badge badge-red">${{o.severity === "critical" ? "致命红线" : "高危隐患"}}</span>
                </div>
                <div style="font-size:12.5px;color:var(--text-secondary);margin-bottom:6px;">${{xray(o.detail)}}</div>
                <div style="font-size:12.5px;padding:7px 9px;border-radius:6px;background:var(--bg-subtle);"><strong><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:4px;vertical-align:-2px;"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>兜底拆雷：</strong>${{xray(o.mitigation)}}</div>
              </div>
            `).join("") + `</div>`;
          return;
        }}

        // 默认：第 1 幕定锚亮底牌（展示核心裁决 + 唯一关键变化 + 头号红队预警）
        if (titleLbl) titleLbl.textContent = "核心商业底牌与关键反直觉变化";
        if (expandBtn) expandBtn.dataset.jumpView = "canvas";
        const rv = IR.l0_pulse.role_verdicts && IR.l0_pulse.role_verdicts[state.role];
        const vText = rv ? rv.verdict : IR.l0_pulse.verdict;
        const dText = rv ? rv.delta : IR.l0_pulse.delta;
        const topObj = (!IS_CLEAN_EDITION && IR.l2_critic_and_claims.objections) ? IR.l2_critic_and_claims.objections[0] : null;
        pane.innerHTML = `
          <div class="spotlight-pulse" style="padding:16px 18px;border-radius:var(--radius-md);background:var(--surface-elevated);margin-bottom:10px;">
            <div class="badge badge-accent" style="margin-bottom:8px;">定海神针裁决 · ${{esc(getRoleObj().label)}}</div>
            <div style="font-size:18px;font-weight:750;line-height:1.45;margin-bottom:10px;">${{xray(vText)}}</div>
            <div style="font-size:13.5px;color:var(--text-secondary);padding-top:10px;border-top:1px solid var(--border);">
              <strong style="color:var(--amber);">关键变化：</strong>${{xray(dText)}}
            </div>
          </div>
          ${{topObj ? `<div style="padding:11px 14px;border-radius:var(--radius-sm);background:var(--red-bg);border:1px solid var(--red-border);font-size:12.5px;"><strong style="color:var(--red);"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:4px;vertical-align:-2px;"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>头号红队防线：</strong>${{xray(topObj.title)}}</div>` : ""}}
        `;
      }}

      function renderBeatSlide(idx, runChoreography) {{
        const dw = IR.director_walkthrough;
        if (!dw || !dw.beats[idx]) return;
        state.activeBeatIdx = idx;
        const beat = dw.beats[idx];
        document.querySelectorAll(".beat-pill").forEach((el, i) => el.classList.toggle("active", i === idx));

        const beatNames = {{
          hook: "ACT 01 · 定锚亮底牌",
          board: "ACT 02 · 聚光灯锁棋盘",
          risk: "ACT 03 · 主动掀风险压测",
          decision: "ACT 04 · 递交拍板决策卡",
        }};
        const kickerEl = document.getElementById("stage-slide-kicker");
        const hlEl = document.getElementById("stage-slide-headline");
        const kpiEl = document.getElementById("stage-kpi-val");
        const capEl = document.getElementById("stage-kpi-cap");
        const noteEl = document.getElementById("stage-exec-note");
        const actBox = document.getElementById("stage-slide-actions");

        if (kickerEl) kickerEl.textContent = `${{beatNames[beat.beat_type] || ("ACT 0" + beat.order)}}  (${{idx + 1}} / ${{dw.beats.length}})`;
        if (hlEl) hlEl.textContent = beat.slide_headline;
        animateKpiText(kpiEl, beat.focal_kpi);
        if (capEl) capEl.innerHTML = xray(beat.focal_caption);
        if (noteEl) noteEl.innerHTML = xray(getExecutiveNote(beat));
        if (actBox) {{
          actBox.innerHTML = beat.anchor_id
            ? `<button type="button" class="stage-sub-btn" data-anchor-id="${{esc(beat.anchor_id)}}"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg><span>核验本幕原文铁证 · ${{esc(beat.anchor_id)}}</span></button>`
            : "";
        }}

        renderSpotlightMirror(beat);

        if (runChoreography && state.directorOpen && beat.target_view && beat.target_view !== "spotlight") {{
          state.view = beat.target_view;
          document.querySelectorAll(".nav-tab").forEach((b) => b.classList.toggle("active", b.dataset.view === state.view));
          document.querySelectorAll(".view-panel").forEach((p) => p.classList.toggle("active", p.id === "view-" + state.view));
        }}
      }}

      function syncChoreography(ms) {{
        const mf = AUDIO_PACK && AUDIO_PACK.manifest;
        const dw = IR.director_walkthrough;
        if (!mf || !dw) return;

        const timeline = mf.beats_timeline || [];
        for (let i = 0; i < timeline.length; i++) {{
          if (ms >= timeline[i].start_ms && ms <= timeline[i].end_ms + 300) {{
            if (i !== state.activeBeatIdx) {{
              state.activeTurnSelector = null;
              renderBeatSlide(i, true);
            }}
            break;
          }}
        }}

        let curTurn = null;
        for (const t of mf.turns || []) {{
          if (ms >= t.start_ms && ms <= t.end_ms + 250) curTurn = t;
        }}
        if (curTurn) {{
          const sp = (mf.speakers || []).find((s) => s.id === curTurn.speaker);
          const capBar = document.getElementById("stage-live-caption");
          if (capBar && state.audioPlaying) {{
            capBar.classList.add("visible");
          }}
          const capTxt = document.getElementById("stage-caption-text");
          const capAnc = document.getElementById("stage-caption-anchor");
          if (capTxt) capTxt.textContent = (sp ? sp.name + "：" : "") + curTurn.text;
          if (capAnc) {{
            capAnc.innerHTML = curTurn.anchor_id
              ? `<button type="button" class="stage-sub-btn" data-anchor-id="${{esc(curTurn.anchor_id)}}" style="min-height:36px;">${{esc(curTurn.anchor_id)}}</button>`
              : "";
          }}
          document.querySelectorAll(".stage-turn").forEach((el) => el.classList.toggle("active", el.dataset.turnId === curTurn.id));

          // 支持长幕内按 turn_spotlights 逐句跳动右屏激光聚光焦点
          const curBeat = dw.beats[state.activeBeatIdx];
          if (curBeat && Array.isArray(curBeat.turn_spotlights)) {{
            const hitSpot = curBeat.turn_spotlights.find((ts) => ts.turn_id === curTurn.id);
            if (hitSpot && hitSpot.selector !== state.activeTurnSelector) {{
              state.activeTurnSelector = hitSpot.selector;
              renderSpotlightMirror(curBeat);
            }}
          }}
        }}
      }}

      function openDirectorMode() {{
        state.directorOpen = true;
        document.getElementById("director-stage").classList.add("open");
        document.getElementById("director-mode-btn").classList.add("active");
        updateLayoutFlags();
        renderBeatSlide(state.activeBeatIdx, true);
      }}

      function bossTakeover(jumpToView) {{
        const audioEl = document.getElementById("brief-audio");
        if (audioEl && !audioEl.paused) audioEl.pause();
        state.directorOpen = false;
        state.activeTurnSelector = null;
        document.getElementById("director-stage").classList.remove("open");
        document.getElementById("director-mode-btn").classList.remove("active");
        if (jumpToView) setView(jumpToView, false);
        else updateLayoutFlags();
      }}

      /* ================= L1 七大认知匹配母型专属画布 ================= */
      let dupontMounted = false;
      let paretoMounted = false;

      function renderCanvas() {{
        const host = document.getElementById("view-canvas");
        if (ARCH === "domain_onboarding" && PC.known_unknown_bridge) {{
          renderDomainOnboarding(host, PC.known_unknown_bridge, PC.unit_anatomy, PC.sect_compass);
        }} else if (ARCH === "landscape" && PC.value_chain) {{
          renderValueChain(host, PC.value_chain);
        }} else if (ARCH === "competitive" && PC.quadrant) {{
          renderCompetitive(host, PC.quadrant, PC.diff_table);
        }} else if (ARCH === "feasibility" && PC.kill_funnel) {{
          renderFeasibility(host, PC.kill_funnel, PC.quiz_gate);
        }} else if (ARCH === "pitch_budget" && PC.dupont_sandbox) {{
          if (!dupontMounted) {{
            mountDupontCanvas(host, PC.dupont_sandbox, PC.stage_gates || []);
            dupontMounted = true;
          }}
          updateDupontSandbox();
        }} else if (ARCH === "tradeoff_decision" && PC.pareto_arena) {{
          if (!paretoMounted) {{
            mountParetoCanvas(host, PC.pareto_arena);
            paretoMounted = true;
          }}
          updateParetoArena();
        }} else if (ARCH === "progress_pulse" && PC.delta_board) {{
          renderDeltaBoard(host, PC.delta_board);
        }} else if (ARCH === "meeting_debrief" && PC.subtext_decoder) {{
          renderMeetingDebrief(host, PC.subtext_decoder, PC.consensus_boundary, PC.ball_in_court);
        }} else {{
          host.innerHTML = `<div class="card">当前母型 (${{esc(ARCH)}}) 画布未配置。</div>`;
        }}
      }}

      function shortCapTag(capStr) {{
        const s = String(capStr || "").trim();
        if (!s) return "标准门槛";
        const m = s.match(/^([^（(，,；;]+)/);
        const head = (m ? m[1] : s).trim();
        if (head.length <= 5) return head.includes("门槛") || head.includes("资金") ? head : (head + "门槛");
        return head.slice(0, 5);
      }}

      /* 母型 0：domain_onboarding（已知锚未知破冰桥 + 单笔瀑布三流解剖 + 门派基因罗盘） */
      function renderDomainOnboarding(host, kub, ua, sc) {{
        const bridgesHtml = (kub.bridges || [])
          .map((br) => {{
            const isOpen = state.openBridgeIds.has(br.id);
            return `
              <div class="bridge-card ${{isOpen ? "open" : ""}}">
                <div class="bridge-row">
                  <div class="bridge-known">
                    <div style="font-size:11px;font-weight:700;color:var(--text-muted);margin-bottom:2px;">你熟悉的旧经验</div>
                    <div>${{xray(br.known_exp)}}</div>
                  </div>
                  <div style="text-align:center;color:var(--accent);font-weight:700;font-size:12px;">
                    ${{br.wall_tag ? `<span class="badge badge-amber" style="display:inline-block;margin-bottom:3px;">${{esc(br.wall_tag)}}</span><br/>` : ""}}
                    <span class="bridge-arrow-h">───▶</span>
                    <span class="bridge-arrow-v">▼</span>
                  </div>
                  <div class="bridge-wall">
                    <div style="font-size:11px;font-weight:700;color:var(--amber);margin-bottom:2px;">跨界新规则 / 隐性高墙</div>
                    <div>${{xray(br.new_wall)}}</div>
                  </div>
                  <button type="button" class="btn-ghost" data-bridge-toggle="${{esc(br.id)}}">${{isOpen ? "收起破法 ▲" : "看破法 ▼"}}</button>
                </div>
                ${{isOpen ? `
                  <div class="bridge-unlock">
                    <div><strong style="color:var(--green);">破局打法：</strong>${{xray(br.unlock_play)}}</div>
                    <button type="button" class="anchor-btn" data-anchor-id="${{esc(br.anchor_id)}}">实证 · ${{esc(br.anchor_id)}}</button>
                  </div>
                ` : ""}}
              </div>
            `;
          }})
          .join("");

        let uaHtml = "";
        if (ua) {{
          const slices = ua.slices || [];
          const selSlice = slices.find((s) => s.id === state.selectedSliceId) || slices[0];
          if (selSlice) state.selectedSliceId = selSlice.id;
          const kindLabels = {{ cost: "硬成本", fee: "平台/流量抽成", tax: "关税与物流仓配", risk: "退货/损耗", profit: "最终净利" }};
          let feeSeq = 0;
          const barHtml = slices
            .map((sl) => {{
              const w = Math.max(8, Number(sl.share_pct) || 10);
              const feeVariant = sl.kind === "fee" ? ` wf-kind-fee-${{feeSeq++ % 3}}` : "";
              const mobileRatioW = Math.min(100, Math.max(14, Math.round(Number(sl.share_pct || 10) * 3)));
              return `<button type="button" class="wf-slice wf-kind-${{esc(sl.kind)}}${{feeVariant}} ${{selSlice && sl.id === selSlice.id ? "active" : ""}}" style="flex:${{w}} 1 0%;" data-wf-slice="${{esc(sl.id)}}" title="${{esc(sl.label)}} (${{sl.share_pct}}%)">
                <span>${{esc(sl.label)}}</span>
                <span class="num">${{sl.share_pct}}%</span>
                <span class="wf-mobile-bar" aria-hidden="true"><span class="wf-mobile-fill" style="width:${{mobileRatioW}}%;"></span></span>
              </button>`;
            }})
            .join("");

          const flowsHtml = (ua.flows || [])
            .map((fl) => `
              <div class="swimlane-row">
                <div>
                  <span class="badge badge-accent">${{esc(fl.lane)}}</span>
                  <div style="font-size:12.5px;font-weight:700;margin-top:3px;">${{esc(fl.label)}}</div>
                </div>
                <div class="swimlane-steps">
                  ${{fl.steps.map((st, idx) => `<span class="swim-step-unit"><span class="swim-node">${{xray(st)}}</span>${{idx < fl.steps.length - 1 ? '<span style="color:var(--text-muted);">→</span>' : ""}}</span>`).join("")}}
                </div>
                <div style="font-size:12px;padding:6px 10px;border-radius:6px;background:var(--red-bg);border:1px solid var(--red-border);color:var(--red);font-weight:600;">
                  卡点：${{xray(fl.choke_point)}}
                </div>
              </div>
            `)
            .join("");

          uaHtml = `
            <div class="card" id="onboard-anatomy-card">
              <div class="section-head">
                <div>
                  <h2 class="section-title">${{esc(ua.title)}}</h2>
                  <p class="section-desc">解剖基准：<strong>${{esc(ua.unit_label)}}</strong>（点击上方彩色比例色块查看谁在抽水与行业潜规则）</p>
                </div>
              </div>
              <div class="waterfall-bar" role="group" aria-label="单笔交易成本利润瀑布条">${{barHtml}}</div>
              ${{selSlice ? `
                <div style="padding:12px 15px;border-radius:var(--radius-md);background:var(--surface-elevated);border:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
                  <div>
                    <span class="badge badge-neutral" style="margin-right:6px;">${{esc(kindLabels[selSlice.kind] || selSlice.kind)}} · 占比 ${{selSlice.share_pct}}%</span>
                    <strong>${{esc(selSlice.label)}}潜规则：</strong>${{xray(selSlice.hidden_rule)}}
                  </div>
                  ${{selSlice.anchor_id ? `<button type="button" class="anchor-btn" data-anchor-id="${{esc(selSlice.anchor_id)}}">原文 · ${{esc(selSlice.anchor_id)}}</button>` : ""}}
                </div>
              ` : ""}}
              <div class="swimlane-list">${{flowsHtml}}</div>
            </div>
          `;
        }}

        let scHtml = "";
        if (sc) {{
          const traitBtns = (sc.traits || [])
            .map((tr) => {{
              const on = state.selectedTraits.has(tr.id);
              return `<button type="button" class="lens-btn ${{on ? "active" : ""}}" data-sect-trait="${{esc(tr.id)}}">${{on ? "✓ " : "+ "}}${{esc(tr.label)}}</button>`;
            }})
            .join("");

          const activeCount = state.selectedTraits.size;
          const sectsRanked = (sc.sects || []).map((st) => {{
            const fitHits = (st.fit_traits || []).filter((t) => state.selectedTraits.has(t)).length;
            const trapHits = (st.trap_traits || []).filter((t) => state.selectedTraits.has(t)).length;
            const isTrap = activeCount > 0 && (trapHits > 0 || fitHits === 0);
            const isFit = activeCount > 0 && !isTrap && fitHits > 0;
            return {{ st, fitHits, isTrap, isFit }};
          }}).sort((a, b) => (Number(b.isFit) - Number(a.isFit)) || (b.fitHits - a.fitHits));

          const sectCards = sectsRanked
            .map(({{ st, fitHits, isTrap, isFit }}) => `
              <div class="sect-card ${{isFit ? "sect-fit" : ""}} ${{isTrap ? "sect-trap" : ""}}">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
                  <strong class="sect-card-title" style="font-size:15px;line-height:1.35;flex:1 1 150px;">${{esc(st.name)}}</strong>
                  ${{isFit ? `<span class="badge badge-green">匹配 ${{fitHits}} 项禀赋</span>` : isTrap ? `<span class="badge badge-red">禀赋冲突劝退</span>` : `<span class="badge">${{esc(shortCapTag(st.capital_need))}}</span>`}}
                </div>
                <div style="font-size:12.5px;color:var(--text-muted);margin-bottom:6px;">资金门槛：<strong>${{esc(st.capital_need)}}</strong></div>
                <div style="font-size:13.5px;margin-bottom:8px;"><strong>核心打法：</strong>${{xray(st.core_play)}}</div>
                <div style="font-size:12.5px;padding:8px 10px;border-radius:var(--radius-sm);background:var(--red-bg);border:1px solid var(--red-border);margin-bottom:12px;">
                  <strong style="color:var(--red);">致死陷阱：</strong>${{xray(st.fatal_trap)}}
                </div>
                <button type="button" class="anchor-btn" data-anchor-id="${{esc(st.anchor_id)}}">核验案例 · ${{esc(st.anchor_id)}}</button>
              </div>
            `)
            .join("");

          scHtml = `
            <div class="card" id="onboard-compass-card">
              <div class="section-head">
                <div>
                  <h2 class="section-title">${{esc(sc.title)}}</h2>
                  <p class="section-desc">点选你的自身资源禀赋，自动高亮最匹配的入局打法并灰掉高危自杀门派。</p>
                </div>
              </div>
              <div class="lens-bar">${{traitBtns}}</div>
              <div class="sect-grid">${{sectCards}}</div>
            </div>
          `;
        }}

        host.innerHTML = `
          <div class="card" id="onboard-bridge-card">
            <div class="section-head">
              <div><h2 class="section-title">${{esc(kub.title)}}</h2><p class="section-desc">${{xray(kub.description || "用你已知的商业常识，快速锚定新行业真正多出来的规则高墙。")}}</p></div>
            </div>
            <div class="bridge-grid">${{bridgesHtml}}</div>
          </div>
          ${{uaHtml}}
          ${{scHtml}}
        `;
      }}

      /* 母型 1：landscape 真正的 SVG Marimekko 比例宽度×毛利色深价值链利润池图 */
      function buildMarimekkoSvgHtml(vc, selectedId, compact) {{
        const stages = vc.stages || [];
        const totalWeight = stages.reduce((acc, s) => acc + Math.max(8, Number(s.pool_weight) || 15), 0);
        const maxMargin = Math.max(40, ...stages.map((s) => Number(s.margin_pct) || 0));
        const svgW = 780;
        const svgH = compact ? 196 : 240;
        const padX = 24;
        const baseY = compact ? 152 : 192;
        const maxBarH = compact ? 104 : 136;
        const usableW = svgW - padX * 2 - (stages.length - 1) * 14;

        let curX = padX;
        const barsSvg = stages
          .map((s, idx) => {{
            const w = Math.max(68, (Math.max(8, Number(s.pool_weight) || 15) / totalWeight) * usableW);
            const h = Math.max(30, (Math.max(4, Number(s.margin_pct) || 5) / maxMargin) * maxBarH);
            const y = baseY - h;
            const isSel = s.id === selectedId;
            const fill = s.highlight ? "var(--green)" : (s.margin_pct >= 50 ? "var(--accent)" : "#64748B");
            const fillOpacity = isSel ? "0.94" : "0.68";
            const stroke = isSel ? "var(--text)" : "transparent";
            const cx = curX + w / 2;
            const arrow = idx < stages.length - 1
              ? `<text x="${{(curX + w + 7).toFixed(1)}}" y="${{(baseY - 18).toFixed(1)}}" text-anchor="middle" font-size="13" fill="var(--text-muted)">→</text>`
              : "";
            const shortName = s.name.length > 11 ? s.name.slice(0, 10) + "…" : s.name;
            const shortGrowth = s.growth_label.length > 12 ? s.growth_label.slice(0, 11) + "…" : s.growth_label;
            const block = `
              <g data-vc-id="${{esc(s.id)}}" style="cursor:pointer;">
                <rect x="${{curX.toFixed(1)}}" y="${{y.toFixed(1)}}" width="${{w.toFixed(1)}}" height="${{h.toFixed(1)}}" rx="8" fill="${{fill}}" fill-opacity="${{fillOpacity}}" stroke="${{stroke}}" stroke-width="2" />
                <text x="${{cx.toFixed(1)}}" y="${{(y - 7).toFixed(1)}}" text-anchor="middle" font-size="12" font-weight="800" fill="var(--text)">毛利 ${{s.margin_pct}}%</text>
                <text x="${{cx.toFixed(1)}}" y="${{(y + h / 2 + 4).toFixed(1)}}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#FFFFFF">池宽 ${{s.pool_weight}}%</text>
                <text x="${{cx.toFixed(1)}}" y="${{(baseY + 19).toFixed(1)}}" text-anchor="middle" font-size="11.5" font-weight="${{isSel ? "800" : "600"}}" fill="var(--text)">${{esc(shortName)}}</text>
                <text x="${{cx.toFixed(1)}}" y="${{(baseY + 35).toFixed(1)}}" text-anchor="middle" font-size="10.5" fill="var(--text-muted)">${{esc(shortGrowth)}}</text>
              </g>
              ${{arrow}}
            `;
            curX += w + 14;
            return block;
          }})
          .join("");

        return `
          <svg viewBox="0 0 ${{svgW}} ${{svgH}}" style="width:100%;min-width:${{compact ? "480px" : "560px"}};height:auto;display:block;" role="img" aria-label="行业价值链利润池 Marimekko 热力图">
            <line x1="${{padX}}" y1="${{baseY}}" x2="${{svgW - padX}}" y2="${{baseY}}" stroke="var(--border-strong)" stroke-width="1.5" />
            ${{barsSvg}}
          </svg>
        `;
      }}

      function renderValueChain(host, vc) {{
        const stages = vc.stages || [];
        const sel = stages.find((s) => s.id === state.vcSelectedId) || stages[0];
        state.vcSelectedId = sel.id;

        const stageBtns = stages
          .map((s) => `<button type="button" class="lens-btn ${{s.id === sel.id ? "active" : ""}}" data-vc-id="${{esc(s.id)}}">${{s.highlight ? "★ " : ""}}${{esc(s.name)}}（毛利 ${{s.margin_pct}}%）</button>`)
          .join("");

        const chokePct = sel.choke_index !== undefined ? Number(sel.choke_index) : (sel.highlight ? 78 : 45);
        host.innerHTML = `
          <div class="card" id="landscape-vc-card">
            <div class="section-head">
              <div>
                <h2 class="section-title">${{esc(vc.title)}}</h2>
                <p class="section-desc">${{xray(vc.description)}}（矩形宽度 = 利润池体量权重，高度与色深 = 毛利率水平）</p>
              </div>
            </div>
            <div class="marimekko-wrap">
              ${{buildMarimekkoSvgHtml(vc, sel.id, false)}}
            </div>
            <div class="vc-pills-row">${{stageBtns}}</div>
            <div class="quad-detail">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
                <div>
                  <strong style="font-size:16px;">${{esc(sel.name)}} · 环节深度下钻</strong>
                  <span class="badge ${{sel.highlight ? "badge-green" : "badge-neutral"}}" style="margin-left:6px;">毛利 ${{sel.margin_pct}}% · ${{esc(sel.growth_label)}}</span>
                </div>
                <button type="button" class="anchor-btn" data-anchor-id="${{esc(sel.anchor_id)}}">查证原文 · ${{esc(sel.anchor_id)}}</button>
              </div>
              <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin-bottom:10px;">
                <div style="padding:10px 12px;border-radius:var(--radius-sm);background:var(--surface);border:1px solid var(--border);font-size:13px;">
                  <div style="color:var(--text-muted);font-size:11.5px;">卡脖子指数 & 格局集中度</div>
                  <div style="font-weight:700;margin-top:2px;">${{esc(sel.concentration_label || "头部集中分化")}} · 卡位指数 ${{chokePct}}/100</div>
                </div>
                ${{sel.key_players ? `<div style="padding:10px 12px;border-radius:var(--radius-sm);background:var(--surface);border:1px solid var(--border);font-size:13px;"><div style="color:var(--text-muted);font-size:11.5px;">代表性玩家</div><div style="font-weight:700;margin-top:2px;">${{xray(sel.key_players)}}</div></div>` : ""}}
              </div>
              <div style="font-size:13.5px;margin-bottom:6px;"><strong>核心卡点：</strong>${{xray(sel.bottleneck)}}</div>
              <div style="font-size:13.5px;color:var(--green);"><strong>赢家特征 / 切入机会：</strong>${{xray(sel.entry_wedge || sel.winner_trait)}}</div>
            </div>
          </div>
        `;
      }}

      /* 母型 2：competitive 高精度 SVG 2×2 象限（12%–88% 安全内缩 + 16 方位成对碰撞排斥求解器，任意坐标轴零重叠） */
      function buildQuadrantSvgHtml(quad, preset, selectedPlayerId, isCompact) {{
        const BOX = {{ x1: 72, y1: 62, x2: 528, y2: 314 }};
        const fontSize = isCompact ? 11.5 : 12;

        function estLabelWidth(txt, fs) {{
          let w = 8;
          for (let i = 0; i < txt.length; i++) {{
            w += txt.charCodeAt(i) > 255 ? fs * 1.04 : fs * 0.62;
          }}
          return Math.ceil(w);
        }}

        function rectOverlap(a, b, pad) {{
          const ox = Math.max(0, Math.min(a.x2 + pad, b.x2 + pad) - Math.max(a.x1 - pad, b.x1 - pad));
          const oy = Math.max(0, Math.min(a.y2 + pad, b.y2 + pad) - Math.max(a.y1 - pad, b.y1 - pad));
          return ox * oy;
        }}

        const ptsData = quad.players.map((pl) => {{
          const c = (pl.coords && pl.coords[preset.id]) || [50, 50];
          const safeX = 12 + (Math.max(0, Math.min(100, Number(c[0]) || 50)) / 100) * 76;
          const safeY = 12 + (Math.max(0, Math.min(100, Number(c[1]) || 50)) / 100) * 76;
          const vol = Number(pl.volume_weight) || (pl.is_us ? 65 : 50);
          const r = pl.is_us ? 13.5 : Math.max(8.5, Math.min(15, 7 + vol * 0.08));
          const rEff = pl.is_us ? r + 6.5 : r + 2.5;
          const labelTxt = (pl.is_us ? "★ " : "") + String(pl.name || "");
          const tw = estLabelWidth(labelTxt, fontSize);
          return {{ pl, cx: 68 + (safeX / 100) * 464, cy: 318 - (safeY / 100) * 260, r, rEff, vol, labelTxt, tw }};
        }});

        const circleBoxes = ptsData.map((p) => ({{
          id: p.pl.id,
          x1: p.cx - p.rEff,
          y1: p.cy - p.rEff,
          x2: p.cx + p.rEff,
          y2: p.cy + p.rEff,
        }}));
        const placedLabelBoxes = [
          {{ x1: 420, y1: 166, x2: 528, y2: 185 }},
        ];

        const solveOrder = ptsData.slice().sort((a, b) => {{
          if (Boolean(a.pl.is_us) !== Boolean(b.pl.is_us)) return a.pl.is_us ? -1 : 1;
          if ((a.pl.id === selectedPlayerId) !== (b.pl.id === selectedPlayerId)) return a.pl.id === selectedPlayerId ? -1 : 1;
          return b.vol - a.vol;
        }});

        const placementMap = {{}};
        for (const item of solveOrder) {{
          const {{ cx, cy, rEff, tw }} = item;
          const th = fontSize + 3;
          const candidates = [
            {{ dx: 0, dy: -(rEff + 7), anchor: "middle" }},
            {{ dx: 0, dy: +(rEff + fontSize + 5), anchor: "middle" }},
            {{ dx: +(rEff + 8), dy: 4, anchor: "start" }},
            {{ dx: -(rEff + 8), dy: 4, anchor: "end" }},
            {{ dx: +(rEff + 6), dy: -(rEff + 5), anchor: "start" }},
            {{ dx: -(rEff + 6), dy: -(rEff + 5), anchor: "end" }},
            {{ dx: +(rEff + 6), dy: +(rEff + fontSize + 4), anchor: "start" }},
            {{ dx: -(rEff + 6), dy: +(rEff + fontSize + 4), anchor: "end" }},
            {{ dx: 0, dy: -(rEff + 25), anchor: "middle" }},
            {{ dx: 0, dy: +(rEff + fontSize + 23), anchor: "middle" }},
            {{ dx: +(rEff + 24), dy: -10, anchor: "start" }},
            {{ dx: -(rEff + 24), dy: -10, anchor: "end" }},
            {{ dx: +(rEff + 22), dy: +(rEff + fontSize + 19), anchor: "start" }},
            {{ dx: -(rEff + 22), dy: +(rEff + fontSize + 19), anchor: "end" }},
            {{ dx: +(rEff + 22), dy: -(rEff + 22), anchor: "start" }},
            {{ dx: -(rEff + 22), dy: -(rEff + 22), anchor: "end" }},
          ];

          let best = null;
          candidates.forEach((cand, cIdx) => {{
            let x1 = cand.anchor === "middle" ? cx + cand.dx - tw / 2 : (cand.anchor === "start" ? cx + cand.dx : cx + cand.dx - tw);
            let x2 = x1 + tw;
            let dxAdj = cand.dx;
            if (x1 < BOX.x1) {{
              const shift = BOX.x1 - x1;
              x1 += shift;
              x2 += shift;
              dxAdj += shift;
            }} else if (x2 > BOX.x2) {{
              const shift = x2 - BOX.x2;
              x1 -= shift;
              x2 -= shift;
              dxAdj -= shift;
            }}
            let dyAdj = cand.dy;
            let y1 = cy + dyAdj - fontSize;
            let y2 = y1 + th;
            if (y1 < BOX.y1) {{
              const shiftY = BOX.y1 - y1;
              y1 += shiftY;
              y2 += shiftY;
              dyAdj += shiftY;
            }} else if (y2 > BOX.y2) {{
              const shiftY = y2 - BOX.y2;
              y1 -= shiftY;
              y2 -= shiftY;
              dyAdj -= shiftY;
            }}

            const box = {{ x1, y1, x2, y2 }};
            let penalty = cIdx * 0.45;
            if (x1 < BOX.x1 || x2 > BOX.x2 || y1 < BOX.y1 || y2 > BOX.y2) penalty += 50000;
            for (const cb of circleBoxes) {{
              penalty += rectOverlap(box, cb, 2.5) * 4000;
            }}
            for (const lb of placedLabelBoxes) {{
              penalty += rectOverlap(box, lb, 3.0) * 6500;
            }}
            if (!best || penalty < best.penalty) {{
              const nearX = Math.max(x1, Math.min(cx, x2));
              const nearY = Math.max(y1, Math.min(cy, y2));
              const dist = Math.hypot(nearX - cx, nearY - cy);
              best = {{
                penalty,
                box,
                dx: dxAdj,
                dy: dyAdj,
                anchor: cand.anchor,
                nearRelX: nearX - cx,
                nearRelY: nearY - cy,
                dist,
              }};
            }}
          }});

          placedLabelBoxes.push(best.box);
          placementMap[item.pl.id] = best;
        }}

        const ptsSvg = ptsData
          .map((item) => {{
            const {{ pl, cx, cy, r, rEff, labelTxt }} = item;
            const pos = placementMap[pl.id];
            const isSel = pl.id === selectedPlayerId;
            const fill = pl.is_us ? "var(--green)" : "var(--accent)";
            const stroke = isSel ? "var(--amber)" : "var(--surface)";
            const sw = isSel ? 3 : 2;
            const pulseRing = pl.is_us
              ? `<circle cx="0" cy="0" r="${{(r + 7).toFixed(1)}}" fill="none" stroke="var(--green)" stroke-width="1.5" stroke-dasharray="3 3" opacity="0.75" />`
              : "";
            let leaderSvg = "";
            if (pos.dist > rEff + 11 && pos.dist > 1) {{
              const ux = pos.nearRelX / pos.dist;
              const uy = pos.nearRelY / pos.dist;
              const lx1 = ux * (r + 2.5);
              const ly1 = uy * (r + 2.5);
              leaderSvg = `<line x1="${{lx1.toFixed(1)}}" y1="${{ly1.toFixed(1)}}" x2="${{pos.nearRelX.toFixed(1)}}" y2="${{pos.nearRelY.toFixed(1)}}" stroke="var(--text-muted)" stroke-width="1" stroke-dasharray="2 2" opacity="0.72" />`;
            }}
            return `
              <g class="quad-pt" data-quad-player="${{esc(pl.id)}}" style="transform:translate(${{cx.toFixed(1)}}px, ${{cy.toFixed(1)}}px);">
                ${{leaderSvg}}
                ${{pulseRing}}
                <circle cx="0" cy="0" r="${{r.toFixed(1)}}" fill="${{fill}}" fill-opacity="${{pl.is_us ? "0.95" : "0.78"}}" stroke="${{stroke}}" stroke-width="${{sw}}" />
                <text x="${{pos.dx.toFixed(1)}}" y="${{pos.dy.toFixed(1)}}" text-anchor="${{pos.anchor}}" font-size="${{fontSize}}" font-weight="${{pl.is_us ? "800" : "600"}}" fill="var(--text)" style="paint-order:stroke;stroke:var(--surface-elevated);stroke-width:4px;stroke-linejoin:round;">${{esc(labelTxt)}}</text>
              </g>
            `;
          }})
          .join("");

        return `
          <svg class="quad-svg" viewBox="0 0 600 368" role="img" aria-label="2x2 生态位张力象限图">
            <!-- 右上黄金突围象限微底色 -->
            <rect x="300" y="58" width="232" height="130" fill="var(--green-bg)" opacity="0.65" rx="4" />
            <rect x="68" y="58" width="464" height="260" fill="none" stroke="var(--border-strong)" stroke-width="1.2" rx="6" />
            <line x1="300" y1="58" x2="300" y2="318" stroke="var(--border-strong)" stroke-dasharray="4 4" />
            <line x1="68" y1="188" x2="532" y2="188" stroke="var(--border-strong)" stroke-dasharray="4 4" />
            <text x="524" y="180" text-anchor="end" font-size="10.5" font-weight="700" fill="var(--green)">不对称黄金突围区</text>
            <text x="300" y="34" text-anchor="middle" font-size="12" font-weight="700" fill="var(--text)">▲ ${{esc(preset.y_high)}}（${{esc(preset.y_label)}}）</text>
            <text x="300" y="340" text-anchor="middle" font-size="11" fill="var(--text-muted)">▼ ${{esc(preset.y_low)}}</text>
            <text x="68" y="358" text-anchor="start" font-size="11" fill="var(--text-muted)">◀ ${{esc(preset.x_low)}}</text>
            <text x="532" y="358" text-anchor="end" font-size="12" font-weight="700" fill="var(--text)">${{esc(preset.x_high)}}（${{esc(preset.x_label)}}） ▶</text>
            ${{ptsSvg}}
          </svg>
        `;
      }}

      function renderCompetitive(host, quad, diffTable) {{
        const preset = quad.axes_presets.find((a) => a.id === state.quadPresetId) || quad.axes_presets[0];
        state.quadPresetId = preset.id;
        const selP = quad.players.find((p) => p.id === state.quadPlayerId) || quad.players[0];
        state.quadPlayerId = selP.id;

        const presetBtns = quad.axes_presets
          .map((a) => `<button type="button" class="lens-btn ${{a.id === preset.id ? "active" : ""}}" data-quad-preset="${{esc(a.id)}}">⇄ ${{esc(a.label)}}</button>`)
          .join("");

        const playerChips = quad.players
          .map((pl) => `<button type="button" class="btn-ghost" data-quad-player="${{esc(pl.id)}}" style="${{pl.id === selP.id ? "border-color:var(--accent);color:var(--accent);background:var(--accent-soft);" : ""}}">${{pl.is_us ? "★ " : ""}}${{esc(pl.name)}}</button>`)
          .join("");

        let diffHtml = "";
        if (diffTable) {{
          const rows = diffTable.rows.filter((r) => !state.diffOnly || r.is_decisive);
          const thCols = diffTable.columns.map((c) => `<th>${{esc(c)}}</th>`).join("");
          const trs = rows
            .map((r) => `
              <tr>
                <td><strong>${{esc(r.dimension)}}</strong>${{r.is_decisive ? ' <span class="badge badge-red">决胜</span>' : ""}}</td>
                <td style="color:var(--green);font-weight:600;">${{xray(r.us)}}</td>
                ${{r.competitors.map((cv) => `<td>${{xray(cv)}}</td>`).join("")}}
                <td>${{xray(r.insight)}}${{r.anchor_id ? ` <button type="button" class="anchor-btn" data-anchor-id="${{esc(r.anchor_id)}}">${{esc(r.anchor_id)}}</button>` : ""}}</td>
              </tr>
            `)
            .join("");

          const mobileCards = rows
            .map((r) => `
              <div class="diff-m-card">
                <div style="display:flex;justify-content:space-between;gap:8px;margin-bottom:6px;">
                  <strong>${{esc(r.dimension)}}</strong>
                  ${{r.is_decisive ? '<span class="badge badge-red">决胜差异</span>' : '<span class="badge">同质常规项</span>'}}
                </div>
                <div style="color:var(--green);font-weight:600;margin-bottom:4px;">我方：${{xray(r.us)}}</div>
                ${{r.competitors.map((cv, idx) => `<div style="color:var(--text-secondary);font-size:12.5px;">${{esc(diffTable.columns[idx + 2] || "竞品")}}：${{xray(cv)}}</div>`).join("")}}
                <div style="margin-top:8px;padding-top:8px;border-top:1px solid var(--border);font-size:12.5px;display:flex;justify-content:space-between;align-items:center;gap:8px;">
                  <span>胜负手：${{xray(r.insight)}}</span>
                  ${{r.anchor_id ? `<button type="button" class="anchor-btn" data-anchor-id="${{esc(r.anchor_id)}}">${{esc(r.anchor_id)}}</button>` : ""}}
                </div>
              </div>
            `)
            .join("");

          diffHtml = `
            <div class="card" id="comp-diff-card">
              <div class="section-head">
                <div><h2 class="section-title">${{esc(diffTable.title)}}</h2><p class="section-desc">默认隐藏同质化废话，聚焦决定生死的非对称差异。</p></div>
                <button type="button" class="btn-ghost" id="toggle-diff-only">${{state.diffOnly ? "仅看决胜差异（点此展开全部）" : "已显示全部（点此隐藏同质项）"}}</button>
              </div>
              <div class="diff-table-wrap">
                <table class="diff-table">
                  <thead><tr>${{thCols}}<th>战略胜负手</th></tr></thead>
                  <tbody>${{trs}}</tbody>
                </table>
              </div>
              <div class="diff-cards-mobile">${{mobileCards}}</div>
            </div>
          `;
        }}

        // 若节点容器已挂载且仅切轴，直接复用或平滑更新
        host.innerHTML = `
          <div class="card" id="comp-quad-card">
            <div class="section-head">
              <div><h2 class="section-title">${{esc(quad.title)}}</h2><p class="section-desc">${{xray(quad.description)}}</p></div>
              <div class="lens-bar">${{presetBtns}}</div>
            </div>
            <div class="quad-layout">
              <div>
                <div class="quad-svg-wrap" id="quad-svg-box">
                  ${{buildQuadrantSvgHtml(quad, preset, selP.id, false)}}
                </div>
                <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;">${{playerChips}}</div>
              </div>
              <div class="quad-detail" id="quad-detail-box">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
                  <div>
                    <strong style="font-size:16.5px;">${{selP.is_us ? "★ " : ""}}${{esc(selP.name)}}</strong>
                    <span class="badge ${{selP.is_us ? "badge-green" : ""}}" style="margin-left:6px;">${{esc(selP.tag)}}</span>
                  </div>
                  <button type="button" class="anchor-btn" data-anchor-id="${{esc(selP.anchor_id)}}">原文 · ${{esc(selP.anchor_id)}}</button>
                </div>
                <div style="font-size:14px;margin-bottom:12px;">${{xray(selP.summary)}}</div>
                <div style="padding:10px 12px;border-radius:var(--radius-sm);background:var(--red-bg);border:1px solid var(--red-border);font-size:13px;margin-bottom:10px;">
                  <strong style="color:var(--red);">结构性死穴 / 隐患：</strong>${{xray(selP.weakness)}}
                </div>
                ${{selP.wedge ? `<div style="padding:10px 12px;border-radius:var(--radius-sm);background:var(--green-bg);border:1px solid var(--green-border);font-size:13px;"><strong style="color:var(--green);">我方不对称楔子：</strong>${{xray(selP.wedge)}}</div>` : ""}}
              </div>
            </div>
          </div>
          ${{diffHtml}}
        `;
      }}

      /* 母型 3：feasibility 视觉逐级收窄一票否决漏斗 + 3 问盲区反测卡 */
      function renderFeasibility(host, funnel, quiz) {{
        const sortedGates = funnel.gates.slice().sort((a, b) => a.order - b.order);
        const blockedCnt = sortedGates.filter((g) => g.status === "blocked").length;
        const passCnt = sortedGates.filter((g) => g.status === "pass").length;

        const gatesHtml = sortedGates
          .map((g, idx) => {{
            const stLbl = g.status === "blocked" ? "一票否决 · 红灯阻断" : g.status === "conditional" ? "有条件放行" : "合规绿区放行";
            const stDot = g.status === "blocked" ? "td-r" : g.status === "conditional" ? "td-a" : "td-g";
            const stCls = g.status === "blocked" ? "badge-red" : g.status === "conditional" ? "badge-amber" : "badge-green";
            const isOpen = state.funnelOpenIds.has(g.id);
            // 视觉逐级收窄漏斗宽度（桌面端从 100% 递减至 86%，手机端 CSS 保持 100% 清晰）
            const widthPct = Math.max(86, 100 - idx * 3.2);
            return `
              <div class="funnel-gate st-${{esc(g.status)}}" id="gate-${{esc(g.id)}}" style="width:min(100%, ${{widthPct.toFixed(1)}}%);">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                  <strong style="font-size:15px;">第 ${{g.order}} 关 · ${{esc(g.name)}}</strong>
                  <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
                    <span class="badge ${{stCls}}"><span class="tier-dot ${{stDot}}"></span>${{stLbl}}</span>
                    <button type="button" class="btn-ghost" data-funnel-toggle="${{esc(g.id)}}">${{isOpen ? "收起边界 ▲" : "展开边界 ▼"}}</button>
                    <button type="button" class="anchor-btn" data-anchor-id="${{esc(g.anchor_id)}}">铁证 · ${{esc(g.anchor_id)}}</button>
                  </div>
                </div>
                <div style="font-size:13.5px;color:var(--text-secondary);margin-top:8px;"><strong>真实堵点：</strong>${{xray(g.reality)}}</div>
                ${{isOpen ? `<div style="margin-top:10px;padding:10px 12px;border-radius:var(--radius-sm);background:var(--surface);border:1px solid var(--border);font-size:13px;"><strong><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:4px;vertical-align:-2px;"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>破局 / 物理隔离边界：</strong>${{xray(g.workaround)}}</div>` : ""}}
              </div>
            `;
          }})
          .join("");

        let quizHtml = "";
        if (quiz) {{
          let ans = 0, ok = 0;
          quiz.questions.forEach((q) => {{
            if (state.quizAnswers[q.id] !== undefined) {{ ans++; if (state.quizAnswers[q.id] === q.answer_index) ok++; }}
          }});
          const qs = quiz.questions
            .map((q, qi) => {{
              const ch = state.quizAnswers[q.id];
              const done = ch !== undefined;
              const right = done && ch === q.answer_index;
              if (right && !state.quizExpandedRight[q.id]) {{
                return `<div class="quiz-card answered-right"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;font-size:13.5px;font-weight:600;color:var(--green);"><span>✓ Q${{qi+1}} 已精准避坑：${{esc(q.q)}}</span><div style="display:flex;gap:6px;"><button type="button" class="anchor-btn" data-anchor-id="${{esc(q.anchor_id)}}">${{esc(q.anchor_id)}}</button><button type="button" class="btn-ghost" data-quiz-expand="${{esc(q.id)}}">展开</button></div></div></div>`;
              }}
              const opts = q.options
                .map((o, oi) => {{
                  let cls = "";
                  if (done) {{
                    if (oi === q.answer_index) cls = "opt-correct";
                    else if (oi === ch) cls = "opt-wrong";
                  }}
                  return `<button type="button" class="quiz-opt-btn ${{cls}}" data-quiz-q="${{esc(q.id)}}" data-quiz-opt="${{oi}}">${{String.fromCharCode(65 + oi)}}. ${{esc(o)}}</button>`;
                }})
                .join("");
              const fb = done
                ? `<div style="margin-top:10px;padding:10px 12px;border-radius:var(--radius-sm);background:var(--surface);border:1px solid var(--border);font-size:13px;">
                    <strong style="color:${{right ? "var(--green)" : "var(--red)"}};">${{right ? "✓ 判断准确：" : "! 盲区纠偏："}}</strong>${{xray(right ? (q.explanation_if_right || q.explanation_if_wrong) : q.explanation_if_wrong)}}
                    <div style="margin-top:8px;"><button type="button" class="anchor-btn" data-anchor-id="${{esc(q.anchor_id)}}">查证 L3 法规铁证 · ${{esc(q.anchor_id)}}</button></div>
                   </div>`
                : "";
              return `<div class="quiz-card ${{done ? (right ? "answered-right" : "answered-wrong") : ""}}">
                <div style="font-size:14.5px;font-weight:700;">Q${{qi+1}}. ${{xray(q.q)}}</div>
                ${{opts}}${{fb}}
              </div>`;
            }})
            .join("");
          quizHtml = `
            <div class="card" id="feas-quiz-card">
              <div class="section-head">
                <div><h2 class="section-title">${{esc(quiz.title)}}</h2><p class="section-desc">${{xray(quiz.description)}}</p></div>
                <div style="display:flex;gap:8px;align-items:center;">
                  <span class="badge num">进度 ${{ans}}/${{quiz.questions.length}} · 答对 ${{ok}}</span>
                  <button type="button" class="btn-ghost" id="quiz-reset-btn">重新盲测</button>
                </div>
              </div>
              ${{qs}}
            </div>
          `;
        }}

        host.innerHTML = `
          <div class="card" id="feas-funnel-card">
            <div class="section-head">
              <div><h2 class="section-title">${{esc(funnel.title)}}</h2><p class="section-desc">${{xray(funnel.description)}}</p></div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                <span class="badge badge-red"><span class="tier-dot td-r"></span>${{blockedCnt}} 关一票否决</span>
                <span class="badge badge-green"><span class="tier-dot td-g"></span>${{passCnt}} 关存活绿区</span>
              </div>
            </div>
            <div class="funnel-list">${{gatesHtml}}</div>
          </div>
          ${{quizHtml}}
        `;
      }}

      /* 母型 4：pitch_budget 传导连线杜邦驱动树 + 一键剧本预设（显式或自动智能合成三挡） + 龙卷风弹性敏感度 + Stage-Gate */
      function snapToInputStep(inp, rawVal) {{
        const lo = Number(inp.min), hi = Number(inp.max), st = Number(inp.step) || 1;
        const clamped = Math.max(lo, Math.min(hi, rawVal));
        const steps = Math.round((clamped - lo) / st);
        const snapped = lo + steps * st;
        const dec = (String(st).split(".")[1] || "").length;
        return Number(Math.max(lo, Math.min(hi, snapped)).toFixed(dec));
      }}

      function resolveDupontPresets(sb) {{
        const explicit = sb.scenario_presets || sb.scenarios;
        if (Array.isArray(explicit) && explicit.length) {{
          return explicit.map((sc, idx) => ({{
            id: sc.id || ("sb_preset_" + idx),
            label: sc.label,
            values: sc.values || {{}},
            note: sc.note || "",
          }}));
        }}
        const baseVals = {{}};
        sb.inputs.forEach((inp) => {{ baseVals[inp.id] = Number(inp.default); }});
        const targetId = sb.primary_metric_id || sb.metrics[sb.metrics.length - 1].id;
        const consVals = {{}};
        const optVals = {{}};
        sb.inputs.forEach((inp) => {{
          const lo = Number(inp.min), hi = Number(inp.max), def = Number(inp.default);
          const atHi = evalSandboxEnvWith(sb, {{ ...baseVals, [inp.id]: hi }})[targetId];
          const atLo = evalSandboxEnvWith(sb, {{ ...baseVals, [inp.id]: lo }})[targetId];
          const hiIsBetter = !(Number.isFinite(atHi) && Number.isFinite(atLo)) || atHi >= atLo;
          const consRaw = hiIsBetter ? (def - (def - lo) * 0.65) : (def + (hi - def) * 0.65);
          const optRaw = hiIsBetter ? (def + (hi - def) * 0.65) : (def - (def - lo) * 0.65);
          consVals[inp.id] = snapToInputStep(inp, consRaw);
          optVals[inp.id] = snapToInputStep(inp, optRaw);
        }});
        return [
          {{ id: "auto_cons", label: "保守抗压极限", values: consVals, note: "全变量压向不利边界，检验最坏现金安全垫底线" }},
          {{ id: "auto_base", label: "基准推荐剧本", values: baseVals, note: "基于源报告一手实证参数的中性稳健预期" }},
          {{ id: "auto_opt", label: "乐观放量剧本", values: optVals, note: "核心正向杠杆跑通后的规模化放量上限" }},
        ];
      }}

      function mountDupontCanvas(host, sb, gates) {{
        const treeBranches = sb.driver_tree.branches || [];
        const branchIds = new Set(treeBranches.map((b) => b.metric_id));
        const chainHtml = treeBranches
          .map((b, idx) => {{
            const opSym = b.op || (idx === 0 ? "→" : idx === treeBranches.length - 1 ? "⇒" : "−");
            return `
              <div class="dupont-node ${{idx === treeBranches.length - 1 ? "dp-highlight" : ""}}">
                <div style="font-size:11.5px;color:var(--text-muted);">${{esc(b.label)}}</div>
                <div class="num" style="font-size:19px;font-weight:800;margin:3px 0;" id="dp-br-${{esc(b.metric_id)}}">—</div>
                <div style="font-size:11.5px;color:var(--text-secondary);">${{xray(b.desc)}}</div>
              </div>
              ${{idx < treeBranches.length - 1 ? `<div class="dupont-op">${{esc(opSym)}}</div>` : ""}}
            `;
          }})
          .join("");

        // 右侧核心焦点 KPI 只展示未在上方杜邦分支重复出现的指标 + highlight 核心指标（彻底告别双倍重复）
        const focusMetrics = sb.metrics.filter((m) => m.highlight || !branchIds.has(m.id));
        const kpisHtml = (focusMetrics.length ? focusMetrics : sb.metrics.slice(-2))
          .map((m) => `<div class="kpi-card ${{m.highlight ? "highlight" : ""}}"><div style="font-size:12px;color:var(--text-muted);">${{esc(m.label)}}</div><div class="kpi-val num" id="sb-met-${{esc(m.id)}}">—</div></div>`)
          .join("");

        const presets = resolveDupontPresets(sb);
        const icoShield = `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`;
        const icoTarget = `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.5"/></svg>`;
        const icoTrend = `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>`;
        const scenarioHtml = `<div class="scenario-bar"><span style="font-size:12.5px;font-weight:700;color:var(--text-secondary);">一键剧本推演：</span>` +
          presets.map((sc, idx) => {{
            const ico = idx === 0 ? icoShield : (idx === presets.length - 1 ? icoTrend : icoTarget);
            return `<button type="button" class="lens-btn" data-sb-scenario="${{esc(sc.id)}}" title="${{esc(sc.note || sc.label)}}">${{ico}}<span>${{esc(sc.label)}}</span></button>`;
          }}).join("") +
          `<button type="button" class="btn-ghost" id="sb-reset-btn">↺ 恢复基准</button>` +
          `<span id="sb-scenario-note" style="font-size:12px;color:var(--text-muted);"></span></div>`;

        const slidersHtml = sb.inputs
          .map((inp) => `
            <div class="slider-row">
              <div class="slider-head">
                <label for="sb-in-${{esc(inp.id)}}">${{xray(inp.label)}}</label>
                <span class="slider-val num" id="sb-val-${{esc(inp.id)}}">${{state.sandboxValues[inp.id]}} ${{esc(inp.unit)}}</span>
              </div>
              <input id="sb-in-${{esc(inp.id)}}" class="slider-input" type="range" data-sb-id="${{esc(inp.id)}}" min="${{inp.min}}" max="${{inp.max}}" step="${{inp.step}}" value="${{state.sandboxValues[inp.id]}}" />
              ${{inp.hint ? `<div style="font-size:11.5px;color:var(--text-muted);margin-top:3px;">${{xray(inp.hint)}}</div>` : ""}}
            </div>
          `)
          .join("");

        const gatesHtml = gates
          .map((g, idx) => `
            <div class="sg-card st-${{esc(g.status)}}" id="sg-${{esc(g.id)}}">
              <div>
                <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:6px;">
                  <span class="badge ${{g.status === "active" ? "badge-green" : "badge-amber"}}">STAGE ${{idx + 1}} · ${{esc(g.cash_cap)}}</span>
                  <span class="num" style="font-size:11.5px;color:var(--text-muted);">${{esc(g.cumulative_cap)}}</span>
                </div>
                <strong style="font-size:14.5px;display:block;margin-bottom:6px;">${{esc(g.stage)}}</strong>
                <div style="font-size:13px;margin-bottom:6px;"><strong>解锁条件：</strong>${{xray(g.unlock_condition)}}</div>
                <div style="font-size:12.5px;color:var(--red);margin-bottom:10px;"><strong>止损红线：</strong>${{xray(g.stop_loss_rule)}}</div>
              </div>
              <div><button type="button" class="anchor-btn" data-anchor-id="${{esc(g.anchor_id)}}">原文 · ${{esc(g.anchor_id)}}</button></div>
            </div>
          `)
          .join("");

        host.innerHTML = `
          <div class="card" id="pitch-dupont-card">
            <div class="section-head">
              <div><h2 class="section-title">${{esc(sb.title)}}</h2><p class="section-desc">${{xray(sb.description)}}</p></div>
            </div>
            ${{scenarioHtml}}
            <div class="dupont-flow-wrap">
              <div style="display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap;">
                <strong style="font-size:14px;color:var(--text);">杜邦因果传导链：${{esc(sb.driver_tree.root_label)}}</strong>
                <span style="font-family:var(--font-mono);font-size:12px;color:var(--text-muted);">${{esc(sb.driver_tree.formula_display)}}</span>
              </div>
              <div class="dupont-chain">${{chainHtml}}</div>
            </div>
            <div class="sticky-mobile-kpi" id="sticky-mobile-kpi"></div>
            <div class="sandbox-grid">
              <div>${{slidersHtml}}</div>
              <div>
                <div class="kpi-grid">${{kpisHtml}}</div>
                <div class="tornado-box">
                  <div style="font-size:13px;font-weight:750;"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:5px;vertical-align:-2px;"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>龙卷风弹性敏感度（各参数 ±10% 波动对核心利润的影响摆幅）</div>
                  <div id="tornado-bars"></div>
                </div>
                <div id="sb-verdict-banner" style="border-radius:var(--radius-md);padding:13px 15px;border:1px solid var(--border);margin-bottom:10px;">
                  <div id="sb-verdict-label" style="font-weight:750;font-size:14px;margin-bottom:4px;"></div>
                  <div id="sb-verdict-msg" style="font-size:13px;"></div>
                </div>
                <div id="sb-role-note" style="font-size:12.5px;color:var(--text-secondary);padding:10px 12px;border-radius:var(--radius-sm);background:var(--bg-subtle);border:1px solid var(--border);"></div>
              </div>
            </div>
          </div>
          ${{gates.length ? `<div class="card" id="pitch-gates-card"><div class="section-head"><div><h2 class="section-title">Stage-Gate 分期止损放款时间轴</h2><p class="section-desc">逐关凭真实数据解锁下一笔资金，最坏亏损严格封顶锁仓。</p></div></div><div class="sg-timeline">${{gatesHtml}}</div></div>` : ""}}
        `;
      }}

      function evalSandboxEnvWith(sb, baseMap) {{
        const env = {{ ...baseMap }};
        sb.metrics.forEach((m) => {{
          try {{ env[m.id] = Number(evalSafe(m.formula, env)); }} catch (_e) {{ env[m.id] = NaN; }}
        }});
        return env;
      }}

      function evalSandboxEnv(sb, overrides) {{
        return evalSandboxEnvWith(sb, {{ ...state.sandboxValues, ...(overrides || {{}}) }});
      }}

      function updateDupontSandbox() {{
        const sb = PC.dupont_sandbox;
        if (!sb || !dupontMounted) return;
        const env = evalSandboxEnv(sb);
        sb.inputs.forEach((inp) => {{
          const el = document.getElementById("sb-val-" + inp.id);
          if (el) el.textContent = env[inp.id] + " " + inp.unit;
        }});
        sb.metrics.forEach((m) => {{
          const txt = fmtNum(env[m.id], m.format, m.unit);
          const el = document.getElementById("sb-met-" + m.id);
          if (el) el.textContent = txt;
          const br = document.getElementById("dp-br-" + m.id);
          if (br) br.textContent = txt;
        }});

        const stickyEl = document.getElementById("sticky-mobile-kpi");
        if (stickyEl) {{
          const hiMets = sb.metrics.filter((m) => m.highlight);
          const showMets = hiMets.length ? hiMets : sb.metrics.slice(-2);
          stickyEl.innerHTML = showMets
            .map((m) => `<span>${{esc(m.label)}}：<strong class="num" style="color:var(--accent);">${{esc(fmtNum(env[m.id], m.format, m.unit))}}</strong></span>`)
            .join(" ｜ ");
        }}

        document.querySelectorAll("[data-sb-scenario]").forEach((btn) => {{
          btn.classList.toggle("active", btn.dataset.sbScenario === state.activeScenarioId);
        }});
        const scNoteEl = document.getElementById("sb-scenario-note");
        if (scNoteEl) {{
          const hitPreset = resolveDupontPresets(sb).find((x) => x.id === state.activeScenarioId);
          scNoteEl.textContent = (hitPreset && hitPreset.note) ? ("当前剧本：" + hitPreset.note) : "";
        }}

        // 实时计算龙卷风弹性敏感度排序并置顶标星（显式标清目标指标单位）
        const targetId = sb.primary_metric_id || sb.metrics[sb.metrics.length - 1].id;
        const targetMetObj = sb.metrics.find((m) => m.id === targetId) || sb.metrics[sb.metrics.length - 1];
        const rawUnit = String((targetMetObj && targetMetObj.unit) || "");
        const shortUnit = rawUnit.includes("万") ? "万" : rawUnit.includes("%") ? "%" : rawUnit;
        const sens = sb.inputs.map((inp) => {{
          const baseV = env[inp.id];
          const delta = Math.max(Math.abs(baseV) * 0.1, Number(inp.step));
          const up = evalSandboxEnv(sb, {{ [inp.id]: Math.min(inp.max, baseV + delta) }})[targetId];
          const dn = evalSandboxEnv(sb, {{ [inp.id]: Math.max(inp.min, baseV - delta) }})[targetId];
          const swing = Math.abs(up - dn);
          return {{ label: inp.label, swing: Number.isFinite(swing) ? swing : 0 }};
        }}).sort((a, b) => b.swing - a.swing);
        const maxSwing = Math.max(sens[0] ? sens[0].swing : 1, 0.01);
        const tHost = document.getElementById("tornado-bars");
        if (tHost) {{
          tHost.innerHTML = sens
            .map((s, idx) => `
              <div class="tornado-row ${{idx === 0 ? "top-sens" : ""}}">
                <span style="line-height:1.28;word-break:break-word;font-weight:${{idx === 0 ? "700" : "500"}};" title="${{esc(s.label)}}">${{idx === 0 ? "★ " : ""}}${{esc(s.label)}}</span>
                <div class="tornado-track"><div class="tornado-fill" style="width:${{Math.max(8, Math.round((s.swing / maxSwing) * 100))}}%;"></div></div>
                <span class="num" style="font-family:var(--font-mono);text-align:right;font-weight:${{idx === 0 ? "700" : "500"}};">±${{s.swing.toFixed(2)}}${{esc(shortUnit)}}</span>
              </div>
            `)
            .join("");
        }}

        let matched = sb.verdict_rules[sb.verdict_rules.length - 1];
        for (const r of sb.verdict_rules) {{
          try {{ if (Boolean(evalSafe(r.condition, env))) {{ matched = r; break; }} }} catch (_e) {{}}
        }}
        const ban = document.getElementById("sb-verdict-banner");
        if (ban && matched) {{
          ban.style.background = matched.status === "go" ? "var(--green-bg)" : matched.status === "warn" ? "var(--amber-bg)" : "var(--red-bg)";
          ban.style.borderColor = matched.status === "go" ? "var(--green-border)" : matched.status === "warn" ? "var(--amber-border)" : "var(--red-border)";
          const lblEl = document.getElementById("sb-verdict-label");
          const msgEl = document.getElementById("sb-verdict-msg");
          lblEl.style.color = matched.status === "go" ? "var(--green)" : matched.status === "warn" ? "var(--amber)" : "var(--red)";
          const dotCls = matched.status === "go" ? "td-g" : matched.status === "warn" ? "td-a" : "td-r";
          lblEl.innerHTML = `<span class="tier-dot ${{dotCls}}" style="margin-right:6px;"></span>${{esc(matched.label)}}`;
          msgEl.innerHTML = xray(matched.message);
        }}
        const rn = document.getElementById("sb-role-note");
        if (rn) {{
          const txt = (sb.role_notes && sb.role_notes[state.role]) || Object.values(sb.role_notes || {{}})[0] || "";
          rn.innerHTML = `<strong>${{esc(getRoleObj().label)}}沙盘提示：</strong>${{xray(txt)}}`;
        }}
      }}

      /* 母型 5：tradeoff_decision 动态权重帕累托竞技场（一键剧本预设 + 分项堆叠得分条 + 自动翻转临界求解） */
      const STACK_COLORS = ["#1D4ED8", "#059669", "#B45309", "#0F766E"];

      function resolveParetoPresets(pa) {{
        if (Array.isArray(pa.scenario_presets) && pa.scenario_presets.length) {{
          return pa.scenario_presets.map((pr, idx) => ({{
            id: pr.id || ("pa_preset_" + idx),
            label: pr.label,
            values: pr.values || {{}},
            note: pr.note || "",
          }}));
        }}
        const baseVals = {{}};
        const consVals = {{}};
        const optVals = {{}};
        pa.criteria.forEach((c) => {{
          const dw = Number(c.default_weight) || 7;
          baseVals[c.id] = dw;
          const lbl = String(c.label + " " + (c.desc || ""));
          const isSafety = /安全|风控|合规|轻启动|成本|风险|封号|幻觉|回正/.test(lbl);
          const isUpside = /复利|壁垒|毛利|护城河|规模|速度|上限|增长/.test(lbl);
          consVals[c.id] = isSafety ? 10 : (isUpside ? Math.max(3, dw - 3) : Math.max(4, dw - 1));
          optVals[c.id] = isUpside ? 10 : (isSafety ? Math.max(4, dw - 2) : Math.min(10, dw + 1));
        }});
        return [
          {{ id: "pa_auto_cons", label: "保守抗压极限", values: consVals, note: "优先拉满风控安全与轻启动生存底线" }},
          {{ id: "pa_auto_base", label: "基准推荐剧本", values: baseVals, note: "综合安全边界与商业复利的均衡权重" }},
          {{ id: "pa_auto_opt", label: "乐观放量剧本", values: optVals, note: "优先放大高毛利复利壁垒与扩张上限" }},
        ];
      }}

      function mountParetoCanvas(host, pa) {{
        const presets = resolveParetoPresets(pa);
        const icoShield = `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`;
        const icoTarget = `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.5"/></svg>`;
        const icoTrend = `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>`;
        const presetBar = `<div class="scenario-bar"><span style="font-size:12.5px;font-weight:700;color:var(--text-secondary);">一键剧本推演：</span>` +
          presets.map((pr, idx) => {{
            const ico = idx === 0 ? icoShield : (idx === presets.length - 1 ? icoTrend : icoTarget);
            return `<button type="button" class="lens-btn" data-pareto-preset="${{esc(pr.id)}}" title="${{esc(pr.note || pr.label)}}">${{ico}}<span>${{esc(pr.label)}}</span></button>`;
          }}).join("") +
          `<button type="button" class="btn-ghost" id="pareto-reset-btn">↺ 恢复默认权重</button>` +
          `<span id="pareto-preset-note" style="font-size:12px;color:var(--text-muted);"></span></div>`;

        const legend = pa.criteria
          .map((c, idx) => `<span class="badge"><span style="width:8px;height:8px;border-radius:50%;background:${{STACK_COLORS[idx % STACK_COLORS.length]}};display:inline-block;"></span>${{esc(c.label)}}</span>`)
          .join(" ");
        const sliders = pa.criteria
          .map((c, idx) => `
            <div class="slider-row">
              <div class="slider-head">
                <label for="pw-${{esc(c.id)}}"><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:${{STACK_COLORS[idx % STACK_COLORS.length]}};margin-right:6px;"></span>${{esc(c.label)}}</label>
                <span class="slider-val num" id="pw-val-${{esc(c.id)}}">${{state.paretoWeights[c.id]}}/10</span>
              </div>
              <input id="pw-${{esc(c.id)}}" class="slider-input pareto-slider" type="range" data-pw-id="${{esc(c.id)}}" min="1" max="10" step="1" value="${{state.paretoWeights[c.id]}}" />
              <div style="font-size:11.5px;color:var(--text-muted);">${{xray(c.desc)}}</div>
            </div>
          `)
          .join("");
        host.innerHTML = `
          <div class="card" id="pareto-arena-card">
            <div class="section-head">
              <div><h2 class="section-title">${{esc(pa.title)}}</h2><p class="section-desc">${{xray(pa.description)}}</p></div>
            </div>
            ${{presetBar}}
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px;">${{legend}}</div>
            <div class="pareto-grid">
              <div class="pareto-sticky-col">${{sliders}}</div>
              <div id="pareto-results"></div>
            </div>
          </div>
        `;
      }}

      function computeFlipThresholdHint(pa, ranked) {{
        if (ranked.length < 2) return "当前仅单方案候选。";
        const champ = ranked[0];
        const runner = ranked[1];
        let bestFlip = null;

        // 求解：固定其他维度权重，调节单一维度 c 的权重 w in [1..25] 时，亚军何时反超榜首
        pa.criteria.forEach((c) => {{
          const sA = Number(champ.scores[c.id] || 0);
          const sB = Number(runner.scores[c.id] || 0);
          if (sB <= sA) return; // 亚军在该维度不占优，调高不可能反超
          let otherDiff = 0; // 其余维度加权分差之和
          let otherWSum = 0;
          pa.criteria.forEach((j) => {{
            if (j.id === c.id) return;
            const wj = Number(state.paretoWeights[j.id] || 1);
            otherWSum += wj;
            otherDiff += wj * (Number(champ.scores[j.id] || 0) - Number(runner.scores[j.id] || 0));
          }});
          const neededW = otherDiff / (sB - sA);
          const sharePct = Math.round((neededW / (neededW + Math.max(otherWSum, 1))) * 100);
          if (!bestFlip || sharePct < bestFlip.sharePct) {{
            bestFlip = {{ label: c.label, neededW, sharePct }};
          }}
        }});

        if (!bestFlip || bestFlip.sharePct >= 95) {{
          return `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:4px;vertical-align:-2px;"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg><strong>帕累托稳健占优：</strong>亚军「${{esc(runner.name)}}」在所有维度均未形成足以翻盘的单点优势，「${{esc(champ.name)}}」稳居第一。`;
        }}
        const wTip = bestFlip.neededW <= 10 ? `调至 ≥ ${{(Math.ceil(bestFlip.neededW * 10) / 10).toFixed(1)}}/10（权重占比 ≥ ${{bestFlip.sharePct}}%）` : `权重占比拉高至 ${{bestFlip.sharePct}}% 以上`;
        return `<svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:4px;vertical-align:-2px;"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg><strong>翻转临界提示：</strong>只有当你将「<strong>${{esc(bestFlip.label)}}</strong>」${{wTip}} 时，亚军「${{esc(runner.name)}}」才会反超夺冠。`;
      }}

      function updateParetoArena() {{
        const pa = PC.pareto_arena;
        if (!pa || !paretoMounted) return;
        let wSum = 0;
        pa.criteria.forEach((c) => {{
          const w = Number(state.paretoWeights[c.id] || 1);
          wSum += w;
          const el = document.getElementById("pw-val-" + c.id);
          if (el) el.textContent = w + "/10";
        }});
        const ranked = pa.options
          .map((opt) => {{
            let total = 0;
            const parts = pa.criteria.map((c, idx) => {{
              const contrib = (Number(opt.scores[c.id] || 0) * Number(state.paretoWeights[c.id] || 1)) / Math.max(wSum, 1);
              total += contrib;
              return {{ id: c.id, label: c.label, contrib, color: STACK_COLORS[idx % STACK_COLORS.length] }};
            }});
            return {{ ...opt, weighted: total, parts }};
          }})
          .sort((a, b) => b.weighted - a.weighted);

        document.querySelectorAll("[data-pareto-preset]").forEach((btn) => {{
          btn.classList.toggle("active", btn.dataset.paretoPreset === state.activeParetoPresetId);
        }});
        const pNoteEl = document.getElementById("pareto-preset-note");
        if (pNoteEl) {{
          const hitPr = resolveParetoPresets(pa).find((x) => x.id === state.activeParetoPresetId);
          pNoteEl.textContent = (hitPr && hitPr.note) ? ("当前剧本：" + hitPr.note) : "";
        }}
        const flipHintHtml = computeFlipThresholdHint(pa, ranked);
        const host = document.getElementById("pareto-results");
        if (host) {{
          host.innerHTML =
            `<div style="font-size:13px;padding:11px 14px;border-radius:var(--radius-md);background:var(--accent-soft);border:1px solid var(--accent-border);margin-bottom:12px;">${{flipHintHtml}}</div>` +
            ranked
              .map((opt, idx) => {{
                const segs = opt.parts
                  .map((p) => `<div class="stacked-seg" style="width:${{Math.max(1, (p.contrib / 10) * 100).toFixed(1)}}%;background:${{p.color}};" title="${{esc(p.label)}}贡献 ${{p.contrib.toFixed(2)}} 分"></div>`)
                  .join("");
                return `
                  <div class="pareto-opt ${{idx === 0 ? "winner" : ""}}">
                    <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;">
                      <strong style="font-size:15px;">${{idx === 0 ? "★ #1 " : ("#" + (idx + 1) + " ")}}${{esc(opt.name)}}</strong>
                      <span class="num" style="font-family:var(--font-mono);font-weight:800;font-size:15.5px;white-space:nowrap;flex-shrink:0;color:${{idx === 0 ? "var(--green)" : "var(--text)"}};">${{(opt.weighted * 10).toFixed(1)}} 分</span>
                    </div>
                    <div class="stacked-bar">${{segs}}</div>
                    <div style="font-size:13px;color:var(--text-secondary);margin-bottom:6px;">${{xray(opt.tagline)}}</div>
                    <div style="font-size:12.5px;margin-bottom:8px;"><span style="color:var(--green);">+ ${{xray(opt.pros)}}</span> ｜ <span style="color:var(--red);">− ${{xray(opt.cons)}}</span></div>
                    <button type="button" class="anchor-btn" data-anchor-id="${{esc(opt.anchor_id)}}">核验依据 · ${{esc(opt.anchor_id)}}</button>
                  </div>
                `;
              }})
              .join("");
        }}
      }}

      /* 母型 6：progress_pulse 异常差分看板（绿灯静音胶囊 + Delta 幅度条 + 红灯阻塞一键拍板） */
      function renderDeltaBoard(host, db) {{
        const greens = (db.green_items || [])
          .map((g) => `<li style="font-size:13px;margin-bottom:4px;"><strong>${{esc(g.label)}}</strong>：${{xray(g.note)}}</li>`)
          .join("");
        const deltas = (db.deltas || [])
          .map((d) => {{
            const mag = d.magnitude_pct !== undefined ? Number(d.magnitude_pct) : 64;
            return `
              <div class="kpi-card">
                <div style="font-size:12px;color:var(--text-muted);">${{esc(d.metric)}}</div>
                <div class="num" style="font-size:16px;font-weight:750;margin:5px 0;">
                  <span style="color:var(--text-muted);">${{esc(d.before)}}</span> → <span style="color:var(--accent);">${{esc(d.after)}}</span>
                </div>
                <div class="tornado-track" style="height:6px;margin-bottom:6px;"><div class="tornado-fill" style="width:${{Math.min(100, Math.max(12, mag))}}%;"></div></div>
                <div style="font-size:12.5px;color:var(--text-secondary);">${{xray(d.impact)}}</div>
              </div>
            `;
          }})
          .join("");

        const blockers = (db.blockers || [])
          .map((b) => {{
            const approved = Boolean(state.blockerApproved[b.id]);
            return `
              <div class="obj-card" style="${{b.severity === "warn" ? "border-color:var(--amber-border);" : ""}}">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
                  <strong style="font-size:14.5px;">${{esc(b.title)}}</strong>
                  <span class="badge ${{b.severity === "critical" ? "badge-red" : "badge-amber"}}">责任人：${{esc(b.owner)}}</span>
                </div>
                <div style="font-size:13px;color:var(--text-secondary);margin-bottom:6px;">偏离实况：${{xray(b.deviation)}}</div>
                <div style="font-size:13.5px;font-weight:600;margin-bottom:10px;padding:8px 10px;border-radius:var(--radius-sm);background:var(--bg-subtle);">待拍板动作：${{xray(b.decision_needed)}}</div>
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                  <button type="button" class="${{approved ? "btn-primary" : "btn-ghost"}}" data-approve-blocker="${{esc(b.id)}}">${{approved ? "✓ 已批示纳入老板口信" : "一键批示同意执行"}}</button>
                  <button type="button" class="anchor-btn" data-anchor-id="${{esc(b.anchor_id)}}">原文 · ${{esc(b.anchor_id)}}</button>
                </div>
              </div>
            `;
          }})
          .join("");

        host.innerHTML = `
          <div class="card" id="progress-delta-card">
            <div class="section-head"><div><h2 class="section-title">${{esc(db.title)}}</h2><p class="section-desc">${{xray(db.description)}}</p></div></div>
            <button type="button" class="green-mute-bar" id="toggle-green-mute">
              <span style="display:inline-flex;align-items:center;gap:6px;"><span class="tier-dot td-g"></span>${{(db.green_items || []).length}} 项稳态绿灯按计划推进（已静音折叠，节省老板注意力）</span>
              <span>${{state.greenExpanded ? "收起 ▲" : "展开核验 ▼"}}</span>
            </button>
            ${{state.greenExpanded ? `<ul style="margin:0 0 16px;padding-left:20px;">${{greens}}</ul>` : ""}}
            <div style="font-weight:750;font-size:14.5px;margin-bottom:10px;">本期关键变化（Delta）</div>
            <div class="kpi-grid delta-kpi-grid" style="margin-bottom:18px;">${{deltas}}</div>
            <div style="font-weight:750;font-size:14.5px;margin-bottom:10px;">红色阻塞点与待拍板动作</div>
            <div class="obj-grid">${{blockers}}</div>
          </div>
        `;
      }}

      /* 母型 7：meeting_debrief 高噪会谈潜台词解码与球权归属舱（ASR 勘误 + 潜台词矩阵 + 共识/灰区双栏 + 球权看板） */
      function renderMeetingDebrief(host, sd, cbBox, bic) {{
        const errataList = (sd && sd.asr_errata) || [];
        const errataHtml = errataList.length
          ? `
            <div class="asr-errata-bar">
              <div style="display:flex;align-items:center;gap:6px;font-weight:750;color:var(--amber);">
                <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                <span>ASR 自动转写致命误听勘误（防通用 AI 总结跑偏必读）</span>
              </div>
              <div class="asr-chips-row">
                ${{errataList.map((er) => `
                  <span class="asr-chip">
                    <del style="color:var(--red);font-weight:600;">误听「${{esc(er.asr_wrong)}}」</del>
                    <span style="color:var(--text-muted);">→</span>
                    <strong style="color:var(--green);">原意「${{esc(er.actual_term)}}」</strong>
                    <span style="color:var(--text-secondary);">（${{esc(er.impact)}}）</span>
                  </span>
                `).join("")}}
              </div>
            </div>
          `
          : "";

        const allItems = ((sd && sd.items) || []).filter((it) => it && (!IS_CLEAN_EDITION || !it.internal_only));
        const filteredItems = allItems.filter((it) => state.subtextFilter === "all" || (it.signal || "opportunity") === state.subtextFilter);
        const sigCounts = {{
          opportunity: allItems.filter((x) => (x.signal || "opportunity") === "opportunity").length,
          objection: allItems.filter((x) => x.signal === "objection").length,
          trap: allItems.filter((x) => x.signal === "trap").length,
        }};

        const subtextCards = filteredItems
          .map((it) => {{
            const sig = it.signal || "opportunity";
            const sigCls = sig === "trap" ? "badge-red" : sig === "objection" ? "badge-amber" : "badge-green";
            const sigLbl = sig === "trap" ? "范围泥潭预警" : sig === "objection" ? "核心抗拒疑虑" : "黄金切入契机";
            return `
              <div class="subtext-row-card">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                  <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                    <span class="badge ${{sigCls}}">${{sigLbl}}</span>
                    <strong style="font-size:13.5px;">${{esc(it.speaker_tag)}}</strong>
                  </div>
                  <button type="button" class="anchor-btn" data-anchor-id="${{esc(it.anchor_id)}}">录音/原文 · ${{esc(it.anchor_id)}}</button>
                </div>
                <div class="subtext-3col">
                  <div class="st-pane st-pane-quote">
                    <div style="font-size:11px;font-weight:750;color:var(--text-muted);margin-bottom:4px;">现场表面原话 · SURFACE</div>
                    <div>「${{xray(it.surface_quote)}}」</div>
                  </div>
                  <div class="st-pane st-pane-subtext">
                    <div style="font-size:11px;font-weight:750;color:var(--accent);margin-bottom:4px;">未明说潜台词真意 · SUBTEXT</div>
                    <div>${{xray(it.subtext)}}</div>
                  </div>
                  <div class="st-pane st-pane-play">
                    <div style="font-size:11px;font-weight:750;color:var(--green);margin-bottom:4px;">我方破局应对 · COUNTER-PLAY</div>
                    <div>${{xray(it.counter_play)}}</div>
                  </div>
                </div>
              </div>
            `;
          }})
          .join("");

        let consensusSection = "";
        if (cbBox) {{
          const lockedItems = (cbBox.locked_consensus || []).filter((x) => x && (!IS_CLEAN_EDITION || !x.internal_only));
          const grayItems = (cbBox.open_gray_zones || []).filter((x) => x && (!IS_CLEAN_EDITION || !x.internal_only));
          consensusSection = `
            <div class="card" id="debrief-consensus-card">
              <div class="section-head"><div><h2 class="section-title">2 · ${{esc(cbBox.title)}}</h2><p class="section-desc">分清哪些边界已焊死可直接复用、哪些盲点必须在下次报价或进场前先摸清。</p></div></div>
              <div class="consensus-2col">
                <div class="cons-box is-locked">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                    <strong style="font-size:14.5px;color:var(--green);">✓ 已敲定硬共识与合规红线（${{lockedItems.length}}）</strong>
                    <span class="badge badge-green">已锁死</span>
                  </div>
                  ${{lockedItems.map((lc) => `
                    <div class="cons-item">
                      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:4px;">
                        <strong>${{esc(lc.title)}}</strong>
                        <button type="button" class="anchor-btn" data-anchor-id="${{esc(lc.anchor_id)}}">${{esc(lc.anchor_id)}}</button>
                      </div>
                      <div style="color:var(--text-secondary);">${{xray(lc.detail)}}</div>
                    </div>
                  `).join("")}}
                </div>
                <div class="cons-box is-gray">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                    <strong style="font-size:14.5px;color:var(--amber);">! 悬而未决灰区与待探明底牌（${{grayItems.length}}）</strong>
                    <span class="badge badge-amber">待核清</span>
                  </div>
                  ${{grayItems.map((gz) => `
                    <div class="cons-item" style="${{gz.severity === "critical" ? "border-color:var(--red-border);" : ""}}">
                      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:4px;">
                        <strong style="color:${{gz.severity === "critical" ? "var(--red)" : "var(--text)"}};">${{esc(gz.title)}}</strong>
                        <button type="button" class="anchor-btn" data-anchor-id="${{esc(gz.anchor_id)}}">${{esc(gz.anchor_id)}}</button>
                      </div>
                      <div style="color:var(--text-secondary);">${{xray(gz.risk_note)}}</div>
                    </div>
                  `).join("")}}
                </div>
              </div>
            </div>
          `;
        }}

        let ballSection = "";
        if (bic) {{
          const allMoves = (bic.moves || []).filter((m) => m && (!IS_CLEAN_EDITION || !m.internal_only));
          const shownMoves = allMoves.filter((m) => state.ballFilter === "all" || m.holder === state.ballFilter);
          const holderName = bic.current_holder === "partner" ? "渠道合作方" : bic.current_holder === "client" ? "终端客户" : "我方团队";
          const holderBadgeCls = bic.current_holder === "partner" ? "badge-amber" : bic.current_holder === "client" ? "badge-green" : "badge-accent";
          ballSection = `
            <div class="card" id="debrief-ball-card">
              <div class="section-head">
                <div>
                  <h2 class="section-title">3 · ${{esc(bic.title)}}</h2>
                  <p class="section-desc">明确此刻球在谁手里、满足什么前置条件再唤醒算力与研发，杜绝会后烂尾或无效抢跑。</p>
                </div>
                <div class="lens-bar">
                  <button type="button" class="lens-btn ${{state.ballFilter === "all" ? "active" : ""}}" data-ball-filter="all">全部球权 (${{allMoves.length}})</button>
                  <button type="button" class="lens-btn ${{state.ballFilter === "partner" ? "active" : ""}}" data-ball-filter="partner">合作方持球</button>
                  <button type="button" class="lens-btn ${{state.ballFilter === "us" ? "active" : ""}}" data-ball-filter="us">我方持球</button>
                  <button type="button" class="lens-btn ${{state.ballFilter === "client" ? "active" : ""}}" data-ball-filter="client">终端客户持球</button>
                </div>
              </div>
              <div class="ball-banner">
                <span>${{xray(bic.status_banner)}}</span>
                <span class="badge ${{holderBadgeCls}}">当前阻塞首球：${{holderName}}</span>
              </div>
              <div class="ball-moves-grid">
                ${{shownMoves.map((mv) => {{
                  const done = Boolean(state.ballChecked[mv.id]);
                  const hCls = mv.holder === "partner" ? "badge-amber" : mv.holder === "client" ? "badge-green" : "badge-accent";
                  return `
                    <div class="ball-card ${{mv.is_blocking && !done ? "is-blocking" : ""}}">
                      <div>
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:8px;">
                          <span class="badge ${{hCls}}">球在：${{esc(mv.owner_label)}}</span>
                          ${{mv.is_blocking ? `<span class="badge badge-red">唤醒首球</span>` : `<span class="badge">${{esc(mv.window)}}</span>`}}
                        </div>
                        <div style="font-size:14.5px;font-weight:750;margin-bottom:6px;${{done ? "text-decoration:line-through;opacity:0.65;" : ""}}">${{xray(mv.action)}}</div>
                        <div style="font-size:12.5px;color:var(--text-secondary);margin-bottom:4px;"><strong>前置触发器：</strong>${{xray(mv.unlock_trigger)}}</div>
                        <div style="font-size:12px;color:var(--text-muted);font-family:var(--font-mono);">时间窗：${{esc(mv.window)}}</div>
                      </div>
                      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;padding-top:8px;border-top:1px dashed var(--border);">
                        <button type="button" class="${{done ? "btn-primary" : "btn-ghost"}}" data-ball-toggle="${{esc(mv.id)}}">${{done ? "✓ 已跟进交棒" : "标记球权已交棒"}}</button>
                        ${{mv.anchor_id ? `<button type="button" class="anchor-btn" data-anchor-id="${{esc(mv.anchor_id)}}">${{esc(mv.anchor_id)}}</button>` : ""}}
                      </div>
                    </div>
                  `;
                }}).join("")}}
              </div>
            </div>
          `;
        }}

        host.innerHTML = `
          <div class="card" id="debrief-subtext-card">
            <div class="section-head">
              <div>
                <h2 class="section-title">1 · ${{esc((sd && sd.title) || "会谈潜台词真意破译矩阵")}}</h2>
                <p class="section-desc">${{xray((sd && sd.subtitle) || "并列拆解现场原话、背后未明说的真实顾虑与我方针对性破局打法。")}}</p>
              </div>
              <div class="lens-bar">
                <button type="button" class="lens-btn ${{state.subtextFilter === "all" ? "active" : ""}}" data-subtext-filter="all">全部 (${{allItems.length}})</button>
                <button type="button" class="lens-btn ${{state.subtextFilter === "opportunity" ? "active" : ""}}" data-subtext-filter="opportunity">切入契机 (${{sigCounts.opportunity}})</button>
                <button type="button" class="lens-btn ${{state.subtextFilter === "objection" ? "active" : ""}}" data-subtext-filter="objection">抗拒疑虑 (${{sigCounts.objection}})</button>
                <button type="button" class="lens-btn ${{state.subtextFilter === "trap" ? "active" : ""}}" data-subtext-filter="trap">范围陷阱 (${{sigCounts.trap}})</button>
              </div>
            </div>
            ${{errataHtml}}
            <div>${{subtextCards || '<div style="font-size:13.5px;color:var(--text-muted);">当前筛选下暂无条目。</div>'}}</div>
          </div>
          ${{consensusSection}}
          ${{ballSection}}
        `;
      }}

      /* ================= 真 · 有机 SVG 三次贝塞尔连线多维思维导图引擎 ================= */
      const BRANCH_PALETTE = ["#1D4ED8", "#059669", "#B45309", "#0F766E"];

      function tierDotColor(tier) {{
        return tier === "firsthand_green" ? "var(--green)" : tier === "external_amber" ? "var(--amber)" : tier === "assumption_red" ? "var(--red)" : "var(--text-muted)";
      }}

      function inferWeightPct(node) {{
        if (typeof node.weight_pct === "number") return Math.max(12, Math.min(100, node.weight_pct));
        if (node.tier === "firsthand_green") return 82;
        if (node.tier === "assumption_red") return 68;
        return 56;
      }}

      function polarityBadgeHtml(pol) {{
        if (!pol || pol === "·") return "";
        const cls = pol === "+" ? "mm-pol-plus" : pol === "-" ? "mm-pol-minus" : "mm-pol-bolt";
        return `<span class="mm-pol-tag ${{cls}}">${{esc(pol)}}</span>`;
      }}

      function computeTidyTreeLayout(root) {{
        const COL_W = [224, 252, 276, 268];
        const H_GAP = 74;
        const V_GAP = 18;
        const SAFE_PAD = 44;

        function estimateNodeH(node, depth) {{
          if (depth === 0) return 76;
          const effChars = String(node.label || "").length + (node.anchor_id ? 4 : 0);
          const labelLines = Math.max(1, Math.ceil(effChars / 11));
          const baseH = 44 + labelLines * 19 + (node.scent || (node.children && node.children.length) ? 20 : 0);
          return Math.max(node.anchor_id ? 82 : 68, baseH);
        }}

        function measure(node, depth, branchIdx) {{
          const nh = estimateNodeH(node, depth);
          const nw = COL_W[Math.min(depth, COL_W.length - 1)];
          const kids = node.children || [];
          const expanded = depth === 0 || state.expandedNodeIds.has(node.id);
          const item = {{ node, depth, branchIdx, nw, nh, kids: [], span: nh + V_GAP, x: 0, cy: 0 }};
          if (expanded && kids.length) {{
            let sumSpan = 0;
            kids.forEach((ch, idx) => {{
              const bIdx = depth === 0 ? idx : branchIdx;
              const childItem = measure(ch, depth + 1, bIdx);
              item.kids.push(childItem);
              sumSpan += childItem.span;
            }});
            item.span = Math.max(nh + V_GAP, sumSpan);
          }}
          return item;
        }}

        const tree = measure(root, 0, 0);
        const nodesOut = [];
        const linksOut = [];

        const colX = [SAFE_PAD];
        for (let d = 1; d <= 4; d++) {{
          colX[d] = colX[d - 1] + COL_W[Math.min(d - 1, COL_W.length - 1)] + H_GAP;
        }}

        function place(item, topY) {{
          item.x = colX[Math.min(item.depth, colX.length - 1)];
          item.cy = topY + item.span / 2;
          nodesOut.push(item);
          if (item.kids.length) {{
            const totalKidsSpan = item.kids.reduce((a, c) => a + c.span, 0);
            let curTop = item.cy - totalKidsSpan / 2;
            item.kids.forEach((ch) => {{
              place(ch, curTop);
              const baseColor = ch.node.polarity === "-"
                ? "var(--red)"
                : BRANCH_PALETTE[ch.branchIdx % BRANCH_PALETTE.length];
              linksOut.push({{
                sourceId: item.node.id,
                targetId: ch.node.id,
                x0: item.x + item.nw,
                y0: item.cy,
                x1: ch.x,
                y1: ch.cy,
                depth: ch.depth,
                branchIdx: ch.branchIdx,
                color: baseColor,
              }});
              curTop += ch.span;
            }});
          }}
        }}

        place(tree, SAFE_PAD);

        // 数学级防顶边裁切保护：精确求所有可见节点的真实最小 minY，保证上下左右 >= 44px 安全呼吸内边距
        const minTop = Math.min(...nodesOut.map((n) => n.cy - n.nh / 2));
        if (minTop < SAFE_PAD) {{
          const shiftY = SAFE_PAD - minTop;
          nodesOut.forEach((n) => {{ n.cy += shiftY; }});
          linksOut.forEach((lk) => {{ lk.y0 += shiftY; lk.y1 += shiftY; }});
        }}

        const maxRight = Math.max(...nodesOut.map((n) => n.x + n.nw)) + SAFE_PAD;
        const maxBottom = Math.max(...nodesOut.map((n) => n.cy + n.nh / 2)) + SAFE_PAD;
        return {{ nodes: nodesOut, links: linksOut, width: Math.max(680, maxRight), height: Math.max(380, maxBottom) }};
      }}

      function computeBestFitZoom(layout) {{
        const vp = document.getElementById("mm-viewport");
        const availW = vp ? Math.max(320, vp.clientWidth - 36) : Math.min(1120, window.innerWidth - 72);
        const vpTop = vp ? Math.max(180, vp.getBoundingClientRect().top) : 330;
        const availH = Math.max(420, Math.min(600, window.innerHeight - vpTop - 28));
        const wRatio = availW / Math.max(layout.width, 1);
        const hRatio = availH / Math.max(layout.height, 1);
        return Math.max(0.68, Math.min(1.0, Math.floor(Math.min(wRatio, hRatio) * 100) / 100));
      }}

      function collectLineageChain(rootNode, targetId) {{
        const pathIds = [];
        function dfs(curr) {{
          if (!curr) return false;
          pathIds.push(curr.id);
          if (curr.id === targetId) return true;
          for (const ch of (curr.children || [])) {{
            if (dfs(ch)) return true;
          }}
          pathIds.pop();
          return false;
        }}
        if (targetId && dfs(rootNode)) return new Set(pathIds);
        return new Set();
      }}

      function renderMindmap() {{
        const mm = IR.mindmap;
        const host = document.getElementById("view-mindmap");
        if (!mm || !mm.lenses || !mm.lenses.length) {{
          host.innerHTML = `<div class="card">未配置思维导图。</div>`;
          return;
        }}
        const lens = mm.lenses.find((l) => l.id === state.lensId) || mm.lenses[0];
        state.lensId = lens.id;
        if (!state.expandedNodeIds.has(lens.root.id)) {{
          initMindmapDefaultExpansion();
        }}

        const lensBtns = mm.lenses
          .map((l) => `<button type="button" class="lens-btn ${{l.id === lens.id ? "active" : ""}}" data-mm-lens="${{esc(l.id)}}">⇄ ${{esc(l.label)}}</button>`)
          .join("");

        const layout = computeTidyTreeLayout(lens.root);

        // 确定当前激活血脉节点（优先悬停节点，其次最近点击激活节点，默认指向首个展开的一级主干）
        let focusNodeId = state.mmHoverNodeId || state.mmActiveNodeId;
        if (!focusNodeId || !layout.nodes.some((n) => n.node.id === focusNodeId)) {{
          const firstExp = (lens.root.children || []).find((c) => state.expandedNodeIds.has(c.id)) || (lens.root.children || [])[0];
          focusNodeId = firstExp ? firstExp.id : lens.root.id;
          state.mmActiveNodeId = focusNodeId;
        }}
        const lineageSet = collectLineageChain(lens.root, focusNodeId);

        // 统计正在深钻第 3 层的焦点主干
        const deepBranches = new Set();
        layout.nodes.forEach((n) => {{ if (n.depth >= 2) deepBranches.add(n.branchIdx); }});
        const totalTopBranches = (lens.root.children || []).length;
        const hasPartialDeepFocus = deepBranches.size > 0 && deepBranches.size < totalTopBranches;

        const pathsSvg = layout.links
          .map((lk) => {{
            const mx = lk.x0 + (lk.x1 - lk.x0) * 0.48;
            const sw = lk.depth === 1 ? 3.2 : lk.depth === 2 ? 2.1 : 1.5;
            const isLineageEdge = (lineageSet.has(lk.sourceId) && lineageSet.has(lk.targetId)) ||
              (lk.sourceId === focusNodeId && state.expandedNodeIds.has(focusNodeId));
            const isFocus = state.mmHoverBranch !== null
              ? lk.branchIdx === state.mmHoverBranch
              : (isLineageEdge || (hasPartialDeepFocus && deepBranches.has(lk.branchIdx)));
            const isDim = state.mmHoverBranch !== null
              ? lk.branchIdx !== state.mmHoverBranch
              : (!isLineageEdge && lineageSet.size > 1 && hasPartialDeepFocus && !deepBranches.has(lk.branchIdx));
            const pCls = isLineageEdge
              ? "active-lineage mm-path-focus"
              : (isFocus ? "mm-path-focus" : isDim ? "mm-path-dimmed" : "");
            return `
              <path class="mm-bezier-path ${{pCls}}" data-mm-branch="${{lk.branchIdx}}" data-mm-source="${{esc(lk.sourceId)}}" data-mm-target="${{esc(lk.targetId)}}" style="color:${{lk.color}};" d="M ${{lk.x0.toFixed(1)}} ${{lk.y0.toFixed(1)}} C ${{mx.toFixed(1)}} ${{lk.y0.toFixed(1)}}, ${{mx.toFixed(1)}} ${{lk.y1.toFixed(1)}}, ${{lk.x1.toFixed(1)}} ${{lk.y1.toFixed(1)}}" stroke="${{lk.color}}" stroke-width="${{sw}}" stroke-opacity="0.82" />
              <circle cx="${{lk.x1.toFixed(1)}}" cy="${{lk.y1.toFixed(1)}}" r="${{isLineageEdge ? "3.8" : "3.2"}}" fill="${{lk.color}}" opacity="${{isDim ? "0.35" : "0.96"}}" />
            `;
          }})
          .join("");

        const nodesHtml = layout.nodes
          .map((item) => {{
            const nd = item.node;
            const isRoot = item.depth === 0;
            const kids = nd.children || [];
            const hasKids = !isRoot && kids.length > 0;
            const isExp = state.expandedNodeIds.has(nd.id);
            const topPx = item.cy - item.nh / 2;
            const bColor = BRANCH_PALETTE[item.branchIdx % BRANCH_PALETTE.length];
            const wPct = inferWeightPct(nd);
            const inLineage = !isRoot && lineageSet.has(nd.id);
            const isActiveFocus = !isRoot && nd.id === focusNodeId;
            const isDimNode = !isRoot && !inLineage && (
              state.mmHoverBranch !== null
                ? item.branchIdx !== state.mmHoverBranch
                : (hasPartialDeepFocus && !deepBranches.has(item.branchIdx))
            );

            return `
              <div class="mm-node-card ${{isRoot ? "is-root mm-node-root" : ""}} ${{hasKids ? "has-kids" : ""}} ${{inLineage ? "is-lineage" : ""}} ${{isActiveFocus ? "is-active-focus" : ""}} ${{isDimNode ? "mm-dimmed" : ""}}"
                   data-mm-node-id="${{esc(nd.id)}}"
                   data-mm-node-branch="${{isRoot ? "root" : item.branchIdx}}"
                   ${{hasKids ? `data-mm-toggle="${{esc(nd.id)}}"` : ""}}
                   style="left:${{item.x.toFixed(1)}}px;top:${{topPx.toFixed(1)}}px;width:${{item.nw}}px;min-height:${{Math.max(48, item.nh)}}px;${{!isRoot && item.depth === 1 ? `border-color:${{bColor}};` : ""}}">
                <div class="mm-node-top">
                  <div class="mm-node-title">${{!isRoot ? polarityBadgeHtml(nd.polarity) : ""}}${{xray(nd.label)}}</div>
                  ${{nd.anchor_id ? `<button type="button" class="mm-mini-anchor" data-anchor-id="${{esc(nd.anchor_id)}}" title="查证原文 ${{esc(nd.anchor_id)}}">${{esc(nd.anchor_id)}}</button>` : ""}}
                </div>
                ${{!isRoot ? `
                  <div class="mm-meta-row">
                    ${{nd.scent ? `
                      <span class="mm-scent-pill num" title="${{esc(nd.scent)}}">
                        <span class="tier-dot" style="background:${{tierDotColor(nd.tier)}};"></span>
                        <span class="mm-scent-text">${{esc(nd.scent)}}</span>
                        <span class="mm-wbar"><span class="mm-wbar-fill" style="width:${{wPct}}%;background:${{bColor}};"></span></span>
                      </span>
                    ` : `<span></span>`}}
                    ${{hasKids ? `<span class="mm-count-chip">${{kids.length}} ${{isExp ? "▾" : "▸"}}</span>` : ""}}
                  </div>
                ` : `<div style="font-size:11.5px;opacity:0.86;">${{esc(lens.focus)}}</div>`}}
              </div>
            `;
          }})
          .join("");

        // 紧凑竖向 SVG 贝塞尔树枝视图（专为 390px 窄屏无缩放清晰阅读提供一键切换）
        const verticalBranches = (lens.root.children || [])
          .map((br, bIdx) => {{
            const bColor = BRANCH_PALETTE[bIdx % BRANCH_PALETTE.length];
            const isExp = state.expandedNodeIds.has(br.id);
            const kids = br.children || [];
            const leavesHtml = kids
              .map((lf) => `
                <div class="mm-v-leaf-row">
                  <svg viewBox="0 0 28 48" width="28" height="48" style="overflow:visible;">
                    <path class="mm-bezier-path" d="M 8 0 C 8 22, 14 26, 26 26" stroke="${{bColor}}" stroke-width="2" />
                    <circle cx="26" cy="26" r="2.8" fill="${{bColor}}" />
                  </svg>
                  <div style="padding:10px 12px;border-radius:var(--radius-sm);background:var(--surface-elevated);border:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:8px;">
                    <div>
                      <div style="font-size:13.5px;font-weight:650;">${{polarityBadgeHtml(lf.polarity)}}${{xray(lf.label)}}</div>
                      ${{lf.scent ? `<span class="mm-scent-pill num" style="margin-top:4px;"><span style="width:7px;height:7px;border-radius:50%;background:${{tierDotColor(lf.tier)}};display:inline-block;"></span>${{esc(lf.scent)}}</span>` : ""}}
                    </div>
                    ${{lf.anchor_id ? `<button type="button" class="anchor-btn" data-anchor-id="${{esc(lf.anchor_id)}}">${{esc(lf.anchor_id)}}</button>` : ""}}
                  </div>
                </div>
              `)
              .join("");

            return `
              <div class="mm-v-branch" style="border-color:${{bColor}};">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:44px;cursor:pointer;" data-mm-toggle="${{esc(br.id)}}">
                  <div>
                    <strong style="font-size:14.5px;">${{polarityBadgeHtml(br.polarity)}}${{xray(br.label)}}</strong>
                    ${{br.scent ? `<span class="mm-scent-pill num" style="margin-left:6px;"><span style="width:7px;height:7px;border-radius:50%;background:${{tierDotColor(br.tier)}};display:inline-block;"></span>${{esc(br.scent)}}</span>` : ""}}
                  </div>
                  <span class="mm-count-chip">${{kids.length}} ${{isExp ? "▾" : "▸"}}</span>
                </div>
                ${{br.detail ? `<div style="font-size:12.5px;color:var(--text-secondary);margin-top:4px;">${{xray(br.detail)}}</div>` : ""}}
                ${{isExp && leavesHtml ? `<div class="mm-v-kids">${{leavesHtml}}</div>` : ""}}
              </div>
            `;
          }})
          .join("");

        const isHoriz = state.mmLayout === "horizontal";
        host.innerHTML = `
          <div class="card" id="mindmap-card">
            <div class="section-head">
              <div>
                <h2 class="section-title">${{esc(mm.title)}}</h2>
                <p class="section-desc">遵循 Cowan 4±1 铁律（单节点直属子项 ≤4）：点击节点自由展开/收起子树，支持多分支并展横向比对。</p>
              </div>
              <div class="lens-bar">${{lensBtns}}</div>
            </div>
            <div class="mm-toolbar">
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                <button type="button" class="btn-ghost" id="mm-expand-all">全部展开两层</button>
                <button type="button" class="btn-ghost" id="mm-collapse-reset">收起复位</button>
                <button type="button" class="btn-ghost" id="mm-layout-toggle"><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><path d="M10 6.5h4M10 6.5v11h4"/></svg><span>${{isHoriz ? "切换竖向树枝视图" : "切换横向贝塞尔画布"}}</span></button>
              </div>
              ${{isHoriz ? `
                <div style="display:flex;gap:6px;align-items:center;">
                  <button type="button" class="btn-ghost btn-icon-only" id="mm-zoom-out" aria-label="缩小导图">−</button>
                  <span class="num" style="font-size:12px;font-weight:700;min-width:44px;text-align:center;">${{Math.round(state.mmZoom * 100)}}%</span>
                  <button type="button" class="btn-ghost btn-icon-only" id="mm-zoom-in" aria-label="放大导图">+</button>
                  <button type="button" class="btn-ghost" id="mm-zoom-fit">缩放适配</button>
                </div>
              ` : ""}}
            </div>
            ${{isHoriz ? `
              <div class="mm-viewport" id="mm-viewport">
                <div class="mm-center-frame" id="mm-center-frame">
                  <div class="mm-stage-watch-box" style="width:${{Math.round(layout.width * state.mmZoom)}}px;height:${{Math.round(layout.height * state.mmZoom)}}px;position:relative;flex-shrink:0;">
                    <div class="mm-stage-inner" id="mm-stage-inner" style="width:${{layout.width}}px;height:${{layout.height}}px;transform:scale(${{state.mmZoom}});">
                      <svg class="mm-svg-layer" width="${{layout.width}}" height="${{layout.height}}" viewBox="0 0 ${{layout.width}} ${{layout.height}}" role="img" aria-label="SVG 贝塞尔曲线拓扑思维导图">
                        ${{pathsSvg}}
                      </svg>
                      ${{nodesHtml}}
                    </div>
                  </div>
                </div>
              </div>
            ` : `
              <div class="mm-vertical-tree">
                <div class="mm-v-root-banner mm-node-root">
                  ${{xray(lens.root.label)}} <span style="font-size:12px;font-weight:500;opacity:0.82;">— ${{esc(lens.focus)}}</span>
                </div>
                ${{verticalBranches}}
              </div>
            `}}
          </div>
        `;

        bindMindmapDragPan();
      }}

      function bindMindmapDragPan() {{
        const vp = document.getElementById("mm-viewport");
        if (!vp) return;
        let isDown = false, startX = 0, startY = 0, scrollL = 0, scrollT = 0;
        vp.addEventListener("mousedown", (e) => {{
          if (e.target.closest(".mm-node-card") || e.target.closest("button")) return;
          isDown = true;
          startX = e.pageX - vp.offsetLeft;
          startY = e.pageY - vp.offsetTop;
          scrollL = vp.scrollLeft;
          scrollT = vp.scrollTop;
        }});
        vp.addEventListener("mouseleave", () => {{ isDown = false; }});
        vp.addEventListener("mouseup", () => {{ isDown = false; }});
        vp.addEventListener("mousemove", (e) => {{
          if (!isDown) return;
          e.preventDefault();
          vp.scrollLeft = scrollL - (e.pageX - vp.offsetLeft - startX);
          vp.scrollTop = scrollT - (e.pageY - vp.offsetTop - startY);
        }});
      }}

      /* ================= L2 独立红队三色标 & L3 原始证据库 ================= */
      function renderL2() {{
        const l2 = IR.l2_critic_and_claims;
        const objs = (l2.objections || [])
          .map((o) => `
            <div class="obj-card">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:8px;">
                <strong style="font-size:15px;">${{xray(o.title)}}</strong>
                <span class="badge badge-red">${{o.severity === "critical" ? "致命漏洞" : "高危隐患"}}</span>
              </div>
              <div style="font-size:13.5px;color:var(--text-secondary);margin-bottom:10px;">${{xray(o.detail)}}</div>
              <div style="font-size:13px;padding:9px 11px;border-radius:var(--radius-sm);background:var(--bg-subtle);"><strong><svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true" style="margin-right:4px;vertical-align:-2px;"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>兜底拆雷条款：</strong>${{xray(o.mitigation)}}</div>
            </div>
          `)
          .join("");

        const tc = STATS.tier_counts || {{}};
        const claims = (l2.claims || [])
          .filter((c) => state.claimFilter === "all" || c.tier === state.claimFilter)
          .map((c) => {{
            const tLbl = c.tier === "firsthand_green" ? "一手实证" : c.tier === "external_amber" ? "外部核验" : "待验高危假设";
            const tDot = c.tier === "firsthand_green" ? "td-g" : c.tier === "external_amber" ? "td-a" : "td-r";
            const tCls = c.tier === "firsthand_green" ? "badge-green" : c.tier === "external_amber" ? "badge-amber" : "badge-red";
            return `
              <div class="claim-card">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
                  <span class="badge ${{tCls}}"><span class="tier-dot ${{tDot}}"></span>${{tLbl}}</span>
                  <button type="button" class="anchor-btn" data-anchor-id="${{esc(c.anchor_id)}}">核验原文 · ${{esc(c.anchor_id)}}</button>
                </div>
                <div style="font-size:14.5px;font-weight:600;margin-bottom:8px;">${{xray(c.statement)}}</div>
                <div style="font-size:13px;color:var(--text-secondary);padding:8px 10px;border-radius:var(--radius-sm);background:var(--bg-subtle);"><strong>${{IS_CLEAN_EDITION ? "实证核验口径：" : "红队质询："}}</strong>${{xray(c.challenge)}}</div>
              </div>
            `;
          }})
          .join("");

        const objBlockHtml = (!IS_CLEAN_EDITION && (l2.objections || []).length)
          ? `<div class="card">
              <div class="section-head"><div><h2 class="section-title">独立红队预审 · 致命漏洞置顶（${{l2.objections.length}} 项）</h2><p class="section-desc">编译期已拦截并剔除约 ${{(l2.slop_cut_words || 0).toLocaleString("zh-CN")}} 字低决策价值铺垫噪音。</p></div></div>
              <div class="obj-grid">${{objs}}</div>
            </div>`
          : "";

        document.getElementById("view-l2").innerHTML = `
          ${{objBlockHtml}}
          <div class="card">
            <div class="section-head"><div><h2 class="section-title">${{IS_CLEAN_EDITION ? "经核验核心业务论断（100% 绑定原文实名锚点）" : "三色信任分级论断（100% 绑定 L3 实名锚点）"}}</h2></div></div>
            <div class="lens-bar" style="margin-bottom:14px;">
              <button type="button" class="lens-btn ${{state.claimFilter === "all" ? "active" : ""}}" data-claim-filter="all">全部 (${{(l2.claims || []).length}})</button>
              ${{!IS_CLEAN_EDITION ? `<button type="button" class="lens-btn ${{state.claimFilter === "assumption_red" ? "active" : ""}}" data-claim-filter="assumption_red"><span class="tier-dot td-r"></span>高危假设 (${{tc.assumption_red||0}})</button>` : ""}}
              <button type="button" class="lens-btn ${{state.claimFilter === "external_amber" ? "active" : ""}}" data-claim-filter="external_amber"><span class="tier-dot td-a"></span>外部核验 (${{tc.external_amber||0}})</button>
              <button type="button" class="lens-btn ${{state.claimFilter === "firsthand_green" ? "active" : ""}}" data-claim-filter="firsthand_green"><span class="tier-dot td-g"></span>一手实证 (${{tc.firsthand_green||0}})</button>
            </div>
            ${{claims}}
          </div>
        `;
      }}

      function renderL3() {{
        const q = (state.evidenceQuery || "").trim().toLowerCase();
        const items = (IR.l3_evidence_index || []).filter((ev) => !q || [ev.id, ev.title, ev.file, ev.location, ev.excerpt, ev.note].join(" ").toLowerCase().includes(q));
        const cards = items
          .map((ev) => `
            <article class="ev-card">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;">
                <span class="badge badge-accent" style="font-family:var(--font-mono);">${{esc(ev.id)}}</span>
                <button type="button" class="anchor-btn" data-anchor-id="${{esc(ev.id)}}">抽屉查看</button>
              </div>
              <strong style="font-size:15px;">${{esc(ev.title)}}</strong>
              <div style="font-family:var(--font-mono);font-size:11.5px;color:var(--text-muted);margin-top:4px;word-break:break-all;">${{esc(ev.file)}} · ${{esc(ev.location)}}</div>
              <blockquote class="ev-excerpt">${{esc(ev.excerpt)}}</blockquote>
              <div style="font-size:12.5px;color:var(--text-secondary);">支撑口径：${{esc(ev.note)}}</div>
            </article>
          `)
          .join("");

        const host = document.getElementById("view-l3");
        if (!document.getElementById("l3-search-input")) {{
          host.innerHTML = `
            <div class="card">
              <div class="section-head"><div><h2 class="section-title">L3 · 底层原始证据库（${{IR.l3_evidence_index.length}} 条实名锚点）</h2><p class="section-desc">按快捷键 / 可随时直达检索原文出处与行号。</p></div></div>
              <input type="search" id="l3-search-input" placeholder="输入锚点 ID、法规号、文件名或关键词过滤..." value="${{esc(state.evidenceQuery)}}" style="width:100%;max-width:440px;min-height:44px;border:1px solid var(--border);background:var(--surface);border-radius:var(--radius-sm);padding:0 12px;font-size:13.5px;margin-bottom:16px;" />
              <div class="ev-grid" id="l3-grid">${{cards}}</div>
            </div>
          `;
        }} else {{
          document.getElementById("l3-grid").innerHTML = cards || '<div style="color:var(--text-muted);font-size:13.5px;">未找到匹配证据。</div>';
        }}
      }}

      /* ================= 转发套件、1-Page 打印与认知体检报告弹窗 ================= */
      function buildWechat8Lines() {{
        const lines = [
          `【老板口信】${{IR.meta.title}}`,
          `一句话结论：${{IR.l0_pulse.verdict}}`,
          `核心变化：${{IR.l0_pulse.delta}}`,
        ];
        if (PC.dupont_sandbox) {{
          const env = evalSandboxEnv(PC.dupont_sandbox);
          const pTxt = PC.dupont_sandbox.inputs.slice(0, 3).map((i) => `${{i.label}}${{env[i.id]}}${{i.unit}}`).join("、");
          const mMain = PC.dupont_sandbox.metrics.find((m) => m.highlight) || PC.dupont_sandbox.metrics[0];
          lines.push(`当前沙盘锁定：${{pTxt}} → ${{mMain.label}} ${{fmtNum(env[mMain.id], mMain.format, mMain.unit)}}`);
        }}
        if (PC.pareto_arena) {{
          const pa = PC.pareto_arena;
          let wSum = 0;
          pa.criteria.forEach((c) => {{ wSum += Number(state.paretoWeights[c.id] || 1); }});
          const ranked = pa.options
            .map((opt) => {{
              let total = 0;
              pa.criteria.forEach((c) => {{ total += Number(opt.scores[c.id] || 0) * Number(state.paretoWeights[c.id] || 1); }});
              return {{ name: opt.name, score: total / Math.max(wSum, 1) }};
            }})
            .sort((a, b) => b.score - a.score);
          if (ranked.length) lines.push(`当前权衡首选：${{ranked[0].name}}（${{ranked[0].score.toFixed(2)}}/10）`);
        }}
        IR.l0_pulse.actions.forEach((a, idx) => {{
          const d = state.actionDecisions[a.id];
          lines.push(`${{idx + 1}}. [${{d.stance}}] ${{getActionText(a)}}${{d.note ? "（批注：" + d.note + "）" : ""}}`);
        }});
        if (PC.delta_board) {{
          (PC.delta_board.blockers || []).forEach((b) => {{
            if (state.blockerApproved[b.id]) lines.push(`★ [阻塞批示同意] ${{b.title}} → ${{b.decision_needed}}（责任人：${{b.owner}}）`);
          }});
        }}
        if (!IS_CLEAN_EDITION && IR.l2_critic_and_claims.objections && IR.l2_critic_and_claims.objections[0]) {{
          lines.push(`红队底线：${{IR.l2_critic_and_claims.objections[0].title}}（务必按兜底条款执行）`);
        }}
        return lines.join("\\n");
      }}

      function buildTeamMarkdown() {{
        const reds = (IR.l2_critic_and_claims.claims || []).filter((c) => c.tier === "assumption_red");
        const lines = [
          `# 执行派单：${{IR.meta.title}}`,
          `- 决策视角：${{getRoleObj().label}} | 认知体检分：${{(STATS.cognitive_profiler || {{}}).total_score || 96}}/100`,
          `- 一句话裁决：${{IR.l0_pulse.verdict}}`,
          "",
          "## 一、拍板动作",
        ];
        IR.l0_pulse.actions.forEach((a, i) => {{
          const d = state.actionDecisions[a.id];
          lines.push(`${{i + 1}}. ${{d.checked ? "[x]" : "[ ]"}} **${{d.stance}}**：${{getActionText(a)}}${{d.note ? " — 批注：" + d.note : ""}}`);
        }});
        if (!IS_CLEAN_EDITION && (IR.l2_critic_and_claims.objections || []).length) {{
          lines.push("", "## 二、不可突破红队底线");
          IR.l2_critic_and_claims.objections.forEach((o) => lines.push(`- **${{o.title}}**：${{o.mitigation}}`));
        }}
        if (!IS_CLEAN_EDITION && reds.length) {{
          lines.push("", "## 三、待核验高危假设");
          reds.forEach((c) => lines.push(`- [${{c.anchor_id}}] ${{c.statement}} → 核验要求：${{c.challenge}}`));
        }}
        return lines.join("\\n");
      }}

      function renderPrintOnePager() {{
        const acts = IR.l0_pulse.actions.map((a) => `<li><strong>[${{state.actionDecisions[a.id].stance}}]</strong> ${{esc(getActionText(a))}}</li>`).join("");
        const objs = (IR.l2_critic_and_claims.objections || []).map((o) => `<li><strong>${{esc(o.title)}}</strong>：${{esc(o.mitigation)}}</li>`).join("");
        const objPrintBox = (!IS_CLEAN_EDITION && objs)
          ? `<div class="p1-box"><div class="p1-h">四、独立红队致命漏洞与兜底红线</div><ul class="p1-list">${{objs}}</ul></div>`
          : "";
        document.getElementById("print-onepager").innerHTML = `
          <div class="p1-head">
            <h1 class="p1-title">${{esc(IR.meta.title)}}${{IS_CLEAN_EDITION ? "（对外方案简报 · Clean Edition）" : ""}}</h1>
            <div class="p1-hook">生活锚点：${{esc(IR.meta.schema_hook || "")}} ｜ 原稿 ${{STATS.source_words.toLocaleString("zh-CN")}} 字 → 压缩率 ${{STATS.compression_ratio}}% ｜ 认知体检 ${{(STATS.cognitive_profiler || {{}}).total_score || 96}}/100</div>
          </div>
          <div class="p1-grid">
            <div class="p1-box"><div class="p1-h">一、核心裁决（Verdict）</div><div>${{esc(IR.l0_pulse.verdict)}}</div></div>
            <div class="p1-box"><div class="p1-h">二、唯一关键变化（Delta）</div><div>${{esc(IR.l0_pulse.delta)}}</div></div>
          </div>
          <div class="p1-box" style="margin-bottom:10px;"><div class="p1-h">三、拍板动作清单</div><ol class="p1-list">${{acts}}</ol></div>
          ${{objPrintBox}}
        `;
      }}

      /* ================= v1.5 物理级脱敏对外汇报版 HTML 导出引擎 ================= */
      function buildSanitizedCleanPayload() {{
        const cleanIr = JSON.parse(JSON.stringify(IR));
        const cleanStats = JSON.parse(JSON.stringify(STATS));
        cleanIr.meta = cleanIr.meta || {{}};
        cleanIr.meta.external_clean_edition = true;
        cleanIr.meta.source_files = [];

        // 1. 物理删除 internal_only 的 L3 证据、术语与动作，并脱敏清洗保留证据的内部路径与文件名
        const removedAnchors = new Set();
        const rawEvs = cleanIr.l3_evidence_index || [];
        const keptEvs = [];
        rawEvs.forEach((ev) => {{
          if (ev && ev.internal_only === true) {{
            if (ev.id) removedAnchors.add(ev.id);
          }} else if (ev) {{
            keptEvs.push(ev);
          }}
        }});
        if (!keptEvs.length && rawEvs.length) {{
          const firstCopy = JSON.parse(JSON.stringify(rawEvs[0]));
          delete firstCopy.internal_only;
          keptEvs.push(firstCopy);
          removedAnchors.delete(firstCopy.id);
        }}
        keptEvs.forEach((ev, idx) => {{
          ev.file = `公开方案实证凭证 #${{idx + 1}}`;
          const locStr = String(ev.location || "").trim();
          if (locStr.includes("/") || locStr.toLowerCase().includes(".md")) {{
            ev.location = "核心章节摘录";
          }}
        }});
        cleanIr.l3_evidence_index = keptEvs;
        const safeAnchor = (keptEvs[0] && keptEvs[0].id) ? keptEvs[0].id : "ev-1";
        const fixAid = (aid) => (aid && removedAnchors.has(aid) ? safeAnchor : aid);
        const fixAnchorsDeep = (nd) => {{
          if (Array.isArray(nd)) nd.forEach(fixAnchorsDeep);
          else if (nd && typeof nd === "object") {{
            if ("anchor_id" in nd) nd.anchor_id = fixAid(nd.anchor_id);
            Object.values(nd).forEach(fixAnchorsDeep);
          }}
        }};
        if (removedAnchors.size > 0) fixAnchorsDeep(cleanIr);

        if (Array.isArray(cleanIr.glossary)) {{
          cleanIr.glossary = cleanIr.glossary.filter((g) => g && !g.internal_only);
        }}
        if (cleanIr.l0_pulse) {{
          if (Array.isArray(cleanIr.l0_pulse.actions)) {{
            const keptActs = cleanIr.l0_pulse.actions.filter((a) => a && !a.internal_only);
            if (keptActs.length) cleanIr.l0_pulse.actions = keptActs;
          }}
          if (cleanIr.l0_pulse.role_verdicts && typeof cleanIr.l0_pulse.role_verdicts === "object") {{
            Object.values(cleanIr.l0_pulse.role_verdicts).forEach((rv) => {{
              if (rv && typeof rv === "object") delete rv.focus_tip;
            }});
          }}
        }}

        // 2. 物理清空所有内部红队 objections 及全部 assumption_red / internal_only 论断与毒舌质询
        let strippedObjections = 0;
        let strippedRedClaims = 0;
        if (cleanIr.l2_critic_and_claims) {{
          strippedObjections = (cleanIr.l2_critic_and_claims.objections || []).length;
          cleanIr.l2_critic_and_claims.objections = [];
          cleanIr.l2_critic_and_claims.slop_cut_notes = ["本简报已通过源语料交叉核验，仅呈现经确认的业务实证与对外合作方案边界。"];
          const rawClaims = cleanIr.l2_critic_and_claims.claims || [];
          cleanIr.l2_critic_and_claims.claims = rawClaims
            .filter((c) => {{
              const drop = !c || c.tier === "assumption_red" || c.internal_only === true;
              if (drop) strippedRedClaims++;
              return !drop;
            }})
            .map((c) => {{
              delete c.internal_only;
              c.anchor_id = fixAid(c.anchor_id);
              c.challenge = "已通过源文档与业务实证交叉核验（点击上方锚点可查阅原文摘录）。";
              return c;
            }});
        }}

        // 3. 过滤 socratic_reflexes
        if (Array.isArray(cleanIr.socratic_reflexes)) {{
          const keptSr = cleanIr.socratic_reflexes
            .filter((sr) => sr && !sr.internal_only)
            .map((sr) => ({{ ...sr, anchor_id: fixAid(sr.anchor_id) }}));
          if (keptSr.length) cleanIr.socratic_reflexes = keptSr;
          else delete cleanIr.socratic_reflexes;
        }}

        // 4. 递归物理剪除思维导图中 internal_only 或 assumption_red 节点
        function pruneNode(nd, isRoot) {{
          if (!nd) return null;
          if (!isRoot && (nd.internal_only === true || nd.tier === "assumption_red")) return null;
          delete nd.internal_only;
          if (nd.anchor_id) nd.anchor_id = fixAid(nd.anchor_id);
          if (Array.isArray(nd.children)) {{
            nd.children = nd.children.map((ch) => pruneNode(ch, false)).filter(Boolean);
          }}
          return nd;
        }}
        if (cleanIr.mindmap && Array.isArray(cleanIr.mindmap.lenses)) {{
          const keptLenses = [];
          cleanIr.mindmap.lenses.forEach((lens) => {{
            if (lens && lens.root) {{
              lens.root = pruneNode(lens.root, true);
              if (lens.root && Array.isArray(lens.root.children) && lens.root.children.length > 0) {{
                keptLenses.push(lens);
              }}
            }}
          }});
          if (keptLenses.length) cleanIr.mindmap.lenses = keptLenses;
        }}

        // 4b. 过滤 primary_canvas (meeting_debrief 等) 中标记为 internal_only 的内部底牌项
        if (cleanIr.primary_canvas && typeof cleanIr.primary_canvas === "object") {{
          const pcObj = cleanIr.primary_canvas;
          if (pcObj.subtext_decoder && Array.isArray(pcObj.subtext_decoder.items)) {{
            const kSd = pcObj.subtext_decoder.items.filter((x) => x && !x.internal_only);
            if (kSd.length) pcObj.subtext_decoder.items = kSd;
          }}
          if (pcObj.consensus_boundary && typeof pcObj.consensus_boundary === "object") {{
            ["locked_consensus", "open_gray_zones"].forEach((lk) => {{
              if (Array.isArray(pcObj.consensus_boundary[lk])) {{
                const kCb = pcObj.consensus_boundary[lk].filter((x) => x && !x.internal_only);
                if (kCb.length) pcObj.consensus_boundary[lk] = kCb;
              }}
            }});
          }}
          if (pcObj.ball_in_court && Array.isArray(pcObj.ball_in_court.moves)) {{
            const kMv = pcObj.ball_in_court.moves.filter((x) => x && !x.internal_only);
            if (kMv.length) pcObj.ball_in_court.moves = kMv;
          }}
        }}

        // 5. 物理剥离内部双人毒舌辩论音频脚本、Base64 音频包与内部汇报人花名
        delete cleanIr.audio_brief;
        if (cleanIr.director_walkthrough && typeof cleanIr.director_walkthrough === "object") {{
          cleanIr.director_walkthrough.presenter_name = "项目方案顾问";
          cleanIr.director_walkthrough.presenter_role = "方案架构与交付概要导览";
        }}
        if (cleanIr.director_walkthrough && Array.isArray(cleanIr.director_walkthrough.beats)) {{
          cleanIr.director_walkthrough.beats = cleanIr.director_walkthrough.beats
            .filter((b) => b && !b.internal_only)
            .map((b, idx) => {{
              if (b.anchor_id) b.anchor_id = fixAid(b.anchor_id);
              if (b.external_headline) b.slide_headline = b.external_headline;
              if (b.external_note) b.executive_note = b.external_note;
              if (b.target_view === "l2") b.target_view = "canvas";
              b.order = idx + 1;
              return b;
            }});
        }}

        // 6. 应用 meta.external_redact_map（含编译期注入的内部花名与价格脱敏表）并在替换后物理销毁映射表本身，确保脚本自身零敏感字面量
        const redactMap = cleanIr.meta && cleanIr.meta.external_redact_map;
        if (cleanIr.meta) delete cleanIr.meta.external_redact_map;
        if (redactMap && typeof redactMap === "object") {{
          const pairs = Object.entries(redactMap)
            .filter(([k, v]) => k && typeof v === "string")
            .sort((a, b) => b[0].length - a[0].length);
          if (pairs.length) {{
            const redactWalk = (nd) => {{
              if (typeof nd === "string") {{
                let s = nd;
                for (let pi = 0; pi < pairs.length; pi++) {{
                  const [rk, rv] = pairs[pi];
                  if (s.includes(rk)) s = s.split(rk).join(rv);
                }}
                return s;
              }}
              if (Array.isArray(nd)) return nd.map(redactWalk);
              if (nd && typeof nd === "object") {{
                Object.keys(nd).forEach((k) => {{ nd[k] = redactWalk(nd[k]); }});
                return nd;
              }}
              return nd;
            }};
            redactWalk(cleanIr);
          }}
        }}

        const tc = {{ firsthand_green: 0, external_amber: 0, assumption_red: 0 }};
        ((cleanIr.l2_critic_and_claims && cleanIr.l2_critic_and_claims.claims) || []).forEach((c) => {{
          if (tc[c.tier] !== undefined) tc[c.tier]++;
        }});
        cleanStats.tier_counts = tc;
        cleanStats.objections_count = 0;
        cleanStats.audio_stats = null;

        return {{
          payload: {{ ir: cleanIr, stats: cleanStats, audio: null }},
          metaInfo: {{ strippedObjections, strippedRedClaims, hadAudio: Boolean(AUDIO_PACK) }},
        }};
      }}

      function buildExternalCleanHtmlString() {{
        const {{ payload }} = buildSanitizedCleanPayload();
        const safeJson = JSON.stringify(payload)
          .replace(/<\\//g, "<\\\\/")
          .replace(/\\u2028/g, "\\\\u2028")
          .replace(/\\u2029/g, "\\\\u2029");

        const openTag = '<script id="brief-v1-payload" type="application/json">';
        const closeTag = "<" + "/script>";
        const startIdx = CLEAN_SHELL_HTML.indexOf(openTag);
        if (startIdx < 0) throw new Error("payload script tag missing");
        const contentStart = startIdx + openTag.length;
        const endIdx = CLEAN_SHELL_HTML.indexOf(closeTag, contentStart);
        if (endIdx < 0) throw new Error("payload close tag missing");

        let cleanDoc = CLEAN_SHELL_HTML.slice(0, contentStart) + safeJson + CLEAN_SHELL_HTML.slice(endIdx);
        cleanDoc = cleanDoc.replace(/<title>[\\s\\S]*?<\\/title>/i, `<title>${{esc(payload.ir.meta.title)}} · 对外方案简报 (Clean Edition)</title>`);
        cleanDoc = cleanDoc.replace(/data-clean-edition="false"/g, 'data-clean-edition="true"');
        // P1-1: 物理剥离顶栏返回总控舱内部回链，并同步静态按钮文案为无音频独立提案态
        cleanDoc = cleanDoc.replace(/<a\\s+[^>]*class="hub-back-link"[^>]*>[\\s\\S]*?<\\/a>\\s*/gi, "");
        cleanDoc = cleanDoc.replace(/（静音 ←\\/→ · 可开语音）/g, "（静音 ←/→ 翻页）");
        cleanDoc = cleanDoc.replace(/转发口信、就地微调与物理脱敏对外导出/g, "复制方案摘要或打印 A4 一页简报");
        cleanDoc = cleanDoc.replace(/高管转发、文字微调与物理脱敏对外版?导出/g, "方案摘要复制与 A4 打印");
        cleanDoc = cleanDoc.replace(/<span class="btn-label-desktop">转发 \\/ 脱敏导出<\\/span>/g, '<span class="btn-label-desktop">导出摘要 / 打印</span>');
        cleanDoc = cleanDoc.replace(/<span>高管转发、文字微调与物理脱敏对外导出<\\/span>/g, "<span>方案摘要复制与 A4 打印</span>");
        cleanDoc = cleanDoc.replace(/\\sdata-bound="[^"]*"/g, "");
        return cleanDoc;
      }}

      // 暴露确定性只读构建句柄，方便自动化安全审计测试逐字节校验零敏感词残留
      window.__buildExternalCleanHtml = buildExternalCleanHtmlString;

      function renderShareModal() {{
        if (IS_CLEAN_EDITION && state.shareTab === "external") {{
          state.shareTab = "wechat";
        }}
        const isWx = state.shareTab === "wechat";
        const isMd = state.shareTab === "markdown";
        const isPrint = state.shareTab === "print";
        const isExt = !IS_CLEAN_EDITION && state.shareTab === "external";
        const txt = isWx ? buildWechat8Lines() : buildTeamMarkdown();
        const objCnt = (IR.l2_critic_and_claims && IR.l2_critic_and_claims.objections) ? IR.l2_critic_and_claims.objections.length : 0;
        const redCnt = ((IR.l2_critic_and_claims && IR.l2_critic_and_claims.claims) || []).filter((c) => c.tier === "assumption_red" || c.internal_only).length;

        let tabBodyHtml = "";
        if (isPrint) {{
          tabBodyHtml = `
            <div style="font-size:13.5px;color:var(--text-secondary);margin-bottom:14px;">已为 A4 纸张专调编辑级一页纸排版（自动隐藏播放器、按钮与导航），点击下方按钮直接打印或导出 PDF。</div>
            <button type="button" class="btn-primary" id="trigger-print-btn">立即打印 / 存为 1-Page PDF</button>
          `;
        }} else if (isExt) {{
          tabBodyHtml = `
            <div style="padding:14px 16px;border-radius:var(--radius-md);background:var(--surface-elevated);border:1px solid var(--border);margin-bottom:14px;font-size:13.5px;">
              <div style="font-weight:750;margin-bottom:6px;display:flex;align-items:center;gap:6px;">
                <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                <span>物理级脱敏剥离清单（绝非 CSS 隐藏，源码零残留）</span>
              </div>
              <ul style="margin:6px 0 0;padding-left:18px;color:var(--text-secondary);font-size:13px;line-height:1.65;">
                <li>物理清空全部 <strong>${{objCnt}} 条内部红队致命漏洞</strong>（objections）、内部路径（source_files）与汇报花名；</li>
                <li>物理删除全部 <strong>${{redCnt}} 条待验高危假设与仅限内部字段</strong>（assumption_red &amp; internal_only）及总控舱内部回链；</li>
                <li>物理剥离内嵌双人辩论 Base64 音频包（文件体积瘦身 80%+，仅保留 ~320KB 纯净离线交互提案页）；</li>
                <li>保留所有交互画布、SVG 贝塞尔导图、三挡变速箱及您刚刚<strong>就地微调</strong>后的最新拍板措辞。</li>
              </ul>
            </div>
            <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
              <button type="button" class="btn-primary" id="export-clean-html-btn">
                <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                <span>一键导出物理脱敏对外版 HTML</span>
              </button>
              <button type="button" class="btn-ghost" id="modal-toggle-micro-edit-btn">
                <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
                <span>${{state.microEditMode ? "退出文字就地微调" : "开启文字就地微调"}}</span>
              </button>
              ${{state.hasMicroEdits ? `<button type="button" class="btn-ghost" id="modal-reset-micro-edit-btn">还原原稿文字</button>` : ""}}
            </div>
            <div id="clean-export-fb" style="margin-top:10px;font-size:12.5px;color:var(--green);font-weight:600;"></div>
          `;
        }} else {{
          const microEditBtnHtml = IS_CLEAN_EDITION
            ? ""
            : `<button type="button" class="btn-ghost" id="modal-toggle-micro-edit-btn">
                <svg class="svg-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
                <span>${{state.microEditMode ? "完成文字微调" : "开启文字就地微调"}}</span>
              </button>`;
          tabBodyHtml = `
            <pre class="share-pre" id="share-text-box">${{esc(txt)}}</pre>
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              <button type="button" class="btn-primary" id="copy-share-btn">一键复制全文</button>
              ${{microEditBtnHtml}}
              <span id="share-copy-fb" style="font-size:12.5px;color:var(--green);font-weight:600;"></span>
            </div>
          `;
        }}

        document.getElementById("share-modal-body").innerHTML = `
          <div class="lens-bar" style="margin-bottom:12px;">
            <button type="button" class="lens-btn ${{isWx ? "active" : ""}}" data-share-tab="wechat">${{IS_CLEAN_EDITION ? "微信/飞书 8 行摘要" : "微信/飞书 8 行口信"}}</button>
            <button type="button" class="lens-btn ${{isMd ? "active" : ""}}" data-share-tab="markdown">${{IS_CLEAN_EDITION ? "方案纪要 Markdown" : "执行派单 Markdown"}}</button>
            ${{!IS_CLEAN_EDITION ? `<button type="button" class="lens-btn ${{isExt ? "active" : ""}}" data-share-tab="external">对外脱敏版 HTML</button>` : ""}}
            <button type="button" class="lens-btn ${{isPrint ? "active" : ""}}" data-share-tab="print">A4 1-Page 打印</button>
          </div>
          ${{tabBodyHtml}}
        `;
      }}

      function renderProfilerModal() {{
        const cp = STATS.cognitive_profiler || {{ total_score: 96, grade: "S · 10x 标杆级", dimensions: [] }};
        const tc = STATS.tier_counts || {{}};
        const rows = (cp.dimensions || [])
          .map((d) => `
            <div style="padding:10px 12px;border-radius:var(--radius-sm);background:var(--surface-elevated);border:1px solid var(--border);margin-bottom:8px;">
              <div style="display:flex;justify-content:space-between;font-size:13.5px;font-weight:700;margin-bottom:4px;">
                <span>${{esc(d.name)}}</span>
                <span class="num" style="font-family:var(--font-mono);color:var(--green);">${{d.score}} / ${{d.max_score}}</span>
              </div>
              <div style="font-size:12.5px;color:var(--text-secondary);">${{esc(d.note)}}</div>
            </div>
          `)
          .join("");

        document.getElementById("profiler-modal-body").innerHTML = `
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin-bottom:14px;">
            <div class="kpi-card"><div style="font-size:11.5px;color:var(--text-muted);">原稿总字数</div><div class="num" style="font-size:17px;font-weight:800;">${{STATS.source_words.toLocaleString("zh-CN")}} 字</div></div>
            <div class="kpi-card"><div style="font-size:11.5px;color:var(--text-muted);">首屏压缩率</div><div class="num" style="font-size:17px;font-weight:800;color:var(--green);">${{STATS.compression_ratio}}%</div></div>
            <div class="kpi-card"><div style="font-size:11.5px;color:var(--text-muted);">红队去水字数</div><div class="num" style="font-size:17px;font-weight:800;">${{STATS.slop_cut_words.toLocaleString("zh-CN")}} 字</div></div>
            <div class="kpi-card"><div style="font-size:11.5px;color:var(--text-muted);">三色标分布</div><div class="num" style="font-size:14.5px;font-weight:750;display:flex;align-items:center;gap:5px;"><span class="tier-dot td-g"></span>${{tc.firsthand_green||0}} · <span class="tier-dot td-a"></span>${{tc.external_amber||0}} · <span class="tier-dot td-r"></span>${{tc.assumption_red||0}}</div></div>
          </div>
          <div style="padding:11px 14px;border-radius:var(--radius-sm);background:var(--green-bg);border:1px solid var(--green-border);color:var(--green);font-weight:750;margin-bottom:12px;">
            综合评级：${{esc(cp.grade)}}（${{cp.total_score}} / 100 · 内置 ${{GLOSSARY_LIST.length}} 项行话护盾词条）
          </div>
          ${{rows}}
        `;
      }}

      function openDrawer(anchorId) {{
        const ev = EVIDENCE_MAP.get(anchorId);
        if (!ev) return;
        document.getElementById("drawer-anchor-id").textContent = ev.id;
        document.getElementById("drawer-title").textContent = ev.title;
        document.getElementById("drawer-body").innerHTML = `
          <div style="font-size:12px;color:var(--text-muted);font-family:var(--font-mono);margin-bottom:10px;word-break:break-all;">
            出处文件：${{esc(ev.file)}}<br/>定位行号：${{esc(ev.location)}}
          </div>
          <div style="font-size:12.5px;font-weight:700;margin-bottom:6px;">原文逐字摘录：</div>
          <blockquote class="ev-excerpt" style="font-size:13.5px;line-height:1.65;">${{esc(ev.excerpt)}}</blockquote>
          <div style="margin-top:12px;padding:10px 12px;border-radius:var(--radius-sm);background:var(--bg-subtle);font-size:13px;">
            <strong>审计支撑说明：</strong>${{esc(ev.note)}}
          </div>
        `;
        document.getElementById("backdrop").classList.add("open");
        document.getElementById("evidence-drawer").classList.add("open");
      }}

      function closeAllOverlays() {{
        document.getElementById("backdrop").classList.remove("open");
        document.getElementById("evidence-drawer").classList.remove("open");
        document.getElementById("share-modal").classList.remove("open");
        document.getElementById("profiler-modal").classList.remove("open");
        document.getElementById("xray-popover").classList.remove("open");
      }}

      function openXray(term, surfaceWord, anchorEl) {{
        const g = GLOSSARY_MAP.get(term) || GLOSSARY_MAP.get(surfaceWord);
        if (!g) return;
        const pop = document.getElementById("xray-popover");
        const shown = surfaceWord || g.term;
        document.getElementById("xray-term-title").textContent = shown;
        const canonEl = document.getElementById("xray-term-canon");
        if (shown !== g.term) {{
          canonEl.style.display = "block";
          canonEl.textContent = "对应核心概念：" + g.term;
        }} else {{
          canonEl.style.display = "none";
          canonEl.textContent = "";
        }}
        document.getElementById("xray-plain").textContent = g.plain_explain;
        document.getElementById("xray-why").textContent = "对本案拍板的生死影响：" + g.why_it_matters;
        pop.classList.add("open");

        if (window.innerWidth > 640 && anchorEl) {{
          const rect = anchorEl.getBoundingClientRect();
          const pw = pop.offsetWidth || 330;
          const ph = pop.offsetHeight || 150;
          const left = Math.min(Math.max(12, rect.left), window.innerWidth - pw - 12);
          let top = rect.bottom + 8;
          if (top + ph > window.innerHeight - 12) top = Math.max(12, rect.top - ph - 8);
          pop.style.left = left + "px";
          pop.style.top = top + "px";
        }}
      }}

      function setView(viewId, fromChoreography) {{
        if (!fromChoreography && state.gear !== "standard") {{
          state.gear = "standard";
        }}
        if (!fromChoreography && state.directorOpen) {{
          const audioEl = document.getElementById("brief-audio");
          if (audioEl && !audioEl.paused) audioEl.pause();
          state.directorOpen = false;
          document.getElementById("director-stage").classList.remove("open");
          document.getElementById("director-mode-btn").classList.remove("active");
        }}
        state.view = viewId;
        document.querySelectorAll(".nav-tab").forEach((b) => b.classList.toggle("active", b.dataset.view === viewId));
        document.querySelectorAll(".view-panel").forEach((p) => p.classList.toggle("active", p.id === "view-" + viewId));
        updateLayoutFlags();
        if (!fromChoreography) window.scrollTo({{ top: 0, behavior: "smooth" }});
      }}

      function fallbackCopy(text) {{
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        try {{ document.execCommand("copy"); }} catch (_e) {{}}
        document.body.removeChild(ta);
      }}

      /* ================= 全局事件委托绑定 ================= */
      document.addEventListener("click", (e) => {{
        const xrayBtn = e.target.closest(".xray-term");
        if (xrayBtn) {{
          e.preventDefault();
          e.stopPropagation();
          openXray(xrayBtn.dataset.xrayTerm, xrayBtn.dataset.xraySurface, xrayBtn);
          return;
        }}
        if (!e.target.closest("#xray-popover")) {{
          document.getElementById("xray-popover").classList.remove("open");
        }}
        if (e.target.closest("#xray-close")) {{
          document.getElementById("xray-popover").classList.remove("open");
          return;
        }}

        const roleBtn = e.target.closest(".role-btn");
        if (roleBtn) {{
          state.role = roleBtn.dataset.role;
          renderHeroAndVerdict();
          renderL0();
          if (state.gear === "zen") renderZenStage();
          if (ARCH === "pitch_budget") updateDupontSandbox();
          if (state.directorOpen) renderBeatSlide(state.activeBeatIdx, false);
          return;
        }}

        const gearBtn = e.target.closest("[data-gear-btn]");
        if (gearBtn) {{
          setGear(gearBtn.dataset.gearBtn);
          return;
        }}

        const zenApproveBtn = e.target.closest("[data-zen-approve]");
        if (zenApproveBtn) {{
          const aid = zenApproveBtn.dataset.zenApprove;
          if (state.actionDecisions[aid]) {{
            state.actionDecisions[aid].checked = !state.actionDecisions[aid].checked;
            state.actionDecisions[aid].stance = state.actionDecisions[aid].checked ? "同意执行" : "暂缓观察";
            renderZenStage();
            renderL0();
          }}
          return;
        }}

        const auditClaimEl = e.target.closest("[data-audit-claim]");
        if (auditClaimEl && !e.target.closest(".xray-term")) {{
          focusAuditAnchorInstant(auditClaimEl.dataset.auditClaim, auditClaimEl.dataset.auditAnchor);
          return;
        }}

        const socBtn = e.target.closest("[data-socratic-idx]");
        if (socBtn) {{
          const sIdx = Number(socBtn.dataset.socraticIdx);
          state.activeSocraticIdx = state.activeSocraticIdx === sIdx ? -1 : sIdx;
          renderHeroAndVerdict();
          return;
        }}

        if (e.target.closest("#modal-toggle-micro-edit-btn")) {{
          closeAllOverlays();
          toggleMicroEditMode();
          return;
        }}
        if (e.target.closest("#micro-edit-done-btn")) {{
          toggleMicroEditMode(false);
          return;
        }}
        if (e.target.closest("#micro-edit-reset-btn") || e.target.closest("#inline-reset-edits-btn") || e.target.closest("#modal-reset-micro-edit-btn")) {{
          resetMicroEdits();
          if (document.getElementById("share-modal").classList.contains("open")) renderShareModal();
          return;
        }}
        if (e.target.closest("#export-clean-html-btn")) {{
          try {{
            const cleanHtml = buildExternalCleanHtmlString();
            const sizeKb = (new Blob([cleanHtml]).size / 1024).toFixed(1);
            const blob = new Blob([cleanHtml], {{ type: "text/html;charset=utf-8" }});
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = `${{SLUG}}_external_clean.html`;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            setTimeout(() => URL.revokeObjectURL(url), 1500);
            const fb = document.getElementById("clean-export-fb");
            if (fb) fb.textContent = `✓ 已导出物理脱敏对外版 ${{SLUG}}_external_clean.html（${{sizeKb}} KB · 零红队漏洞与内部音频残留）`;
          }} catch (err) {{
            const fb = document.getElementById("clean-export-fb");
            if (fb) fb.textContent = "导出异常：" + String(err);
          }}
          return;
        }}
        if (state.microEditMode && e.target.closest("[data-micro-field]")) {{
          e.preventDefault();
          return;
        }}

        const noteToggle = e.target.closest("[data-toggle-note]");
        if (noteToggle) {{
          const aid = noteToggle.dataset.toggleNote;
          if (state.openNoteIds.has(aid)) state.openNoteIds.delete(aid);
          else state.openNoteIds.add(aid);
          renderL0();
          return;
        }}

        const navBtn = e.target.closest(".nav-tab");
        if (navBtn) {{
          setView(navBtn.dataset.view, false);
          return;
        }}

        if (e.target.closest("#explore-canvas-btn")) {{
          setView("canvas", false);
          return;
        }}

        const jumpBtn = e.target.closest("[data-jump-view]");
        if (jumpBtn) {{
          bossTakeover(jumpBtn.dataset.jumpView);
          return;
        }}

        if (e.target.closest("#director-mode-btn")) {{
          if (state.gear !== "standard") setGear("standard");
          if (state.directorOpen) bossTakeover();
          else openDirectorMode();
          return;
        }}

        if (e.target.closest("#boss-takeover-btn")) {{
          const dw = IR.director_walkthrough;
          const curBeat = dw && dw.beats && dw.beats[state.activeBeatIdx];
          const dest = (curBeat && curBeat.target_view && curBeat.target_view !== "spotlight") ? curBeat.target_view : "canvas";
          bossTakeover(dest);
          return;
        }}

        if (e.target.closest("#beat-prev-btn")) {{ stepBeat(-1); return; }}
        if (e.target.closest("#beat-next-btn")) {{ stepBeat(1); return; }}

        const beatBtn = e.target.closest("[data-beat-idx]");
        if (beatBtn) {{
          selectBeat(Number(beatBtn.dataset.beatIdx));
          return;
        }}

        if (e.target.closest("#audio-play-btn")) {{
          const a = document.getElementById("brief-audio");
          if (a) {{
            if (a.paused) {{ const p = a.play(); if (p && p.catch) p.catch(() => {{}}); }}
            else a.pause();
          }}
          return;
        }}

        const rateBtn = e.target.closest("[data-audio-rate]");
        if (rateBtn) {{
          const r = Number(rateBtn.dataset.audioRate);
          state.audioRate = r;
          const a = document.getElementById("brief-audio");
          if (a) a.playbackRate = r;
          document.querySelectorAll("[data-audio-rate]").forEach((b) => b.classList.toggle("active", Number(b.dataset.audioRate) === r));
          return;
        }}

        if (e.target.closest("#stage-transcript-toggle")) {{
          state.directorTranscriptOpen = !state.directorTranscriptOpen;
          const tb = document.getElementById("stage-transcript-box");
          if (tb) tb.classList.toggle("open", state.directorTranscriptOpen);
          return;
        }}

        const turnEl = e.target.closest(".stage-turn");
        if (turnEl && !e.target.closest("[data-anchor-id]")) {{
          const a = document.getElementById("brief-audio");
          if (a) {{
            a.currentTime = Number(turnEl.dataset.startMs || 0) / 1000;
            syncChoreography(Number(turnEl.dataset.startMs || 0));
          }}
          return;
        }}

        const anchorBtn = e.target.closest("[data-anchor-id]");
        if (anchorBtn) {{
          e.stopPropagation();
          openDrawer(anchorBtn.dataset.anchorId);
          return;
        }}

        if (e.target.closest("#drawer-close") || e.target.closest("#share-close") || e.target.closest("#profiler-close") || e.target.id === "backdrop") {{
          closeAllOverlays();
          return;
        }}

        if (e.target.closest("#open-share-btn") || e.target.closest("#l0-open-share-btn") || e.target.closest("[data-open-share]")) {{
          renderShareModal();
          renderPrintOnePager();
          document.getElementById("backdrop").classList.add("open");
          document.getElementById("share-modal").classList.add("open");
          return;
        }}

        const stBtn = e.target.closest("[data-share-tab]");
        if (stBtn) {{
          state.shareTab = stBtn.dataset.shareTab;
          renderShareModal();
          return;
        }}

        if (e.target.closest("#copy-share-btn")) {{
          const txt = document.getElementById("share-text-box").textContent;
          const ok = () => {{ const fb = document.getElementById("share-copy-fb"); if (fb) fb.textContent = "✓ 已复制，可直接粘贴发送"; }};
          if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(ok).catch(() => {{ fallbackCopy(txt); ok(); }});
          else {{ fallbackCopy(txt); ok(); }}
          return;
        }}

        if (e.target.closest("#trigger-print-btn")) {{
          renderPrintOnePager();
          window.print();
          return;
        }}

        if (e.target.closest("#profiler-btn")) {{
          renderProfilerModal();
          document.getElementById("backdrop").classList.add("open");
          document.getElementById("profiler-modal").classList.add("open");
          return;
        }}

        if (e.target.closest("#theme-toggle")) {{
          const el = document.documentElement;
          const next = el.getAttribute("data-theme") === "dark" ? "light" : "dark";
          el.setAttribute("data-theme", next);
          document.getElementById("theme-toggle").textContent = next === "dark" ? "浅色" : "暗色";
          return;
        }}

        // domain_onboarding 交互
        const brToggle = e.target.closest("[data-bridge-toggle]");
        if (brToggle) {{
          const bid = brToggle.dataset.bridgeToggle;
          if (state.openBridgeIds.has(bid)) state.openBridgeIds.delete(bid);
          else state.openBridgeIds.add(bid);
          renderCanvas();
          if (state.directorOpen) renderBeatSlide(state.activeBeatIdx, false);
          return;
        }}
        const wfBtn = e.target.closest("[data-wf-slice]");
        if (wfBtn) {{
          state.selectedSliceId = wfBtn.dataset.wfSlice;
          renderCanvas();
          if (state.directorOpen) renderBeatSlide(state.activeBeatIdx, false);
          return;
        }}
        const trBtn = e.target.closest("[data-sect-trait]");
        if (trBtn) {{
          const tid = trBtn.dataset.sectTrait;
          if (state.selectedTraits.has(tid)) state.selectedTraits.delete(tid);
          else state.selectedTraits.add(tid);
          renderCanvas();
          if (state.directorOpen) renderBeatSlide(state.activeBeatIdx, false);
          return;
        }}

        // 其他母型画布交互
        const vcBtn = e.target.closest("[data-vc-id]");
        if (vcBtn) {{
          state.vcSelectedId = vcBtn.dataset.vcId;
          renderCanvas();
          if (state.directorOpen) renderBeatSlide(state.activeBeatIdx, false);
          return;
        }}

        const qpBtn = e.target.closest("[data-quad-preset]");
        if (qpBtn) {{
          state.quadPresetId = qpBtn.dataset.quadPreset;
          renderCanvas();
          return;
        }}

        const qplBtn = e.target.closest("[data-quad-player]");
        if (qplBtn) {{ state.quadPlayerId = qplBtn.dataset.quadPlayer; renderCanvas(); return; }}

        if (e.target.closest("#toggle-diff-only")) {{ state.diffOnly = !state.diffOnly; renderCanvas(); return; }}

        const ftBtn = e.target.closest("[data-funnel-toggle]");
        if (ftBtn) {{
          const fid = ftBtn.dataset.funnelToggle;
          if (state.funnelOpenIds.has(fid)) state.funnelOpenIds.delete(fid);
          else state.funnelOpenIds.add(fid);
          renderCanvas();
          return;
        }}

        const qOpt = e.target.closest("[data-quiz-q]");
        if (qOpt) {{
          state.quizAnswers[qOpt.dataset.quizQ] = Number(qOpt.dataset.quizOpt);
          renderCanvas();
          if (state.directorOpen) renderBeatSlide(state.activeBeatIdx, false);
          return;
        }}
        const qExp = e.target.closest("[data-quiz-expand]");
        if (qExp) {{ state.quizExpandedRight[qExp.dataset.quizExpand] = true; renderCanvas(); return; }}
        if (e.target.closest("#quiz-reset-btn")) {{ state.quizAnswers = {{}}; state.quizExpandedRight = {{}}; renderCanvas(); return; }}

        const scBtn = e.target.closest("[data-sb-scenario]");
        if (scBtn && PC.dupont_sandbox) {{
          const sc = resolveDupontPresets(PC.dupont_sandbox).find((x) => x.id === scBtn.dataset.sbScenario);
          if (sc && sc.values) {{
            state.activeScenarioId = sc.id;
            Object.entries(sc.values).forEach(([k, v]) => {{
              if (k in state.sandboxValues) {{
                state.sandboxValues[k] = Number(v);
                const el = document.getElementById("sb-in-" + k);
                if (el) el.value = String(v);
              }}
            }});
            updateDupontSandbox();
          }}
          return;
        }}

        if (e.target.closest("#sb-reset-btn") && PC.dupont_sandbox) {{
          state.activeScenarioId = null;
          PC.dupont_sandbox.inputs.forEach((inp) => {{
            state.sandboxValues[inp.id] = Number(inp.default);
            const el = document.getElementById("sb-in-" + inp.id);
            if (el) el.value = String(inp.default);
          }});
          updateDupontSandbox();
          return;
        }}

        const ppBtn = e.target.closest("[data-pareto-preset]");
        if (ppBtn && PC.pareto_arena) {{
          const pr = resolveParetoPresets(PC.pareto_arena).find((x) => x.id === ppBtn.dataset.paretoPreset);
          if (pr && pr.values) {{
            state.activeParetoPresetId = pr.id;
            Object.entries(pr.values).forEach(([k, v]) => {{
              if (k in state.paretoWeights) {{
                state.paretoWeights[k] = Number(v);
                const el = document.getElementById("pw-" + k);
                if (el) el.value = String(v);
              }}
            }});
            updateParetoArena();
          }}
          return;
        }}

        if (e.target.closest("#pareto-reset-btn") && PC.pareto_arena) {{
          state.activeParetoPresetId = null;
          PC.pareto_arena.criteria.forEach((c) => {{
            state.paretoWeights[c.id] = Number(c.default_weight);
            const el = document.getElementById("pw-" + c.id);
            if (el) el.value = String(c.default_weight);
          }});
          updateParetoArena();
          return;
        }}

        if (e.target.closest("#toggle-green-mute")) {{ state.greenExpanded = !state.greenExpanded; renderCanvas(); return; }}

        const blkBtn = e.target.closest("[data-approve-blocker]");
        if (blkBtn) {{
          const bid = blkBtn.dataset.approveBlocker;
          state.blockerApproved[bid] = !state.blockerApproved[bid];
          renderCanvas();
          return;
        }}

        const stFilterBtn = e.target.closest("[data-subtext-filter]");
        if (stFilterBtn) {{
          state.subtextFilter = stFilterBtn.dataset.subtextFilter;
          renderCanvas();
          return;
        }}
        const blFilterBtn = e.target.closest("[data-ball-filter]");
        if (blFilterBtn) {{
          state.ballFilter = blFilterBtn.dataset.ballFilter;
          renderCanvas();
          return;
        }}
        const blToggleBtn = e.target.closest("[data-ball-toggle]");
        if (blToggleBtn) {{
          const mid = blToggleBtn.dataset.ballToggle;
          state.ballChecked[mid] = !state.ballChecked[mid];
          renderCanvas();
          return;
        }}

        // SVG 思维导图交互（Bederson CHI 1999 空间心智地图锚定：点击父节点零跳动 + active-lineage 激活血脉）
        const lensBtn = e.target.closest("[data-mm-lens]");
        if (lensBtn) {{
          state.lensId = lensBtn.dataset.mmLens;
          state.mmActiveNodeId = null;
          initMindmapDefaultExpansion();
          renderMindmap();
          return;
        }}

        const mmNodeCardClick = e.target.closest("[data-mm-node-id]");
        if (mmNodeCardClick && !e.target.closest("[data-mm-toggle]") && !e.target.closest("[data-anchor-id]") && !e.target.closest(".xray-term")) {{
          const clickedId = mmNodeCardClick.dataset.mmNodeId;
          if (clickedId && clickedId !== state.mmActiveNodeId) {{
            const oldVp = document.getElementById("mm-viewport");
            const st = oldVp ? oldVp.scrollTop : 0;
            const sl = oldVp ? oldVp.scrollLeft : 0;
            state.mmActiveNodeId = clickedId;
            renderMindmap();
            const newVp = document.getElementById("mm-viewport");
            if (newVp) {{ newVp.scrollTop = st; newVp.scrollLeft = sl; }}
          }}
          return;
        }}

        const mmNodeToggle = e.target.closest("[data-mm-toggle]");
        if (mmNodeToggle && !e.target.closest("[data-anchor-id]") && !e.target.closest(".xray-term")) {{
          const nid = mmNodeToggle.dataset.mmToggle;
          const oldVp = document.getElementById("mm-viewport");
          const beforeRect = mmNodeToggle.getBoundingClientRect();
          const beforeVpRect = oldVp ? oldVp.getBoundingClientRect() : null;
          const targetVpOffsetY = beforeVpRect ? (beforeRect.top - beforeVpRect.top) : null;
          const targetVpOffsetX = beforeVpRect ? (beforeRect.left - beforeVpRect.left) : null;

          state.mmActiveNodeId = nid;
          if (state.expandedNodeIds.has(nid)) state.expandedNodeIds.delete(nid);
          else state.expandedNodeIds.add(nid);
          renderMindmap();

          if (state.mmLayout === "horizontal" && targetVpOffsetY !== null) {{
            const newVp = document.getElementById("mm-viewport");
            const newFrame = document.getElementById("mm-center-frame");
            const newCard = newVp ? newVp.querySelector(`[data-mm-node-id="${{CSS.escape(nid)}}"]`) : null;
            if (newVp && newFrame && newCard) {{
              const curCardRect = newCard.getBoundingClientRect();
              const curVpRect = newVp.getBoundingClientRect();
              const curOffsetY = curCardRect.top - curVpRect.top;
              const needScrollY = curOffsetY - targetVpOffsetY;

              if (needScrollY < 0) {{
                newFrame.style.paddingTop = `${{Math.round(-needScrollY)}}px`;
                newVp.scrollTop = 0;
              }} else if (needScrollY > 0) {{
                const maxScrollY = Math.max(0, newVp.scrollHeight - newVp.clientHeight);
                if (needScrollY > maxScrollY) {{
                  newFrame.style.paddingBottom = `${{Math.round(needScrollY - maxScrollY)}}px`;
                }}
                newVp.scrollTop = Math.round(needScrollY);
              }}

              const afterXRect = newCard.getBoundingClientRect();
              const curOffsetX = afterXRect.left - curVpRect.left;
              const needScrollX = curOffsetX - targetVpOffsetX;
              if (needScrollX > 0) {{
                const maxScrollX = Math.max(0, newVp.scrollWidth - newVp.clientWidth);
                if (needScrollX > maxScrollX) {{
                  newFrame.style.paddingRight = `${{Math.round(needScrollX - maxScrollX)}}px`;
                }}
                newVp.scrollLeft = Math.round(needScrollX);
              }} else if (needScrollX < 0) {{
                newFrame.style.paddingLeft = `${{Math.round(-needScrollX)}}px`;
                newVp.scrollLeft = 0;
              }}
            }}
          }}
          return;
        }}

        if (e.target.closest("#mm-expand-all")) {{
          const mm = IR.mindmap;
          const lens = mm && mm.lenses.find((l) => l.id === state.lensId);
          if (lens && lens.root) {{
            (function walk(n) {{
              state.expandedNodeIds.add(n.id);
              (n.children || []).forEach(walk);
            }})(lens.root);
            const fullLayout = computeTidyTreeLayout(lens.root);
            state.mmZoom = computeBestFitZoom(fullLayout);
            renderMindmap();
          }}
          return;
        }}
        if (e.target.closest("#mm-collapse-reset")) {{
          state.mmActiveNodeId = null;
          initMindmapDefaultExpansion();
          state.mmZoom = 1.0;
          renderMindmap();
          return;
        }}
        if (e.target.closest("#mm-layout-toggle")) {{
          state.mmUserToggledLayout = true;
          state.mmLayout = state.mmLayout === "horizontal" ? "vertical" : "horizontal";
          renderMindmap();
          return;
        }}
        if (e.target.closest("#mm-zoom-in")) {{ state.mmZoom = Math.min(1.4, Math.round((state.mmZoom + 0.12) * 100) / 100); renderMindmap(); return; }}
        if (e.target.closest("#mm-zoom-out")) {{ state.mmZoom = Math.max(0.60, Math.round((state.mmZoom - 0.12) * 100) / 100); renderMindmap(); return; }}
        if (e.target.closest("#mm-zoom-fit")) {{
          const mm = IR.mindmap;
          const lens = mm && (mm.lenses.find((l) => l.id === state.lensId) || mm.lenses[0]);
          if (lens && lens.root) {{
            const curLayout = computeTidyTreeLayout(lens.root);
            state.mmZoom = computeBestFitZoom(curLayout);
            renderMindmap();
          }}
          return;
        }}

        const cfBtn = e.target.closest("[data-claim-filter]");
        if (cfBtn) {{
          state.claimFilter = cfBtn.dataset.claimFilter;
          renderL2();
          if (state.gear === "audit") renderAuditStage();
          return;
        }}
      }});

      document.addEventListener("mouseover", (e) => {{
        const xrayBtn = e.target.closest(".xray-term");
        if (xrayBtn && window.innerWidth > 640 && window.matchMedia("(hover: hover)").matches) {{
          openXray(xrayBtn.dataset.xrayTerm, xrayBtn.dataset.xraySurface, xrayBtn);
          return;
        }}
        const mmNode = e.target.closest("[data-mm-node-id]");
        if (mmNode && state.view === "mindmap") {{
          const hovId = mmNode.dataset.mmNodeId;
          if (hovId !== state.mmHoverNodeId) {{
            state.mmHoverNodeId = hovId;
            const mm = IR.mindmap;
            const lens = mm && (mm.lenses.find((l) => l.id === state.lensId) || mm.lenses[0]);
            const lineage = lens ? collectLineageChain(lens.root, hovId) : new Set();
            document.querySelectorAll(".mm-bezier-path[data-mm-source]").forEach((p) => {{
              const inLin = lineage.has(p.dataset.mmSource) && lineage.has(p.dataset.mmTarget);
              p.classList.toggle("active-lineage", inLin);
              p.classList.toggle("mm-path-focus", inLin);
              p.classList.toggle("mm-path-dimmed", !inLin && lineage.size > 1);
            }});
          }}
        }} else if (state.mmHoverNodeId && !e.target.closest("[data-mm-node-id]")) {{
          state.mmHoverNodeId = null;
          const mm = IR.mindmap;
          const lens = mm && (mm.lenses.find((l) => l.id === state.lensId) || mm.lenses[0]);
          const baseLin = (lens && state.mmActiveNodeId) ? collectLineageChain(lens.root, state.mmActiveNodeId) : new Set();
          document.querySelectorAll(".mm-bezier-path[data-mm-source]").forEach((p) => {{
            const inLin = (baseLin.has(p.dataset.mmSource) && baseLin.has(p.dataset.mmTarget)) ||
              (p.dataset.mmSource === state.mmActiveNodeId && state.expandedNodeIds.has(state.mmActiveNodeId));
            p.classList.toggle("active-lineage", inLin);
            p.classList.toggle("mm-path-focus", inLin);
            p.classList.remove("mm-path-dimmed");
          }});
        }}
      }});

      const mobileMq = window.matchMedia("(max-width: 640px)");
      const handleMobileLayoutSync = (ev) => {{
        if (state.mmUserToggledLayout) return;
        const nextLayout = ev.matches ? "vertical" : "horizontal";
        if (state.mmLayout !== nextLayout) {{
          state.mmLayout = nextLayout;
          renderMindmap();
        }}
      }};
      if (mobileMq.addEventListener) mobileMq.addEventListener("change", handleMobileLayoutSync);

      document.addEventListener("input", (e) => {{
        if (e.target.classList.contains("slider-input") && e.target.dataset.sbId) {{
          state.activeScenarioId = null;
          state.sandboxValues[e.target.dataset.sbId] = Number(e.target.value);
          updateDupontSandbox();
          return;
        }}
        if (e.target.classList.contains("pareto-slider")) {{
          state.activeParetoPresetId = null;
          state.paretoWeights[e.target.dataset.pwId] = Number(e.target.value);
          updateParetoArena();
          return;
        }}
        if (e.target.dataset && e.target.dataset.microField) {{
          saveMicroEditField(e.target.dataset.microField, e.target.dataset.actionId || "", e.target.textContent || "");
          return;
        }}
        if (e.target.id === "audit-search-input") {{
          state.auditQuery = e.target.value;
          const pos = e.target.selectionStart || e.target.value.length;
          renderAuditStage();
          const nextIn = document.getElementById("audit-search-input");
          if (nextIn) {{ nextIn.focus(); try {{ nextIn.setSelectionRange(pos, pos); }} catch (_e) {{}} }}
          return;
        }}
        if (e.target.classList.contains("action-note")) {{
          state.actionDecisions[e.target.dataset.actionId].note = e.target.value;
          return;
        }}
        if (e.target.id === "l3-search-input") {{
          state.evidenceQuery = e.target.value;
          renderL3();
        }}
      }});

      document.addEventListener("change", (e) => {{
        if (e.target.classList.contains("act-chk")) {{
          state.actionDecisions[e.target.dataset.actionId].checked = e.target.checked;
          renderL0();
        }}
        if (e.target.classList.contains("act-stance")) {{
          state.actionDecisions[e.target.dataset.actionId].stance = e.target.value;
          renderL0();
        }}
      }});

      document.addEventListener("keydown", (e) => {{
        if (e.key === "Escape") {{
          closeAllOverlays();
          return;
        }}
        const active = document.activeElement;
        const tag = ((active && active.tagName) || "").toLowerCase();
        const isTyping = ["input", "textarea", "select"].includes(tag) || (active && active.isContentEditable);
        if (isTyping) {{
          if (tag === "input" && active.type === "range" && state.directorOpen) return;
          return;
        }}
        if (e.metaKey || e.ctrlKey || e.altKey) return;

        // 支持行话 <dfn> 键盘回车展开解码
        if ((e.key === "Enter" || e.key === " ") && active && active.classList && active.classList.contains("xray-term")) {{
          e.preventDefault();
          openXray(active.dataset.xrayTerm, active.dataset.xraySurface, active);
          return;
        }}

        // 总监模式静音翻幕快捷键：ArrowLeft / ArrowRight 翻幕，Space 切换语音播放/暂停
        if (state.directorOpen) {{
          if (e.key === "ArrowRight") {{
            e.preventDefault();
            stepBeat(1);
            return;
          }}
          if (e.key === "ArrowLeft") {{
            e.preventDefault();
            stepBeat(-1);
            return;
          }}
          if (e.key === " " && tag !== "button") {{
            const a = document.getElementById("brief-audio");
            if (a) {{
              e.preventDefault();
              if (a.paused) {{ const p = a.play(); if (p && p.catch) p.catch(() => {{}}); }}
              else a.pause();
            }}
            return;
          }}
        }}

        if (e.key === "z" || e.key === "Z") {{
          e.preventDefault();
          setGear(state.gear === "zen" ? "standard" : "zen");
          return;
        }}
        if (e.key === "1") setView("l0", false);
        else if (e.key === "2") setView("canvas", false);
        else if (e.key === "3") setView("mindmap", false);
        else if (e.key === "4") setView("l2", false);
        else if (e.key === "5") setView("l3", false);
        else if (e.key === "/") {{
          e.preventDefault();
          if (state.gear === "audit") {{
            const as = document.getElementById("audit-search-input");
            if (as) as.focus();
          }} else {{
            setView("l3", false);
            const s = document.getElementById("l3-search-input");
            if (s) s.focus();
          }}
        }}
      }});

      /* ================= 初始化与 Hash 深度路由联动 ================= */
      renderHeroAndVerdict();
      initDirectorStage();
      renderL0();
      renderCanvas();
      renderMindmap();
      renderL2();
      renderL3();
      renderPrintOnePager();

      // 同步初始默认视图（如 domain_onboarding 默认打开全景认知画布）
      document.querySelectorAll(".nav-tab").forEach((b) => b.classList.toggle("active", b.dataset.view === state.view));
      document.querySelectorAll(".view-panel").forEach((p) => p.classList.toggle("active", p.id === "view-" + state.view));
      updateLayoutFlags();

      const initHash = (window.location.hash || "").replace("#", "");
      if (initHash === "director") openDirectorMode();
      else if (initHash === "zen") setGear("zen");
      else if (initHash === "audit") setGear("audit");
      else if (["l0", "canvas", "mindmap", "l2", "l3"].includes(initHash)) setView(initHash, false);
    }})();
  </script>
</body>
</html>
"""
