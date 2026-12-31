"""Brief IR v1.6 Open-Source Distribution Test Suite (Compiler, 8 Archetypes, AST Safety, Geometry & Sanitization)."""

from __future__ import annotations

import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "compiler"))

import compile_audio as ca  # noqa: E402
import compile_benchmark as cbm  # noqa: E402
import compile_brief as cb  # noqa: E402
import compile_hub as ch  # noqa: E402
import compile_playground as cpg  # noqa: E402
import scaffold_ir as scf  # noqa: E402
import v1_template as vt  # noqa: E402


def make_valid_audio_brief() -> dict:
    return {
        "title": "3分钟通勤双人辩论测试版",
        "target_duration_sec": 180,
        "speakers": [
            {"id": "advisor", "name": "理性总顾问", "role": "结论定调与商业推进", "voice": "zh-CN-XiaoxiaoNeural"},
            {"id": "red_team", "name": "红队风控官", "role": "拆穿漏洞与底线压测", "voice": "zh-CN-YunjianNeural"},
        ],
        "chapters": [
            {"id": "ch1", "title": "15秒定调", "linked_layer": "l0"},
            {"id": "ch2", "title": "红队炮火", "linked_layer": "l2"},
        ],
        "turns": [
            {
                "id": "t1",
                "speaker": "advisor",
                "chapter_id": "ch1",
                "text": "直接先给今天的核心结论：一期样板项目必须坚持全款现金交付，绝不能用空口股份抵开发款，同时要把真实成本线和对外报价机制彻底切清，避免前端谈单失控造成毛利击穿。经过完整人天核算，只要锁死书面范围清单，第一阶段完全可以实现稳健盈利并迅速拿下标杆案例，为后续跨赛道标准化复制建立扎实基础。",
                "anchor_id": "E1",
            },
            {
                "id": "t2",
                "speaker": "red_team",
                "chapter_id": "ch1",
                "text": "等等，我先泼一盆冷水！你嘴上说稳健盈利，但财务压测已经摆在眼前：一旦需求反复引发百分之二十返工，或者因为档期冲突被迫切给外部双人团队交付，原来那个报价下限根本兜不住，轻则毛利腰斩，重则直接倒贴亏损，你凭什么保证甲方不会无限加需求？",
                "anchor_id": "E1",
            },
            {
                "id": "t3",
                "speaker": "advisor",
                "chapter_id": "ch2",
                "text": "这正是我们把安全线上调并引入前置核查清单的原因。签约前必须把六项最小核查全部跑完，而且硬件由甲方直采不垫资，避免长采购流程拖期把整期验收和回款一起卡死。与此同时，合同里把数据物理隔离红线写死，绝不把核心参数送往外部公有大模型。",
                "anchor_id": "E2",
            },
            {
                "id": "t4",
                "speaker": "red_team",
                "chapter_id": "ch2",
                "text": "话要说透，甲方口头提到的预收资金规模目前还没有看到正式书面账单，属于典型的高危未验证假设，千万不能因此降低首期现金预付比例。如果今天要拍板，只有两条硬底线不能松口：第一是首付比例绝不低于红线，第二是没有前置核查实证前只发条件报价，这样才算真正守住了现金流与合规安全。",
                "anchor_id": "E2",
            },
        ],
    }


