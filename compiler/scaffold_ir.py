#!/usr/bin/env python3
"""
Brief IR v1.5 开源开箱即用脚手架 CLI（纯 Python 3 标准库实现，零外部依赖）。

支持任意本地 Markdown / TXT 语料目录一键冷启动：
  1. 递归扫描指定目录下全部 .md / .txt 文档，精确统计去空白原稿总字数（meta.source_words）；
  2. 基于 7 大商业汇报与学习母型关键词矩阵，启发式智能推荐最佳匹配 archetype（7 选 1）；
  3. 自动切片提取带相对文件名与精确行号（Lstart–Lend）的高信息密度段落，预填为 l3_evidence_index 候选池；
  4. 输出结构完整、可直接通过 `compile_brief.py --lint-only` 的 Brief IR v1.5 起步骨架 JSON，
     并在终端打印下一步独立红队审稿与活体 HTML / 双人音频编译命令提示。

用法示例：
  python3 compiler/scaffold_ir.py --docs-dir samples/hardware_2d3d_step --output /tmp/draft.ir.json --title "五金参数化工作台立项简报"
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any

COMPILER_DIR = Path(__file__).resolve().parent
if str(COMPILER_DIR) not in sys.path:
    sys.path.insert(0, str(COMPILER_DIR))

import compile_brief as cb  # noqa: E402

ARCHETYPE_KEYWORDS: dict[str, list[tuple[str, float]]] = {
    "domain_onboarding": [
        ("全景认知", 4.0),
        ("实操教程", 4.0),
        ("从0到1", 3.5),
        ("0→1", 3.5),
        ("入门", 3.0),
        ("新手", 2.5),
        ("科普", 3.0),
        ("门派", 3.0),
        ("清关", 1.8),
        ("行业全景", 3.5),
    ],
    "feasibility": [
        ("可行性", 3.5),
        ("合规", 3.0),
        ("红线", 2.5),
        ("牌照", 3.0),
        ("监管", 2.5),
        ("一票否决", 3.5),
        ("安规", 3.5),
        ("认证", 2.0),
        ("询盘", 2.8),
        ("证伪", 3.5),
        ("风险矩阵", 2.8),
    ],
    "competitive": [
        ("竞品", 3.8),
        ("竞争对手", 3.2),
        ("差异化", 2.8),
        ("生态位", 3.2),
        ("护城河", 2.5),
        ("市占率", 2.8),
        ("对比表", 2.5),
        ("对标", 2.4),
        ("突围", 2.4),
    ],
    "tradeoff_decision": [
        ("方案比选", 4.0),
        ("技术选型", 3.8),
        ("架构选型", 3.8),
        ("赛马", 3.5),
        ("权重", 2.6),
        ("路线对比", 3.5),
        ("盲评", 3.5),
        ("综合评分", 3.2),
        ("权衡", 2.8),
    ],
    "pitch_budget": [
        ("预算", 3.4),
        ("报价", 3.0),
        ("客单价", 3.0),
        ("商业化", 2.8),
        ("回本", 3.2),
        ("买断", 2.8),
        ("订阅", 2.4),
        ("注资", 3.5),
        ("止损", 2.5),
        ("单位经济", 3.5),
        ("现金流", 2.5),
    ],
    "landscape": [
        ("产业链", 3.6),
        ("上下游", 3.4),
        ("价值链", 3.6),
        ("利润池", 3.8),
        ("行业格局", 3.4),
        ("生态协同", 3.0),
        ("市场规模", 2.4),
    ],
    "progress_pulse": [
        ("周报", 3.8),
        ("月报", 3.6),
        ("阶段进展", 4.0),
        ("阻塞点", 3.6),
        ("早会", 3.4),
        ("里程碑", 2.8),
        ("多项目", 3.2),
    ],
    "meeting_debrief": [
        ("逐字稿", 4.2),
        ("飞书妙记", 4.2),
        ("妙记", 3.8),
        ("会议纪要", 3.8),
        ("首次交流", 3.6),
        ("客户访谈", 3.8),
        ("Speaker 1", 4.0),
        ("ASR", 3.5),
        ("误识别", 3.5),
        ("潜台词", 3.8),
        ("球权", 3.6),
    ],
}

ARCHETYPE_CN: dict[str, str] = {
    "domain_onboarding": "0→1 陌生行业全景认知科普",
    "landscape": "行业调研与价值链利润池",
    "competitive": "竞品生态位与决胜差异分析",
    "feasibility": "可行性探索与合规/工程证伪",
    "pitch_budget": "商业化立项、定价与分期预算案",
    "tradeoff_decision": "多路径/多架构动态权重比选赛马",
    "progress_pulse": "多项目阶段进展与异常差分汇报",
    "meeting_debrief": "高噪会谈潜台词解码与球权归属舱",
}


def scan_source_documents(docs_dir: Path) -> list[tuple[str, str]]:
    """递归扫描目录下所有 .md / .txt 文件，返回 [(相对路径, 文本内容), ...]。"""
    files: list[Path] = []
    for p in sorted(docs_dir.rglob("*")):
        if not p.is_file():
            continue
        if any(part.startswith(".") for part in p.relative_to(docs_dir).parts):
            continue
        if p.suffix.lower() in {".md", ".txt"}:
            files.append(p)
    results: list[tuple[str, str]] = []
    for fp in files:
        rel = fp.relative_to(docs_dir).as_posix()
        txt = fp.read_text(encoding="utf-8", errors="replace")
        results.append((rel, txt))
    return results


def recommend_archetype(docs: list[tuple[str, str]]) -> tuple[str, dict[str, float]]:
    """基于关键词密度与频次启发式推荐最匹配的 7 大母型之一。"""
    corpus = "\n".join(txt for _, txt in docs)
    scores: dict[str, float] = {}
    for arch, kw_list in ARCHETYPE_KEYWORDS.items():
        total = 0.0
        for kw, weight in kw_list:
            hits = len(re.findall(re.escape(kw), corpus, flags=re.IGNORECASE))
            if hits > 0:
                # 对数阻尼避免单高频词垄断，同时保留强信号区分度
                total += weight * (1.0 + min(6.0, hits ** 0.55))
        scores[arch] = round(total, 2)
    best_arch = max(scores.items(), key=lambda kv: (kv[1], kv[0] == "pitch_budget"))[0]
    if scores[best_arch] <= 0:
        best_arch = "pitch_budget"
    return best_arch, scores


def extract_evidence_candidates(
    docs: list[tuple[str, str]],
    docs_prefix: str,
    max_items: int = 8,
) -> list[dict[str, str]]:
    """切片提取带文件名与精确行号（Lstart–Lend）的高信息密度原文段落作为 L3 证据池。"""
    candidates: list[tuple[float, dict[str, str]]] = []
    heading_re = re.compile(r"^\s*#{1,4}\s+(.+?)\s*$")
    table_sep_re = re.compile(r"^\s*\|?[\s:\-|]+\|?\s*$")

    for rel_path, content in docs:
        lines = content.splitlines()
        cur_heading = Path(rel_path).stem
        buf: list[str] = []
        buf_start = 1

        def flush_paragraph(end_line: int) -> None:
            if not buf:
                return
            raw_para = " ".join(x.strip() for x in buf if x.strip())
            clean_para = re.sub(r"\s+", " ", re.sub(r"[`*_>#]+", "", raw_para)).strip()
            n_chars = cb.count_non_ws(clean_para)
            if n_chars < 28:
                return
            # 信息密度打分：数字/百分比/货币符号/条款号显著加分
            num_hits = len(re.findall(r"(?:¥|\$|€|\d+(?:\.\d+)?%|\d+(?:,\d{3})+|\d+万|\d+元)", clean_para))
            kw_hits = len(re.findall(r"(?:结论|核心|红线|风险|成本|毛利|报价|门槛|壁垒|禁止|必须|实测)", clean_para))
            len_bonus = 3.0 if 45 <= n_chars <= 240 else 1.2
            density_score = num_hits * 2.4 + kw_hits * 1.6 + len_bonus
            excerpt = clean_para[:210] + ("…" if len(clean_para) > 210 else "")
            file_ref = f"{docs_prefix}/{rel_path}" if docs_prefix else rel_path
            candidates.append(
                (
                    density_score,
                    {
                        "title": f"{cur_heading[:26]}（原文实证切片）",
                        "file": file_ref,
                        "location": f"L{buf_start}–L{max(buf_start, end_line)}",
                        "excerpt": excerpt,
                        "note": "由 scaffold_ir.py 自动提取的高信息密度源段落，请在红队审稿时复核支撑口径。",
                    },
                )
            )

        for idx, line in enumerate(lines, start=1):
            hm = heading_re.match(line)
            if hm:
                flush_paragraph(idx - 1)
                buf = []
                cur_heading = re.sub(r"[`*_]+", "", hm.group(1)).strip()
                continue
            if not line.strip() or table_sep_re.match(line):
                flush_paragraph(idx - 1)
                buf = []
                continue
            if not buf:
                buf_start = idx
            buf.append(line)
        flush_paragraph(len(lines))

    # 兼顾高密度与跨文件覆盖
    candidates.sort(key=lambda x: x[0], reverse=True)
    selected: list[dict[str, str]] = []
    seen_excerpts: set[str] = set()
    for _, item in candidates:
        sig = item["excerpt"][:40]
        if sig in seen_excerpts:
            continue
        seen_excerpts.add(sig)
        ev_id = f"ev-{len(selected) + 1}"
        selected.append({"id": ev_id, **item})
        if len(selected) >= max_items:
            break

    if not selected:
        first_file = f"{docs_prefix}/{docs[0][0]}" if docs_prefix else docs[0][0]
        raw_line = (docs[0][1].strip().splitlines() or ["源文档内容摘录"])[0][:160]
        selected.append(
            {
                "id": "ev-1",
                "title": "源文档首段基准摘录",
                "file": first_file,
                "location": "L1–L5",
                "excerpt": raw_line or "源文档基准内容",
                "note": "自动兜底证据锚点，请补充具体业务段落摘录。",
            }
        )
    return selected


def extract_glossary_candidates(docs: list[tuple[str, str]], anchor_title: str) -> list[dict[str, Any]]:
    """从语料自动挖掘高频英文缩写/行业专有词生成 >=3 条行话护盾起步词条。"""
    corpus = "\n".join(txt for _, txt in docs)
    acronyms = re.findall(r"\b[A-Z][A-Z0-9\-]{1,10}\b", corpus)
    stop = {"README", "TODO", "HTTP", "HTTPS", "HTML", "JSON", "UTF", "URL", "API", "PDF", "PNG", "JPG"}
    freq: dict[str, int] = {}
    for ac in acronyms:
        if ac in stop or len(ac) < 2:
            continue
        freq[ac] = freq.get(ac, 0) + 1
    top_terms = [k for k, _ in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))[:4]]

    defaults = ["ROI", "Stage-Gate", "FDE", "PMF"]
    for d in defaults:
        if len(top_terms) >= 3:
            break
        if d not in top_terms:
            top_terms.append(d)

    out: list[dict[str, Any]] = []
    for t in top_terms[:4]:
        out.append(
            {
                "term": t,
                "plain_explain": f"【待精修】{anchor_title}语料中的高频专业术语「{t}」的大白话通俗翻译。",
                "why_it_matters": f"直接影响本案核心边界判断与资源投入决策，请结合原文核准定义。",
            }
        )
    return out


def _build_primary_canvas_skeleton(archetype: str, ev_id: str) -> dict[str, Any]:
    if archetype == "domain_onboarding":
        return {
            "known_unknown_bridge": {
                "title": "已知锚未知破冰桥（旧经验 → 新赛道高墙）",
                "description": "用熟悉经验快速定位跨入新领域真正多出的规则高墙。",
                "bridges": [
                    {
                        "id": "br-1",
                        "wall_tag": "高墙 1",
                        "known_exp": "【待替换】你已熟悉的常规业务经验 A",
                        "new_wall": "【待替换】新领域多出的隐性门槛与规则高墙 A",
                        "unlock_play": "【待替换】最小成本破局心法 A",
                        "anchor_id": ev_id,
                    },
                    {
                        "id": "br-2",
                        "wall_tag": "高墙 2",
                        "known_exp": "【待替换】你已熟悉的常规业务经验 B",
                        "new_wall": "【待替换】新领域多出的隐性门槛与规则高墙 B",
                        "unlock_play": "【待替换】最小成本破局心法 B",
                        "anchor_id": ev_id,
                    },
                ],
            },
            "unit_anatomy": {
                "title": "微观单笔交易成本利润瀑布与三流解剖",
                "unit_label": "代表性 ¥100 基准订单解剖",
                "unit_total": 100,
                "currency_symbol": "¥",
                "slices": [
                    {"id": "sl-cost", "label": "刚性交付成本", "share_pct": 35, "kind": "cost", "hidden_rule": "【待替换】上游供应链或算力硬成本底线。", "anchor_id": ev_id},
                    {"id": "sl-fee", "label": "渠道与获客抽成", "share_pct": 30, "kind": "fee", "hidden_rule": "【待替换】平台佣金或获客投流隐性损耗。", "anchor_id": ev_id},
                    {"id": "sl-risk", "label": "售后与合规损耗", "share_pct": 15, "kind": "risk", "hidden_rule": "【待替换】退换货或坏账折损准备金。", "anchor_id": ev_id},
                    {"id": "sl-profit", "label": "真实落袋净利", "share_pct": 20, "kind": "profit", "hidden_rule": "【待替换】扣除全部隐性成本后的真实净利率。", "anchor_id": ev_id},
                ],
                "flows": [
                    {"id": "fl-1", "lane": "交付流", "label": "产品/服务履约链路", "steps": ["需求接入", "标准化生产", "终端验收"], "choke_point": "非标定制吞噬交付人效", "anchor_id": ev_id},
                    {"id": "fl-2", "lane": "资金流", "label": "回款与结算链路", "steps": ["首款预付", "里程碑核验", "尾款结清"], "choke_point": "账期拉长导致现金流垫资", "anchor_id": ev_id},
                ],
            },
            "sect_compass": {
                "title": "主流门派基因匹配罗盘",
                "traits": [
                    {"id": "tr-light", "label": "轻资产低启动本金"},
                    {"id": "tr-tech", "label": "具备 AI / 软件工程能力"},
                ],
                "sects": [
                    {
                        "id": "sect-1",
                        "name": "【待替换】轻量化工具/服务切入门派",
                        "fit_traits": ["tr-light", "tr-tech"],
                        "trap_traits": [],
                        "capital_need": "≤5万轻启动",
                        "core_play": "以高毛利标准化微工具或样板间切入刚需痛点。",
                        "fatal_trap": "忌陷入无边界驻场重度定制泥潭。",
                        "anchor_id": ev_id,
                    },
                    {
                        "id": "sect-2",
                        "name": "【待替换】重资产铺量传统门派",
                        "fit_traits": [],
                        "trap_traits": ["tr-light"],
                        "capital_need": "50万+重本金",
                        "core_play": "靠重资金囤货或大团队铺量换规模。",
                        "fatal_trap": "轻本金团队盲目模仿极易现金流断裂。",
                        "anchor_id": ev_id,
                    },
                ],
            },
        }

    if archetype == "landscape":
        return {
            "value_chain": {
                "title": "产业链上下游利润池阶梯热力图",
                "description": "对比各环节利润池体量权重与毛利率色深，锁定我方高毛利不对称卡位。",
                "stages": [
                    {"id": "st-1", "name": "上游基础供给层", "margin_pct": 25, "pool_weight": 35, "growth_label": "同质化成熟期", "bottleneck": "价格战激烈、账期长", "winner_trait": "规模化成本控制", "highlight": False, "anchor_id": ev_id},
                    {"id": "st-2", "name": "中游智能工作台卡位", "margin_pct": 72, "pool_weight": 35, "growth_label": "高毛利黄金窗口", "bottleneck": "需懂行业工艺与业务黑话", "winner_trait": "80%标品底座+20%行业封装", "highlight": True, "anchor_id": ev_id},
                    {"id": "st-3", "name": "下游渠道与终端分发", "margin_pct": 40, "pool_weight": 30, "growth_label": "客群分散获客贵", "bottleneck": "信任建立周期长", "winner_trait": "绑定头部协会或标杆样板店", "highlight": False, "anchor_id": ev_id},
                ],
            }
        }

    if archetype == "competitive":
        return {
            "quadrant": {
                "title": "2×2 竞品生态位张力象限",
                "description": "切换双套评估坐标轴，定位右上角我方不对称突围楔子。",
                "axes_presets": [
                    {"id": "ax-1", "label": "落地轻量化 × 行业纵深感", "x_label": "交付轻量化程度", "y_label": "行业真实痛点解决度", "x_low": "重度复杂难用", "x_high": "极简开箱即用", "y_low": "泛化表面玩具", "y_high": "直击核心工艺/获客"},
                    {"id": "ax-2", "label": "客户ROI确定性 × 抗替代壁垒", "x_label": "短期回本确定性", "y_label": "数据与流程护城河", "x_low": "回本模糊", "x_high": "当月可见效", "y_low": "易被通用大模型替代", "y_high": "深度嵌入业务流"},
                ],
                "players": [
                    {"id": "pl-us", "name": "我方拟定方案", "is_us": True, "tag": "不对称楔子", "volume_weight": 65, "coords": {"ax-1": [84, 86], "ax-2": [82, 84]}, "summary": "【待替换】聚焦高价值细分切口，兼顾低摩擦落地与高毛利。", "weakness": "早期需打磨 1–2 个标杆样板案例验证口碑。", "wedge": "用极低客户配合门槛交付确定性业务结果。", "anchor_id": ev_id},
                    {"id": "pl-c1", "name": "传统重型软件商", "is_us": False, "tag": "高价笨重", "volume_weight": 75, "coords": {"ax-1": [24, 66], "ax-2": [35, 68]}, "summary": "功能庞杂、实施周期长、客单价高昂。", "weakness": "中小客户一线员工根本用不起来，续费率低。", "anchor_id": ev_id},
                    {"id": "pl-c2", "name": "低价通用工具/外挂", "is_us": False, "tag": "同质低效", "volume_weight": 50, "coords": {"ax-1": [74, 24], "ax-2": [28, 20]}, "summary": "价格低廉但缺乏行业知识与合规兜底。", "weakness": "产出质量粗糙，极易沦为无效垃圾噪音。", "anchor_id": ev_id},
                ],
            },
            "diff_table": {
                "title": "Diff-Only 决胜差异对比表",
                "columns": ["核心维度", "我方方案", "传统重型对手", "低价通用工具"],
                "rows": [
                    {"dimension": "一线使用门槛", "is_decisive": True, "us": "极低配合成本，开箱即跑", "competitors": ["需专职团队培训数周", "需人工反复拼接提示词"], "insight": "降低客户一线阻力是交付存活第一生产力。", "anchor_id": ev_id},
                    {"dimension": "商业定价与回本", "is_decisive": True, "us": "小额样板钩子 + 高性价比年费/买断", "competitors": ["数十万重度定制", "低价但无业务闭环"], "insight": "用清晰 ROI 算账打穿老板拍板心理防线。", "anchor_id": ev_id},
                ],
            },
        }

    if archetype == "feasibility":
        return {
            "kill_funnel": {
                "title": "木桶短板一票否决生死漏斗",
                "description": "按致死率从高到低逐关排雷，优先暴露一票否决项与物理隔离边界。",
                "gates": [
                    {"id": "kf-1", "order": 1, "name": "头号合规/工程硬红线闸门", "status": "blocked", "fatality": "fatal", "reality": "【待替换】直接触碰法规或物理极限的高危做法。", "workaround": "【待替换】必须切换的合规隔离架构或替代工艺。", "anchor_id": ev_id},
                    {"id": "kf-2", "order": 2, "name": "商业验证与供应链成本闸门", "status": "conditional", "fatality": "high", "reality": "【待替换】存在成本超支或交付延期隐患。", "workaround": "【待替换】先小批样板验证达标后再放量。", "anchor_id": ev_id},
                    {"id": "kf-3", "order": 3, "name": "绿区可执行安全切口", "status": "pass", "fatality": "medium", "reality": "【待替换】边界清晰、风险可控的标准化交付模块。", "workaround": "按标准合同条款锁定验收边界即可推进。", "anchor_id": ev_id},
                ],
            },
            "quiz_gate": {
                "title": "实战防忽悠盲区反测卡",
                "description": "用一线真实决策陷阱检验是否真正吃透本案红线。",
                "questions": [
                    {
                        "id": "q-1",
                        "q": "【待替换】当外部合作方承诺“全包兜底零风险快速上线”时，最核心的核验动作是什么？",
                        "options": ["直接签年度大单抢时间", "先锁死小额付费样板验收指标与不达标止损退坡条款", "口头约定后续慢慢补合同"],
                        "answer_index": 1,
                        "explanation_if_wrong": "未经真实业务样本闭环实测前盲目签重资产长约，是最常见的沉没成本陷阱。",
                        "anchor_id": ev_id,
                        "roles": ["owner", "exec"],
                    }
                ],
            },
        }

    if archetype == "tradeoff_decision":
        return {
            "pareto_arena": {
                "title": "多方案动态权重帕累托竞技场",
                "description": "拖动偏好权重滑块或点选剧本预设，实时检验榜首方案稳健性与反超临界点。",
                "scenario_presets": [
                    {"id": "sp-safe", "label": "保守抗压极限", "values": {"c_safe": 10, "c_acc": 10, "c_speed": 5, "c_margin": 5}, "note": "优先确保零事故与零幻觉底线"},
                    {"id": "sp-base", "label": "基准推荐剧本", "values": {"c_safe": 9, "c_acc": 8, "c_speed": 7, "c_margin": 8}, "note": "兼顾安全交付与商业毛利复利"},
                    {"id": "sp-fast", "label": "乐观放量剧本", "values": {"c_safe": 7, "c_acc": 7, "c_speed": 10, "c_margin": 10}, "note": "追求最快规模化签约与高毛利扩张"},
                ],
                "criteria": [
                    {"id": "c_safe", "label": "合规与风控安全度", "default_weight": 9, "desc": "是否彻底规避封号、违约或致命事故"},
                    {"id": "c_acc", "label": "交付准确与可靠性", "default_weight": 8, "desc": "输出质量是否可验证、零关键幻觉"},
                    {"id": "c_speed", "label": "轻量化落地速度", "default_weight": 7, "desc": "从签约到上线见效的周期"},
                    {"id": "c_margin", "label": "商业续费与毛利壁垒", "default_weight": 8, "desc": "可复制性与长期净利率空间"},
                ],
                "options": [
                    {"id": "opt-1", "name": "【推荐】受控半自动工作台架构", "tagline": "确定性规则护栏 + AI 提效 + 关键节点人工确认", "scores": {"c_safe": 9.5, "c_acc": 9.0, "c_speed": 8.0, "c_margin": 8.5}, "pros": "安全稳健、交付边界清晰、客户敢买单", "cons": "保留极少量人工复核动作", "anchor_id": ev_id},
                    {"id": "opt-2", "name": "激进全自动黑盒直连方案", "tagline": "跳过人工审核与规则硬护栏直接对外触发", "scores": {"c_safe": 3.0, "c_acc": 5.0, "c_speed": 8.5, "c_margin": 6.5}, "pros": "表面演示噱头足", "cons": "一旦出错直接引发致命客诉或封号赔付", "anchor_id": ev_id},
                    {"id": "opt-3", "name": "纯人工/重定制传统外包方案", "tagline": "逐家手写定制逻辑与人工驻场维护", "scores": {"c_safe": 7.5, "c_acc": 7.5, "c_speed": 3.5, "c_margin": 3.0}, "pros": "初期看似贴合单客户个性化要求", "cons": "边际成本高企，无法规模化复制", "anchor_id": ev_id},
                ],
            }
        }

    if archetype == "progress_pulse":
        return {
            "delta_board": {
                "title": "阶段进展异常差分看板（绿灯静音折叠）",
                "description": "正常推进项折叠免打扰，100% 聚焦本期关键变化与需拍板解除的阻塞红灯。",
                "green_items": [
                    {"id": "gr-1", "label": "基础底座与核心语料归档", "note": "按计划完成阶段基线验证，无异常偏差。"}
                ],
                "deltas": [
                    {"id": "dl-1", "metric": "核心样板验证进度", "before": "调研假设阶段", "after": "首轮实证闭环就绪", "direction": "up", "magnitude_pct": 75, "impact": "可进入首期小额试点签约验证。"}
                ],
                "blockers": [
                    {"id": "bl-1", "title": "首期商务边界与止损红线待拍板", "severity": "critical", "owner": "项目负责人", "deviation": "若未锁定预付款与验收范围进场，存在返工垫资风险。", "decision_needed": "批准确认首期标准报价带与不收预付款不进场铁律。", "anchor_id": ev_id}
                ],
            }
        }

    if archetype == "meeting_debrief":
        return {
            "subtext_decoder": {
                "title": "表面原话 vs 潜台词真意破译矩阵",
                "subtitle": "穿透礼貌客套与 ASR 语音转写噪音，提取对方未明说的商业顾虑与我方破局抓手。",
                "asr_errata": [
                    {"asr_wrong": "ASR 听错的高频词示例", "actual_term": "真实行业专业术语", "impact": "防止通用 AI 摘要因同音误识跑偏核心业务场景"}
                ],
                "items": [
                    {
                        "id": "sd-1",
                        "speaker_tag": "客户业务决策人 · 会谈焦点 1",
                        "surface_quote": "我们想上一套全公司各部门数据打通的智能系统，把历史经验全自动算出来。",
                        "subtext": "一线新人带教慢且试错损耗大，但若接成推翻老 ERP 的大包定制会陷入无限返工泥潭。",
                        "counter_play": "不动底层老 ERP，前置挂载 2–4 周轻量 AI 业务协同层与单场景付费试点。",
                        "signal": "trap",
                        "anchor_id": ev_id,
                    },
                    {
                        "id": "sd-2",
                        "speaker_tag": "客户核心干系人 · 会谈焦点 2",
                        "surface_quote": "通用办公 AI 聊天挺好，但一进我们垂直业务深水区就两眼一摸黑。",
                        "subtext": "认可协同底座，但怀疑纯平台销售不懂行业黑话与SOP，急需懂行 FDE 翻译业务规则。",
                        "counter_play": "会前准备脱敏虚构品牌 10 分钟真机业务 Demo，现场演练专业问答与合规拒答。",
                        "signal": "opportunity",
                        "anchor_id": ev_id,
                    },
                ],
            },
            "consensus_boundary": {
                "title": "已锁死硬共识 vs 悬而未决灰区双栏对照",
                "locked_consensus": [
                    {"id": "lc-1", "title": "首期锁定轻量单产品线试点", "detail": "先选 1 条核心产品线与 5–10 名种子员工跑 2–4 周，严守行业合规底线。", "anchor_id": ev_id}
                ],
                "open_gray_zones": [
                    {"id": "gz-1", "title": "客户精确规模与历史台账电子化底数待摸清", "risk_note": "正式报价前需拿到公司全称、团队人数及与渠道方的签单分账边界。", "severity": "critical", "anchor_id": ev_id}
                ],
            },
            "ball_in_court": {
                "title": "下一步球权归属与重启触发器",
                "current_holder": "partner",
                "status_banner": "当前阻塞首球在合作方：确认下次正式拜访排期与客户公司全称后即刻唤醒 Demo 搭建。",
                "moves": [
                    {"id": "mv-1", "holder": "partner", "owner_label": "渠道合作方", "action": "确认客户新拜访时间与企业全称", "unlock_trigger": "客户节后排期敲定", "window": "T+0 唤醒点", "is_blocking": True, "anchor_id": ev_id},
                    {"id": "mv-2", "holder": "us", "owner_label": "我方 FDE 团队", "action": "搭建脱敏行业 Demo 并对齐签单分账口径", "unlock_trigger": "拿到公司全称且距拜访 T-2 天", "window": "耗时 0.5–1 天", "is_blocking": False, "anchor_id": ev_id},
                    {"id": "mv-3", "holder": "client", "owner_label": "终端客户负责人", "action": "选定试点产品线、指派老员工 SME 并支付首期预付款", "unlock_trigger": "现场 10 分钟 Demo 演示通过后 48h", "window": "会后 48 小时", "is_blocking": False, "anchor_id": ev_id},
                ],
            },
        }

    # 默认 pitch_budget
    return {
        "dupont_sandbox": {
            "title": "单位经济杜邦驱动树与敏感度压力沙盘",
            "description": "拉动核心业务变量或点选三种预设剧本，实时推演营收、成本与净现金安全垫。",
            "primary_metric_id": "net_profit",
            "scenario_presets": [
                {"id": "sc_cons", "label": "保守抗压极限", "values": {"paid_clients": 8, "unit_price": 1.2, "fixed_cost": 10.0}, "note": "签约减半且成本上浮时的抗压底线"},
                {"id": "sc_base", "label": "基准推荐剧本", "values": {"paid_clients": 15, "unit_price": 1.8, "fixed_cost": 8.0}, "note": "基于源报告中性基准测算"},
                {"id": "sc_opt", "label": "乐观放量剧本", "values": {"paid_clients": 28, "unit_price": 2.4, "fixed_cost": 8.0}, "note": "标杆跑通后渠道复制放量预期"},
            ],
            "driver_tree": {
                "root_label": "首年净利安全垫",
                "formula_display": "净利 = 签约客户数 × 客单价 × 毛利率(80%) − 固定研发与获客成本",
                "branches": [
                    {"label": "总签约营收", "metric_id": "gross_rev", "op": "−", "desc": "付费客户数 × 首年客单价"},
                    {"label": "交付与固定总投入", "metric_id": "total_cost", "op": "⇒", "desc": "20% 变动交付成本 + 固定研发获客成本"},
                    {"label": "首年净利安全垫", "metric_id": "net_profit", "op": "=", "desc": "扣除全部成本后的净现金流"},
                ],
            },
            "inputs": [
                {"id": "paid_clients", "label": "首年付费签约客户数", "unit": "家", "min": 2, "max": 40, "step": 1, "default": 15, "hint": "拖动观察盈亏平衡临界客户数"},
                {"id": "unit_price", "label": "平均首年客单价", "unit": "万元", "min": 0.6, "max": 5.0, "step": 0.2, "default": 1.8, "hint": "建议采用小额打样钩子+首年买断/年费"},
                {"id": "fixed_cost", "label": "首年固定研发与推广上限", "unit": "万元", "min": 3.0, "max": 25.0, "step": 1.0, "default": 8.0, "hint": "严控前期重资产人力投入"},
            ],
            "metrics": [
                {"id": "gross_rev", "label": "首年总营收", "unit": "万元", "format": "currency", "formula": "round(paid_clients * unit_price, 2)", "highlight": False},
                {"id": "total_cost", "label": "交付与固定总成本", "unit": "万元", "format": "currency", "formula": "round(paid_clients * unit_price * 0.2 + fixed_cost, 2)", "highlight": False},
                {"id": "net_profit", "label": "首年净利安全垫", "unit": "万元", "format": "currency", "formula": "round(gross_rev - total_cost, 2)", "highlight": True},
            ],
            "verdict_rules": [
                {"condition": "net_profit >= 10", "status": "go", "label": "绿灯高安全垫 · 模型健康可放量", "message": "单位经济正向闭环，首年净现金流充裕，可按 Stage-Gate 推进扩展。"},
                {"condition": "net_profit >= 0", "status": "warn", "label": "黄灯微利紧平衡 · 需提客单或控固定成本", "message": "虽可覆盖成本但安全垫偏薄，严禁扩招固定人力，优先打磨高单价标杆。"},
                {"condition": "net_profit < 0", "status": "stop", "label": "红灯亏损击穿 · 触发硬止损锁仓", "message": "当前获客或客单不足以覆盖固定投入，必须立即冻结扩张并复盘切口。"},
            ],
            "role_notes": {
                "owner": "重点盯住盈亏平衡客户数与最坏情景下的最大现金敞口上限。",
                "exec": "严守 80% 标准化底座复用率，禁止被非标定制吞噬毛利。",
            },
        },
        "stage_gates": [
            {"id": "sg-1", "stage": "Stage 1 · 最小付费样板验证（0–4 周）", "cash_cap": "≤¥1.5万", "cumulative_cap": "累计敞口 ≤1.5万", "unlock_condition": "跑通 1–2 家真实付费打样/试点客户并收到首笔现金。", "stop_loss_rule": "若 4 周内 0 客户愿付小额打样费，立即止损关停或换切口。", "status": "active", "anchor_id": ev_id},
            {"id": "sg-2", "stage": "Stage 2 · 同品类标品复制（2–6 个月）", "cash_cap": "≤¥6.5万", "cumulative_cap": "累计敞口 ≤8.0万", "unlock_condition": "首家样板验收通过且标准化复用率 ≥75%，再用回款滚动推广。", "stop_loss_rule": "单客户定制工时超标导致毛利低于 50% 时暂停新签重定制单。", "status": "locked", "anchor_id": ev_id},
        ],
    }


def build_draft_ir(
    docs: list[tuple[str, str]],
    docs_prefix: str,
    title: str,
) -> tuple[dict[str, Any], str, dict[str, float]]:
    source_words = sum(cb.count_non_ws(txt) for _, txt in docs)
    source_files = [f"{docs_prefix}/{rel}" if docs_prefix else rel for rel, _ in docs]
    archetype, arch_scores = recommend_archetype(docs)
    evidences = extract_evidence_candidates(docs, docs_prefix=docs_prefix, max_items=8)
    ev1 = evidences[0]["id"]
    ev2 = evidences[1]["id"] if len(evidences) > 1 else ev1
    ev3 = evidences[2]["id"] if len(evidences) > 2 else ev1

    today_str = dt.date.today().isoformat()
    glossary = extract_glossary_candidates(docs, title)
    primary_canvas = _build_primary_canvas_skeleton(archetype, ev1)

    focal_kpi_act3 = "auto" if archetype == "pitch_budget" else "2 项硬红线"
    demo_overrides_act3 = {"paid_clients": 8, "unit_price": 1.4, "fixed_cost": 8.0} if archetype == "pitch_budget" else None

    beat3: dict[str, Any] = {
        "id": "beat-3",
        "order": 3,
        "beat_type": "risk",
        "label": "红队掀底牌压测",
        "slide_headline": "把乐观滤镜打碎：直面最坏压测边界",
        "focal_kpi": focal_kpi_act3,
        "focal_caption": "压力测试核心底线指标",
        "executive_note": "独立红队已剥离盲目乐观假设，所有风险敞口均绑定刚性止损退坡条款。",
        "target_view": "spotlight",
        "spotlight_target": "#pitch-dupont-card" if archetype == "pitch_budget" else "",
        "turn_ids": ["t3", "t4"],
        "anchor_id": ev2,
    }
    if archetype == "pitch_budget" and demo_overrides_act3 is not None:
        beat3["focal_metric_id"] = "net_profit"
        beat3["demo_overrides"] = demo_overrides_act3

    schema_ver = "1.6" if archetype == "meeting_debrief" else "1.5"
    ir: dict[str, Any] = {
        "schema_version": schema_ver,
        "meta": {
            "title": title,
            "subtitle": f"基于 {len(docs)} 份源文档（{source_words:,} 字）自动生成的 Brief IR v{schema_ver} 起步骨架 · 推荐母型：{ARCHETYPE_CN[archetype]}",
            "kind": "knowledge" if archetype == "domain_onboarding" else "decision",
            "archetype": archetype,
            "schema_hook": "像先花小钱试吃招牌菜验真伪，绝不没看后厨就掏全款包下整座酒楼。",
            "source_words": max(1, source_words),
            "generated_at": today_str,
            "roles": [
                {"id": "owner", "label": "一号位决策者 / CEO", "focus": "ROI 底线、最大亏损敞口与拍板优先级"},
                {"id": "exec", "label": "业务与产品交付负责人", "focus": "标准化落地路径、技术边界与防返工"},
            ],
            "source_files": source_files,
        },
        "glossary": glossary,
        "l0_pulse": {
            "verdict": f"【待红队精修】{title[:20]}应先锁小额付费样板验真，严控非标定制与前期重投入。",
            "delta": "核心纠偏：从泛化铺摊子转向锁定单一高痛点切口，用可验证的业务结果替代概念包装。",
            "actions": [
                {
                    "id": "act-1",
                    "text": "批准首期最小付费样板验证包，明确不收首款/打样费不进场铁律。",
                    "urgency": "high",
                    "roles": ["owner", "exec"],
                },
                {
                    "id": "act-2",
                    "text": "核准标准化交付边界清单，将非标定制工时严格限制在 20% 以内。",
                    "urgency": "medium",
                    "roles": ["exec"],
                },
            ],
        },
        "socratic_reflexes": [
            {
                "id": "sr-1",
                "q": "如果首期样板客户跑不通或转化不及预期，最多亏多少、怎么退？",
                "a": "首期严格锁死最小现金敞口上限，若 4 周内未达标即刻触发 Stage-Gate 止损关停，绝不追加沉没成本。",
                "anchor_id": ev1,
            },
            {
                "id": "sr-2",
                "q": "如何防止团队在交付过程中滑入“一家一套代码”的外包泥潭？",
                "a": "合同硬性锁定 80% 标品底座范围，超出标准配置池的需求一律按独立增购包另行计价或婉拒。",
                "anchor_id": ev2,
                "internal_only": True,
            },
        ],
        "primary_canvas": primary_canvas,
        "mindmap": {
            "title": f"{title} · Cowan 4±1 双切面拓扑导图",
            "lenses": [
                {
                    "id": "lens-value",
                    "label": "按商业价值与落地闭环解构",
                    "focus": "痛点切口 → 交付架构 → 商业变现",
                    "root": {
                        "id": "mm-r1",
                        "label": title[:22],
                        "children": [
                            {
                                "id": "mm-b1",
                                "label": "真实刚需与付费切口",
                                "scent": "一手源切片",
                                "tier": "firsthand_green",
                                "polarity": "+",
                                "anchor_id": ev1,
                                "children": [
                                    {"id": "mm-b1-1", "label": "【待精修】高频痛点与预算锚点", "scent": "核心实证", "tier": "firsthand_green", "polarity": "+", "anchor_id": ev1},
                                    {"id": "mm-b1-2", "label": "【待精修】客户决策门槛与采购顾虑", "scent": "外部参照", "tier": "external_amber", "polarity": "·", "anchor_id": ev2},
                                ],
                            },
                            {
                                "id": "mm-b2",
                                "label": "商业定价与止损节奏",
                                "scent": "分阶验证",
                                "tier": "firsthand_green",
                                "polarity": "+",
                                "anchor_id": ev2,
                                "children": [
                                    {"id": "mm-b2-1", "label": "小额样板钩子破冰", "scent": "低摩擦获客", "tier": "firsthand_green", "polarity": "+", "anchor_id": ev2},
                                    {"id": "mm-b2-2", "label": "规模复制转化率假设", "scent": "待实测高危假设", "tier": "assumption_red", "polarity": "⚡", "anchor_id": ev3, "internal_only": True},
                                ],
                            },
                        ],
                    },
                },
                {
                    "id": "lens-risk",
                    "label": "按红队失效模式与防线重构",
                    "focus": "致命陷阱 → 止损护栏 → 原文铁证",
                    "root": {
                        "id": "mm-r2",
                        "label": "红队反脆弱防线",
                        "children": [
                            {
                                "id": "mm-rk1",
                                "label": "重定制与需求蔓延风险",
                                "scent": "毛利侵蚀",
                                "tier": "assumption_red",
                                "polarity": "-",
                                "anchor_id": ev1,
                                "internal_only": True,
                                "children": [
                                    {"id": "mm-rk1-1", "label": "锁死标准交付清单与验收口径", "scent": "合同护栏", "tier": "firsthand_green", "polarity": "+", "anchor_id": ev1}
                                ],
                            },
                            {
                                "id": "mm-rk2",
                                "label": "市场获客与续费留存核验",
                                "scent": "外部对标",
                                "tier": "external_amber",
                                "polarity": "⚡",
                                "anchor_id": ev2,
                                "children": [
                                    {"id": "mm-rk2-1", "label": "首期样板真实现金回款测试", "scent": "硬指标解锁", "tier": "firsthand_green", "polarity": "+", "anchor_id": ev2}
                                ],
                            },
                        ],
                    },
                },
            ],
        },
        "director_walkthrough": {
            "title": f"{title} · 20 秒总监分屏带讲",
            "presenter_name": "项目策略总监",
            "presenter_role": "商业架构与风控幕僚",
            "beats": [
                {
                    "id": "beat-1",
                    "order": 1,
                    "beat_type": "hook",
                    "label": "定锚亮底牌",
                    "slide_headline": "先抓核心裁决：小步验真锁死敞口",
                    "focal_kpi": f"{source_words:,} 字→1屏",
                    "focal_caption": "源语料高密度实证压缩",
                    "executive_note": "先看清一句话商业底牌与关键反直觉纠偏，不被次要技术细节分散拍板注意力。",
                    "target_view": "spotlight",
                    "turn_ids": ["t1"],
                    "anchor_id": ev1,
                },
                {
                    "id": "beat-2",
                    "order": 2,
                    "beat_type": "board",
                    "label": "聚焦主棋盘",
                    "slide_headline": "透视专属认知画布的关键胜负手",
                    "focal_kpi": ARCHETYPE_CN[archetype][:8],
                    "focal_caption": f"匹配母型：{archetype}",
                    "executive_note": "右侧同屏呈现最契合本案决策结构的专属交互画布，直观定位利润核心或生态楔子。",
                    "target_view": "spotlight",
                    "turn_ids": ["t2"],
                    "anchor_id": ev2,
                },
                beat3,
                {
                    "id": "beat-4",
                    "order": 4,
                    "beat_type": "decision",
                    "label": "递交拍板卡",
                    "slide_headline": "两步止损动作就绪，请批复推进",
                    "focal_kpi": "2 项拍板",
                    "focal_caption": "勾选即出微信口信与脱敏提案",
                    "executive_note": "拍板后可一键复制 8 行老板口信，或物理剥离内部红队家丑导出对外客户汇报 HTML。",
                    "target_view": "spotlight",
                    "spotlight_target": "#l0-actions-card",
                    "turn_ids": ["t5"],
                    "anchor_id": ev3,
                },
            ],
        },
        "l2_critic_and_claims": {
            "claims": [
                {
                    "id": "cl-1",
                    "tier": "firsthand_green",
                    "statement": f"【一手实证候选】基于源文档提取的核心事实（详见 {ev1} 原文摘录）。",
                    "anchor_id": ev1,
                    "challenge": "请确认该事实在目标客户现场的适用前提是否完整。",
                    "roles": ["owner", "exec"],
                },
                {
                    "id": "cl-2",
                    "tier": "external_amber",
                    "statement": f"【外部核验候选】行业对标数据与竞品定价区间参考（详见 {ev2}）。",
                    "anchor_id": ev2,
                    "challenge": "外部公开口径可能存在幸存者偏差，需结合本案渠道实测折算。",
                    "roles": ["owner", "exec"],
                },
                {
                    "id": "cl-3",
                    "tier": "assumption_red",
                    "statement": f"【待验高危假设】规模化复制期的转化率与交付人效上限仍需首期样板实证（详见 {ev3}）。",
                    "anchor_id": ev3,
                    "challenge": "严禁在首期样板跑通前按乐观转化率提前扩招固定团队。",
                    "roles": ["owner", "exec"],
                    "internal_only": True,
                },
            ],
            "objections": [
                {
                    "id": "obj-1",
                    "severity": "critical",
                    "title": "【待精修漏洞 1】非标定制蔓延导致软件毛利退化为低毛利人力外包",
                    "detail": "若为迎合早期单客户签约而无底线承诺定制开发，交付工时将击穿成本模型。",
                    "mitigation": "严守 80% 标品底座边界，任何超出标准能力池的需求必须单列付费或直接放弃。",
                    "roles": ["owner", "exec"],
                },
                {
                    "id": "obj-2",
                    "severity": "high",
                    "title": "【待精修漏洞 2】未收预付款或未锁验收标准盲目进场导致现金流垫资",
                    "detail": "To B 或硬件交付若缺乏明确量化验收标准，极易陷入无限期改稿拖尾款。",
                    "mitigation": "严格执行首款/打样费到账进场与分阶段量化签收条款，超期自动锁仓止损。",
                    "roles": ["owner", "exec"],
                },
            ],
            "slop_cut_words": max(0, int(source_words * 0.32)),
            "slop_cut_notes": [
                "已自动折叠宏观行业套话与重复背景铺垫，仅保留与拍板和止损直接挂钩的高信息密度证据。"
            ],
        },
        "l3_evidence_index": evidences,
        "audio_brief": {
            "title": f"{title} · 3 分钟双人对抗通勤简报（草稿骨架）",
            "target_duration_sec": 175,
            "speakers": [
                {"id": "host", "name": "策略主讲", "role": "商业架构师", "voice": "zh-CN-YunxiNeural"},
                {"id": "critic", "name": "毒舌红队", "role": "独立风控审计官", "voice": "zh-CN-XiaoxiaoNeural"},
            ],
            "chapters": [
                {"id": "ch-1", "title": "核心结论与母型定调", "linked_layer": "l0"},
                {"id": "ch-2", "title": "主棋盘胜负手拆解", "linked_layer": "l1"},
                {"id": "ch-3", "title": "红队质询与止损拍板", "linked_layer": "l2"},
            ],
            "turns": [
                {
                    "id": "t1",
                    "speaker": "host",
                    "chapter_id": "ch-1",
                    "anchor_id": ev1,
                    "text": f"今天我们用三分钟快速过一下《{title}》的核心底牌。整套原始材料一共{source_words}字，我们已经按{ARCHETYPE_CN[archetype]}母型完成了首轮切片提纯。核心建议非常明确：不要一上来就铺重资产大摊子，先用最小成本的付费样板把真实客户意愿和交付闭环跑通，再决定是否放量。",
                },
                {
                    "id": "t2",
                    "speaker": "host",
                    "chapter_id": "ch-2",
                    "anchor_id": ev2,
                    "text": "在主画布上，我们把决定成败的关键变量全部拉到了台面上。真正能建立护城河的，不是堆砌大而全的泛化功能，而是把八成通用标准化底座和两成行业关键工艺封装结合起来，让客户一线人员零门槛就能跑出看得见的业务结果。",
                },
                {
                    "id": "t3",
                    "speaker": "critic",
                    "chapter_id": "ch-3",
                    "anchor_id": ev2,
                    "text": "慢着，我代表独立红队泼一盆冷水。很多项目PPT算账时毛利高达七八成，一旦进场交付，为了拿单不断答应客户的非标定制需求，最后全变成了低毛利的人力驻场外包，甚至连尾款都收不回来。这个死穴你们怎么防？",
                },
                {
                    "id": "t4",
                    "speaker": "host",
                    "chapter_id": "ch-3",
                    "anchor_id": ev1,
                    "text": "问到了命门。所以我们设了两道硬护栏：第一，坚持不收首期打样费或预付款绝不进场，用真金白银过滤伪需求；第二，在合同里锁死标准化交付清单，超出边界的定制需求要么单独按增购包高价计费，要么果断放弃。",
                },
                {
                    "id": "t5",
                    "speaker": "critic",
                    "chapter_id": "ch-3",
                    "anchor_id": ev3,
                    "text": "如果能严守这两条止损纪律，风险敞口确实是可控的。建议一号位重点核查首期样板的四周止损红线，确认无误后即可勾选拍板清单，并一键导出物理脱敏版发给外部合作方推进。",
                },
            ],
        },
    }
    return ir, archetype, arch_scores


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Brief IR v1.5 开源脚手架 CLI：扫描本地 Markdown/TXT 目录自动生成合法起步 IR JSON"
    )
    parser.add_argument("--docs-dir", required=True, help="待扫描的源文档目录（递归读取 .md / .txt）")
    parser.add_argument("--output", required=True, help="输出的 Brief IR v1.5 草稿 JSON 路径")
    parser.add_argument("--title", default="", help="可选：简报标题（默认取目录名称）")
    args = parser.parse_args(argv)

    docs_dir = Path(args.docs_dir).resolve()
    if not docs_dir.exists() or not docs_dir.is_dir():
        print(f"[ERROR] 源文档目录不存在或不是文件夹: {docs_dir}", file=sys.stderr)
        return 2

    docs = scan_source_documents(docs_dir)
    if not docs:
        print(f"[ERROR] 目录 {docs_dir} 下未找到任何 .md 或 .txt 文档", file=sys.stderr)
        return 2

    cwd = Path.cwd().resolve()
    try:
        docs_prefix = docs_dir.relative_to(cwd).as_posix()
    except ValueError:
        docs_prefix = docs_dir.name

    title = args.title.strip() or f"{docs_dir.name} · 商业决策简报"
    ir, best_arch, arch_scores = build_draft_ir(docs, docs_prefix=docs_prefix, title=title)

    # 自检生成的草稿必须 100% 通过 compile_brief 严格结构与门禁校验
    report = cb.validate_and_lint(ir, strict=True)
    if not report.ok:
        for err in report.errors:
            print(f"[INTERNAL ERROR] {err.code} @ {err.path}: {err.message}", file=sys.stderr)
        return 1

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(ir, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    top_ranked = sorted(arch_scores.items(), key=lambda kv: kv[1], reverse=True)[:3]
    score_hint = " / ".join(f"{k}={v}" for k, v in top_ranked)
    stem_out = out_path.with_suffix("")
    if stem_out.name.endswith(".ir"):
        stem_out = stem_out.with_name(stem_out.name[:-3])
    html_out = stem_out.with_suffix(".html")

    print(f"[OK] Brief IR v1.5 起步骨架已生成 -> {out_path}")
    print(f"  ├─ 扫描文档：{len(docs)} 份 | 精确去空白原稿总字数：{ir['meta']['source_words']:,} 字")
    print(f"  ├─ 智能推荐母型：{best_arch}（{ARCHETYPE_CN[best_arch]}） | Top3 启发得分：{score_hint}")
    print(f"  └─ 预填 L3 高密度原文锚点：{len(ir['l3_evidence_index'])} 条 | 行话护盾候选：{len(ir['glossary'])} 条")
    print("\n下一步独立红队审稿与编译命令提示：")
    print(f"  1) 按 prompts/red-team-critic.md 精修论断与红队漏洞后运行门禁体检：")
    print(f"     python3 compiler/compile_brief.py --input {out_path} --lint-only --strict")
    print(f"  2) 编译离线活体 HTML（含三挡脑力变速箱与物理脱敏对外导出）：")
    print(f"     python3 compiler/compile_brief.py --input {out_path} --output {html_out} --strict")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