def make_valid_v1_ir(archetype: str = "pitch_budget", schema_version: str = "1.6") -> dict:
    canvas_by_arch = {
        "domain_onboarding": {
            "known_unknown_bridge": {
                "title": "已知锚未知破冰桥",
                "description": "用熟悉国内电商经验秒懂跨境新规则。",
                "bridges": [
                    {"id": "br1", "known_exp": "国内快递三天达且退货便宜", "new_wall": "跨境头程海运压款45天且海外退件即报废", "wall_tag": "物流与资金墙", "unlock_play": "小单快反测款后再发海外仓", "anchor_id": "E1"},
                    {"id": "br2", "known_exp": "国内平台投流买量即出单", "new_wall": "海外独立站缺乏信任背书转化率腰斩", "wall_tag": "信任与合规墙", "unlock_play": "本土创作者实测叠加清晰退换承诺", "anchor_id": "E2"},
                ],
            },
            "unit_anatomy": {
                "title": "微观单笔 $100 跨境订单三流解剖",
                "unit_label": "$100 代表性出海零售订单",
                "unit_total": 100,
                "currency_symbol": "$",
                "slices": [
                    {"id": "sl1", "label": "出厂BOM", "share_pct": 22, "kind": "cost", "hidden_rule": "含包装损耗", "anchor_id": "E1"},
                    {"id": "sl2", "label": "跨境头尾程履约", "share_pct": 24, "kind": "fee", "hidden_rule": "旺季附加费高", "anchor_id": "E1"},
                    {"id": "sl3", "label": "平台佣金与投流", "share_pct": 32, "kind": "fee", "hidden_rule": "竞价随旺季上浮", "anchor_id": "E2"},
                    {"id": "sl4", "label": "退货与税费预提", "share_pct": 8, "kind": "risk", "hidden_rule": "本地销毁费高", "anchor_id": "E2"},
                    {"id": "sl5", "label": "真实到手净利", "share_pct": 14, "kind": "profit", "hidden_rule": "周转决定全年ROE", "anchor_id": "E1"},
                ],
                "flows": [
                    {"id": "fl1", "lane": "商品流", "label": "供应链至海外买家", "steps": ["制造工厂", "跨境头程", "海外仓", "尾程派送"], "choke_point": "断货丢权重与滞销仓储费", "anchor_id": "E1"},
                    {"id": "fl2", "lane": "资金流", "label": "外币结算回流", "steps": ["买家支付", "平台托管14天", "合规结汇公户"], "choke_point": "账期错配与风控冻款", "anchor_id": "E2"},
                ],
            },
            "sect_compass": {
                "title": "主流门派基因匹配罗盘",
                "traits": [{"id": "light_cap", "label": "轻本金 ≤5万"}, {"id": "ai_skill", "label": "具备软件工程能力"}],
                "sects": [
                    {"id": "sect_a", "name": "垂直微 SaaS 卖水派", "fit_traits": ["light_cap", "ai_skill"], "capital_need": "1–3 万元", "core_play": "切高痛点细分插件收订阅费", "fatal_trap": "忌做大而全重型 ERP", "anchor_id": "E1"},
                    {"id": "sect_b", "name": "重资产海外仓铺货派", "fit_traits": [], "trap_traits": ["light_cap"], "capital_need": "100 万元以上", "core_play": "大批量海运备货抢标品位", "fatal_trap": "滞销库存与仓储费双向爆仓", "anchor_id": "E2"},
                ],
            },
        },
        "landscape": {
            "value_chain": {
                "title": "行业价值链利润池阶梯图",
                "description": "定位产业链最肥的高毛利环节。",
                "stages": [
                    {"id": "s1", "name": "上游硬件代工", "margin_pct": 18, "growth_label": "年增 12%", "pool_weight": 25, "bottleneck": "价格战激烈", "winner_trait": "规模效应", "highlight": False, "anchor_id": "E1"},
                    {"id": "s2", "name": "中游智能工作台", "margin_pct": 76, "growth_label": "年增 45%", "pool_weight": 85, "bottleneck": "行业规则沉淀", "winner_trait": "80%标品底座+20%配置", "highlight": True, "anchor_id": "E1"},
                    {"id": "s3", "name": "下游渠道分销", "margin_pct": 28, "growth_label": "年增 18%", "pool_weight": 45, "bottleneck": "获客成本高", "winner_trait": "行业生态绑定", "highlight": False, "anchor_id": "E2"},
                ],
            }
        },
        "competitive": {
            "quadrant": {
                "title": "2×2 生态位张力象限",
                "description": "对比核心玩家与我方不对称楔子。",
                "axes_presets": [
                    {"id": "ax1", "label": "情绪共鸣 × 复购毛利", "x_label": "复购毛利", "y_label": "情绪共鸣", "x_low": "一次性硬件", "x_high": "模块化高频复购", "y_low": "纯工具属性", "y_high": "深度情感陪伴"},
                ],
                "players": [
                    {"id": "us", "name": "我方方案", "is_us": True, "tag": "轻量高频", "coords": {"ax1": [82, 86]}, "summary": "轻资产内容先行。", "weakness": "尚待首发验证。", "wedge": "高频内容自然流获客。", "anchor_id": "E1"},
                    {"id": "p2", "name": "传统竞品甲", "is_us": False, "tag": "重硬件", "coords": {"ax1": [35, 62]}, "summary": "依赖高价单机。", "weakness": "退货率偏高。", "anchor_id": "E2"},
                    {"id": "p3", "name": "传统竞品乙", "is_us": False, "tag": "纯静态公仔", "coords": {"ax1": [46, 52]}, "summary": "缺乏交互能力。", "weakness": "同质化严重。", "anchor_id": "E2"},
                ],
            },
            "diff_table": {
                "title": "Diff-Only 决胜差异表",
                "columns": ["对比维度", "我方方案", "传统竞品甲"],
                "rows": [
                    {"dimension": "现金底线", "is_decisive": True, "us": "分阶验证不压货", "competitors": ["重资产开模押注"], "insight": "抗风险能力高出一个量级", "anchor_id": "E1"},
                    {"dimension": "标准包装", "is_decisive": False, "us": "通用彩盒", "competitors": ["通用彩盒"], "insight": "非决胜同质项", "anchor_id": "E2"},
                ],
            },
        },
        "feasibility": {
            "kill_funnel": {
                "title": "生死合规一票否决漏斗",
                "description": "红灯未解前严禁越界。",
                "gates": [
                    {"id": "g1", "order": 1, "name": "数据安全红线闸门", "status": "blocked", "fatality": "fatal", "reality": "敏感业务参数严禁直连外部公有模型。", "workaround": "采用红蓝双区物理隔离。", "anchor_id": "E2"},
                    {"id": "g2", "order": 2, "name": "商业回款闸门", "status": "conditional", "fatality": "high", "reality": "一期须收齐现金款。", "workaround": "首付60%到账后启动开发。", "anchor_id": "E1"},
                ],
            },
            "quiz_gate": {
                "title": "3 问防坑盲区反测卡",
                "description": "检验底线认知。",
                "questions": [
                    {"id": "q1", "q": "能否以口头远期期权抵扣一期开发款？", "options": ["可以", "严禁"], "answer_index": 1, "explanation_if_wrong": "首期必须按工作量执行现金结算。", "anchor_id": "E1", "roles": ["owner"]},
                ],
            },
        },
        "pitch_budget": {
            "dupont_sandbox": {
                "title": "杜邦利润树与龙卷风敏感度沙盘",
                "description": "拖动参数实时重算利润与敏感度。",
                "primary_metric_id": "profit",
                "driver_tree": {
                    "root_label": "项目净毛利",
                    "formula_display": "净毛利 = 签约额 - (人天 × 日成本)",
                    "branches": [
                        {"label": "直接成本", "metric_id": "cost", "desc": "人天与日成本驱动"},
                        {"label": "预计毛利", "metric_id": "profit", "desc": "核心现金收益"},
                        {"label": "毛利率", "metric_id": "margin", "desc": "抗返工安全垫"},
                    ],
                },
                "inputs": [
                    {"id": "quote", "label": "签约单价", "unit": "万元", "min": 4.0, "max": 10.0, "step": 0.2, "default": 6.0},
                    {"id": "days", "label": "有效人天", "unit": "人天", "min": 15, "max": 45, "step": 1, "default": 28},
                    {"id": "rate", "label": "日均成本", "unit": "元/天", "min": 800, "max": 1600, "step": 100, "default": 1000},
                ],
                "metrics": [
                    {"id": "cost", "label": "直接成本", "unit": "万元", "formula": "round((days * rate) / 10000, 2)", "format": "currency"},
                    {"id": "profit", "label": "预计毛利", "unit": "万元", "formula": "round(quote - cost, 2)", "format": "currency", "highlight": True},
                    {"id": "margin", "label": "毛利率", "unit": "%", "formula": "round((profit / max(quote, 0.1)) * 100, 1)", "format": "percent"},
                ],
                "verdict_rules": [
                    {"status": "stop", "label": "亏损红灯", "condition": "profit <= 0", "message": "严禁接单。"},
                    {"status": "go", "label": "安全可签", "condition": "true", "message": "现金缓冲充足。"},
                ],
                "role_notes": {"owner": "关注毛利安全垫。", "exec": "关注人天弹性。"},
            },
            "stage_gates": [
                {"id": "sg1", "stage": "Gate 1 · 前置核查", "cash_cap": "¥0", "cumulative_cap": "¥0", "unlock_condition": "完成六项核查", "stop_loss_rule": "不达标不签约", "status": "active", "anchor_id": "E1"},
                {"id": "sg2", "stage": "Gate 2 · 首付启动", "cash_cap": "首付60%", "cumulative_cap": "范围锁死", "unlock_condition": "首付款到账", "stop_loss_rule": "绝不垫资", "status": "locked", "anchor_id": "E2"},
            ],
        },
        "tradeoff_decision": {
            "pareto_arena": {
                "title": "动态权重帕累托权衡台",
                "description": "拉动权重滑块实时赛马。",
                "criteria": [
                    {"id": "cash", "label": "现金安全", "default_weight": 9, "desc": "零垫资优先"},
                    {"id": "speed", "label": "交付速度", "default_weight": 7, "desc": "快速上线"},
                    {"id": "sec", "label": "合规隔离", "default_weight": 8, "desc": "零违规风险"},
                ],
                "options": [
                    {"id": "opt1", "name": "方案A · 标准轻工作台", "tagline": "稳健盈利", "scores": {"cash": 9, "speed": 8, "sec": 9}, "pros": "现金回流快", "cons": "需客户配合核对", "anchor_id": "E1"},
                    {"id": "opt2", "name": "方案B · 重型驻场定制", "tagline": "周期冗长", "scores": {"cash": 4, "speed": 5, "sec": 9}, "pros": "定制深", "cons": "返工风险极大", "anchor_id": "E2"},
                ],
            }
        },
        "progress_pulse": {
            "delta_board": {
                "title": "异常差分雷达",
                "description": "绿灯静音折叠，直击阻塞。",
                "green_items": [{"id": "gr1", "label": "范围清单确认", "note": "已书面签字对齐"}],
                "deltas": [{"id": "dl1", "metric": "安全报价下限", "before": "4.8万", "after": "5.6万", "impact": "防范20%返工亏本"}],
                "blockers": [{"id": "bl1", "title": "甲方服务器采购排期", "severity": "critical", "owner": "交付负责人", "deviation": "预计延迟10天", "decision_needed": "改红蓝两步分段验收", "anchor_id": "E2"}],
            }
        },
        "meeting_debrief": {
            "subtext_decoder": {
                "title": "会谈表面原话 vs 潜台词真意破译矩阵",
                "description": "过滤客套与 ASR 误听，直击真实商业顾虑。",
                "asr_errata": [{"asr_wrong": "黑产", "actual_term": "配台", "impact": "手术器械术前备货配台，非灰色产业"}],
                "items": [
                    {"id": "sd1", "speaker_tag": "终端业务负责人", "surface_quote": "每次跟台背二十套工具箱物流成本吃不消。", "subtext": "集采后盲配压资金，急需术前缩包防漏核对。", "signal": "opportunity", "counter_play": "切入术前清单核对与新人速查助手。", "anchor_id": "E1"},
                    {"id": "sd2", "speaker_tag": "渠道合作顾问", "surface_quote": "先看能否节后再约终端二访。", "subtext": "终端排期与预算主体尚未敲定，忌提前重投入。", "signal": "trap", "counter_play": "保持零工时封存，待二访排期明确再唤醒。", "anchor_id": "E2", "internal_only": True},
                ],
            },
            "consensus_boundary": {
                "title": "已锁死硬共识 vs 悬而未决灰区",
                "locked_consensus": [{"id": "lc1", "title": "演示严禁触碰真实患者数据", "detail": "统一使用公开说明书与虚构示范品牌构建。", "anchor_id": "E1"}],
                "open_gray_zones": [
                    {"id": "gz1", "title": "终端试点科室与排期未定", "risk_note": "待节后确认二访名单。", "severity": "warn", "anchor_id": "E2"},
                    {"id": "gz2", "title": "内部保留核算空间未对外亮底", "risk_note": "摸清采购主体后再报正式商务包。", "severity": "critical", "anchor_id": "E2", "internal_only": True},
                ],
            },
            "ball_in_court": {
                "title": "下一步球权归属与重启触发器",
                "current_holder": "partner",
                "status_banner": "项目已封存归档，当前球权在渠道合作方（待反馈二访排期）",
                "moves": [
                    {"id": "mv1", "holder": "partner", "owner_label": "渠道合作顾问", "action": "同步终端客户二访时间窗与决策人名单。", "unlock_trigger": "终端确认日程", "window": "节后首周", "anchor_id": "E1"},
                    {"id": "mv2", "holder": "us", "owner_label": "我方架构团队", "action": "未拿到明确排期前保持零研发工时封存。", "unlock_trigger": "二访排期与付费试点意向确认", "window": "确认后48小时", "anchor_id": "E2", "internal_only": True},
                ],
            },
        },
    }

    return {
        "schema_version": schema_version,
        "meta": {
            "title": f"Brief IR v{schema_version} 标准测试简报（{archetype}）",
            "subtitle": "验证 8 母型画布、Cowan 4±1 导图、三挡脑力变速与物理级脱敏导出",
            "kind": "knowledge" if archetype == "domain_onboarding" else "decision",
            "archetype": archetype,
            "schema_hook": "就像盖房前先签工程款托管协议：没验明地基不打款。",
            "source_words": 20000,
            "generated_at": "2026-12-31",
            "roles": [
                {"id": "owner", "label": "一号位决策者", "focus": "守住现金流与风险底线"},
                {"id": "exec", "label": "交付负责人", "focus": "守住范围边界与工期"},
            ],
            "source_files": ["corpus/mock_research_report.md"],
        },
        "glossary": [
            {"term": "物理隔离", "plain_explain": "核心敏感数据绝不直连外部公有大模型", "why_it_matters": "避免触碰政企与医疗数据合规红线"},
            {"term": "空口股份", "plain_explain": "未落入正式协议的口头远期分红承诺", "why_it_matters": "绝不能抵扣首期真金白银的交付款"},
            {"term": "前置核查", "plain_explain": "开工前先查清签约主体、预算与数据格式", "why_it_matters": "防止干到一半因流程卡死验收回款"},
        ],
        "l0_pulse": {
            "verdict": "主推标准化轻量现金版，严禁以口头远期期权抵扣首期开发款。",
            "delta": "经返工弹性压测，低报价下限存在倒贴风险，签约门槛须上调至安全线。",
            "actions": [
                {"id": "a1", "text": "锁定书面范围清单并要求首付 60% 现金启动。", "urgency": "high", "roles": ["owner"]},
                {"id": "a2", "text": "进场前完成前置核查并落实红蓝双区物理隔离。", "urgency": "medium", "roles": ["exec"]},
            ],
        },
        "primary_canvas": canvas_by_arch[archetype],
        "mindmap": {
            "title": "4-组块多维思维导图",
            "lenses": [
                {
                    "id": "biz",
                    "label": "按商业回款解构",
                    "focus": "先看现金如何稳健回流",
                    "root": {
                        "id": "r1",
                        "label": "稳健现金交付闭环",
                        "children": [
                            {
                                "id": "b1",
                                "label": "收款底线",
                                "scent": "首付60%",
                                "tier": "firsthand_green",
                                "polarity": "+",
                                "children": [
                                    {"id": "b1_1", "label": "严禁空口期权抵款", "scent": "硬红线", "tier": "firsthand_green", "polarity": "+", "anchor_id": "E1"},
                                    {"id": "b1_2", "label": "口头资金池待核实", "scent": "高危假设", "tier": "assumption_red", "polarity": "⚡", "anchor_id": "E2"},
                                ],
                            },
                            {
                                "id": "b2",
                                "label": "数据隔离边界",
                                "scent": "物理断网",
                                "tier": "firsthand_green",
                                "polarity": "-",
                                "children": [
                                    {"id": "b2_1", "label": "严禁敏感参数外传", "scent": "一票否决", "tier": "firsthand_green", "polarity": "-", "anchor_id": "E2"},
                                ],
                            },
                        ],
                    },
                },
                {
                    "id": "risk",
                    "label": "按风控阻力解构",
                    "focus": "先看哪里最易翻车",
                    "root": {
                        "id": "r2",
                        "label": "核心翻车点拆雷",
                        "children": [
                            {"id": "k1", "label": "返工吞噬毛利", "scent": "20%返工", "tier": "assumption_red", "polarity": "-", "anchor_id": "E1"},
                            {"id": "k2", "label": "硬件采购拖期", "scent": "两步验收", "tier": "external_amber", "polarity": "⚡", "anchor_id": "E2"},
                        ],
                    },
                },
            ],
        },
        "director_walkthrough": {
            "title": "总监 4 幕静音分屏聚光灯汇报",
            "presenter_name": "商业战略顾问",
            "presenter_role": "联合红队风控官审校",
            "beats": [
                {"id": "bt1", "order": 1, "beat_type": "hook", "label": "定锚亮底牌", "slide_headline": "首期现金结算，拒绝口头期权抵债", "focal_kpi": "首付60%", "focal_caption": "安全启动硬下限", "executive_note": "一期样板必须全额现金结算，任何口头远期分红都不抵扣开发费。", "target_view": "l0", "turn_ids": ["t1"], "anchor_id": "E1"},
                {"id": "bt2", "order": 2, "beat_type": "board", "label": "锁死胜负手", "slide_headline": "返工弹性决定项目盈亏生死线", "focal_kpi": "20%返工", "focal_caption": "极端压测阈值", "executive_note": "需求变更一旦带来两成返工就会击穿低价单，必须用书面范围清单锁死。", "target_view": "canvas", "turn_ids": ["t2"], "anchor_id": "E1"},
                {"id": "bt3", "order": 3, "beat_type": "risk", "label": "主动掀底牌", "slide_headline": "物理隔离与两步分段验收兜底", "focal_kpi": "0数据外泄", "focal_caption": "红蓝双区闸门", "executive_note": "硬件由甲方直采并拆为红蓝两段验收，防止采购拖期卡死尾款。", "target_view": "l2", "turn_ids": ["t3"], "anchor_id": "E2"},
                {"id": "bt4", "order": 4, "beat_type": "decision", "label": "递交拍板卡", "slide_headline": "两条硬规守死现金与数据合规", "focal_kpi": "2项拍板", "focal_caption": "勾选即出脱敏提案", "executive_note": "拍板守住两条线：首付六成到账才进场，前置核查完结前只发条件报价。", "target_view": "l0", "turn_ids": ["t4"], "anchor_id": "E2"},
            ],
        },
        "l2_critic_and_claims": {
            "claims": [
                {"id": "c1", "tier": "firsthand_green", "statement": "首期样板须按书面范围清单执行现金结算。", "anchor_id": "E1", "challenge": "需核实客户付款审批周期。", "roles": ["owner"]},
                {"id": "c2", "tier": "assumption_red", "statement": "甲方预收资金充裕系会后口头估算。", "anchor_id": "E2", "challenge": "未见正式账单前严禁垫资。", "roles": ["owner", "exec"]},
            ],
            "objections": [
                {"id": "o1", "title": "低报价叠加需求蔓延导致直接亏损", "severity": "critical", "detail": "范围失控将迅速吞噬毛利。", "mitigation": "锁死书面范围清单并执行变更单计费。", "roles": ["owner"]},
                {"id": "o2", "title": "甲方硬件采购拖期卡死整体验收", "severity": "high", "detail": "内部采购流程常超两周。", "mitigation": "红蓝两步分段独立验收。", "roles": ["exec"]},
            ],
            "slop_cut_words": 8500,
            "slop_cut_notes": ["剔除开场寒暄与重复背景套话"],
        },
        "l3_evidence_index": [
            {"id": "E1", "title": "现金结算与范围清单条款", "file": "corpus/mock_research_report.md", "location": "L10–L18", "excerpt": "首期样板工作台须按书面范围清单收齐现金款，不以远期期权抵扣。", "note": "锁定现金底线。"},
            {"id": "E2", "title": "数据物理隔离与两步验收记录", "file": "corpus/mock_research_report.md", "location": "L42–L52", "excerpt": "核心敏感参数严禁外传；硬件直采并执行红蓝两步分段验收。", "note": "锁定合规边界。"},
        ],
        "audio_brief": make_valid_audio_brief(),
    }


class OpenSourceCompilerTestCase(unittest.TestCase):
    def test_all_eight_archetypes_compile_and_pass_strict_linter(self) -> None:
        self.assertEqual(len(cb.ALLOWED_ARCHETYPES), 8)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            for arch in sorted(cb.ALLOWED_ARCHETYPES):
                ir = make_valid_v1_ir(arch, schema_version="1.6")
                in_p = tmp_dir / f"{arch}.ir.json"
                out_p = tmp_dir / f"{arch}.html"
                in_p.write_text(json.dumps(ir, ensure_ascii=False), encoding="utf-8")

                rc = cb.main(["--input", str(in_p), "--output", str(out_p), "--strict"])
                self.assertEqual(rc, 0, f"Archetype {arch} failed strict compilation")
                html_txt = out_p.read_text(encoding="utf-8")
                self.assertIn("<!DOCTYPE html>", html_txt)
                self.assertIn('id="gear-switcher"', html_txt)
                self.assertIn('id="director-stage"', html_txt)
                self.assertNotIn("https://cdn.", html_txt)
                self.assertNotIn("new Function(", html_txt)
                self.assertNotRegex(html_txt, r"\beval\s*\(")

    def test_cognitive_budget_cowan_mayer_grounding_and_ast_security_gates(self) -> None:
        # 1) Verdict > 60 chars blocked
        ir_v = make_valid_v1_ir("pitch_budget")
        ir_v["l0_pulse"]["verdict"] = "超" * 61
        self.assertTrue(any(e.code == "LINT_BUDGET_VERDICT" for e in cb.validate_and_lint(ir_v, strict=True).errors))

        # 2) Cowan > 4 direct children blocked
        ir_c = make_valid_v1_ir("pitch_budget")
        ir_c["mindmap"]["lenses"][0]["root"]["children"] = [
            {"id": f"n{i}", "label": f"分支{i}", "anchor_id": "E1"} for i in range(5)
        ]
        self.assertTrue(any(e.code == "LINT_COWAN_CHUNK" for e in cb.validate_and_lint(ir_c, strict=True).errors))

        # 3) Missing grounding anchor blocked
        ir_g = make_valid_v1_ir("feasibility")
        ir_g["l2_critic_and_claims"]["claims"][0]["anchor_id"] = "GHOST_999"
        self.assertTrue(any(e.code == "LINT_GROUNDING_MISSING" for e in cb.validate_and_lint(ir_g, strict=True).errors))

        # 4) Unsafe formula AST blocked
        for bad_expr in ("__import__('os').system('id')", "eval('1+1')", "quote.__class__", "quote ** 99"):
            ir_f = make_valid_v1_ir("pitch_budget")
            ir_f["primary_canvas"]["dupont_sandbox"]["metrics"][0]["formula"] = bad_expr
            self.assertTrue(any(e.code == "LINT_FORMULA_UNSAFE" for e in cb.validate_and_lint(ir_f, strict=True).errors))

        # 5) Split-brain demo_overrides KPI mismatch blocked
        ir_m = make_valid_v1_ir("pitch_budget")
        ir_m["director_walkthrough"]["beats"][1]["demo_overrides"] = {"quote": 5.0, "days": 30, "rate": 1000}
        ir_m["director_walkthrough"]["beats"][1]["focal_metric_id"] = "profit"
        ir_m["director_walkthrough"]["beats"][1]["focal_kpi"] = "+¥9.99万"
        self.assertTrue(any(e.code == "LINT_DEMO_KPI_MISMATCH" for e in cb.validate_and_lint(ir_m, strict=True).errors))

    def test_physical_sanitized_external_html_zero_secret_leakage(self) -> None:
        ir = make_valid_v1_ir("meeting_debrief", schema_version="1.6")
        secret_obj = "INTERNAL_REDTEAM_VULN_8801"
        secret_red = "UNVERIFIED_ASSUMPTION_8802"
        secret_sub = "INTERNAL_ONLY_SUBTEXT_8803"
        secret_audio = "INTERNAL_DEBATE_AUDIO_8804"

        ir["l2_critic_and_claims"]["objections"][0]["title"] = secret_obj
        ir["l2_critic_and_claims"]["claims"][1]["tier"] = "assumption_red"
        ir["l2_critic_and_claims"]["claims"][1]["statement"] = secret_red
        ir["primary_canvas"]["subtext_decoder"]["items"][1]["subtext"] = secret_sub
        ir["audio_brief"]["turns"][0]["text"] += secret_audio

        rep = cb.validate_and_lint(ir, strict=True)
        self.assertTrue(rep.ok)

        clean_ir, clean_stats = vt.sanitize_ir_for_external(ir, rep.stats)
        self.assertEqual(clean_ir["meta"]["source_files"], [])
        rep_clean = cb.validate_and_lint(clean_ir, strict=True)
        self.assertTrue(rep_clean.ok, f"Sanitized external IR must remain valid: {rep_clean.errors}")

        clean_html = vt.render_v1_html(clean_ir, clean_stats, audio_data_uri=None, audio_manifest=None)
        for forbidden in (secret_obj, secret_red, secret_sub, secret_audio, "./index.html", "data:audio/mpeg;base64,"):
            self.assertEqual(clean_html.count(forbidden), 0, f"Clean Edition leaked {forbidden!r}")

    def test_scaffold_ir_and_audio_dry_run_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            docs = tmp_dir / "notes"
            docs.mkdir()
            (docs / "interview.md").write_text(
                "# 客户访谈飞书妙记与 ASR 逐字稿\n"
                "说话人 1：术前配台经常带二十个工具箱，00后新人记不住规格。\n"
                "会后潜台词复盘：二访排期未定，当前球权在合作方侧。\n",
                encoding="utf-8",
            )
            draft_p = tmp_dir / "draft.ir.json"
            self.assertEqual(scf.main(["--docs-dir", str(docs), "--output", str(draft_p), "--title", "访谈解码测试"]), 0)
            draft = json.loads(draft_p.read_text(encoding="utf-8"))
            self.assertEqual(draft["meta"]["archetype"], "meeting_debrief")
            self.assertTrue(cb.validate_and_lint(draft, strict=True).ok)

            mp3_p = tmp_dir / "dry.mp3"
            mf_p = tmp_dir / "dry_manifest.json"
            self.assertEqual(
                ca.main(["--input", str(draft_p), "--output-mp3", str(mp3_p), "--output-manifest", str(mf_p), "--provider", "dry-run"]),
                0,
            )
            mf = json.loads(mf_p.read_text(encoding="utf-8"))
            self.assertEqual(len(mf["beats_timeline"]), 4)

    def test_public_examples_cover_all_8_archetypes_with_s_grade_and_zero_dead_links(self) -> None:
        ex_dir = ROOT_DIR / "examples"
        ir_files = sorted(ex_dir.glob("*.ir.json"))
        self.assertEqual(len(ir_files), 8, f"examples/ must contain 8 archetype showcase IRs, found {len(ir_files)}")

        covered: set[str] = set()
        for ir_p in ir_files:
            data = json.loads(ir_p.read_text(encoding="utf-8"))
            rep = cb.validate_and_lint(data, strict=True)
            self.assertTrue(rep.ok, f"{ir_p.name} failed strict lint: {rep.errors}")
            self.assertEqual(len(rep.warnings), 0, f"{ir_p.name} had warnings: {rep.warnings}")
            score = rep.stats["cognitive_profiler"]["total_score"]
            self.assertGreaterEqual(score, 94, f"{ir_p.name} score {score} < 94")
            covered.add(data["meta"]["archetype"])

            html_p = ex_dir / f"{ir_p.name[:-len('.ir.json')]}.html"
            self.assertTrue(html_p.exists(), f"Missing compiled HTML for {ir_p.name}")

        self.assertEqual(covered, cb.ALLOWED_ARCHETYPES)

        for app_page in ("index.html", "playground.html", "benchmark_10x.html", "promo.html"):
            self.assertTrue((ex_dir / app_page).exists(), f"Missing {app_page} in examples/")

        # Static 0-dead-link verification across all 12 HTML files in examples/
        html_files = sorted(ex_dir.glob("*.html"))
        self.assertEqual(len(html_files), 12)
        rel_link_re = re.compile(r'(?:href|src)="(\.\.?/[^"#?]+)')
        for hp in html_files:
            txt = hp.read_text(encoding="utf-8")
            self.assertNotIn("https://cdn.", txt)
            self.assertNotRegex(txt, r"\beval\s*\(")
            for rel in rel_link_re.findall(txt):
                if "${" in rel:
                    continue
                target = (ex_dir / rel).resolve()
                self.assertTrue(target.exists(), f"Broken relative link in {hp.name}: {rel} -> {target}")

    def test_hub_synergy_and_playground_compilers_on_examples(self) -> None:
        ex_dir = ROOT_DIR / "examples"
        entries = ch.collect_brief_entries(ex_dir)
        self.assertEqual(len(entries), 8)
        hub_html = ch.build_hub_html(entries)
        self.assertIn('id="synergy-constellation-svg"', hub_html)
        self.assertIn("./promo.html?lang=zh", hub_html)
        self.assertIn("./playground.html", hub_html)
        self.assertIn("./benchmark_10x.html", hub_html)

        with tempfile.TemporaryDirectory() as tmp:
            pg_out = Path(tmp) / "playground.html"
            self.assertEqual(cpg.main(["--input-dir", str(ex_dir), "--output", str(pg_out)]), 0)
            pg_txt = pg_out.read_text(encoding="utf-8")
            for arch in cb.ALLOWED_ARCHETYPES:
                self.assertIn(f'"archetype":"{arch}"', pg_txt)


if __name__ == "__main__":
    unittest.main()
