#!/usr/bin/env python3
"""
Brief IR v1.3（100% 兼容 v1.2 / v1.0 / v0.2 / v0.1）校验器、6 维认知负荷体检仪与离线活体 HTML 编译器。

纯 Python 3 标准库实现，零外部依赖，零不安全 eval()。
用法示例：
  python3 compiler/compile_brief.py --input outputs/v1/demo.ir.json --output outputs/v1/demo.html --strict
  python3 compiler/compile_brief.py --input outputs/v1/demo.ir.json --output outputs/v1/demo.html \
    --audio-mp3 outputs/v1/demo.mp3 --audio-manifest outputs/v1/demo_manifest.json --strict
  python3 compiler/compile_brief.py --input outputs/v1/demo.ir.json --lint-only --strict
"""

from __future__ import annotations

import argparse
import ast
import base64
import html
import json
import math
import operator
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# ============================
# 常量与 Cognitive Budget 门禁阈值
# ============================

SUPPORTED_SCHEMA_VERSIONS = {"0.1", "0.2", "1.0", "1.2", "1.3", "1.4", "1.5", "1.5.1", "1.6"}

MAX_VERDICT_CHARS = 60
MAX_DELTA_CHARS = 80
MAX_L0_ACTIONS = 3
MIN_RED_TEAM_OBJECTIONS = 2
MAX_SOCRATIC_ANSWER_CHARS = 60

MIN_AUDIO_WORDS = 450
MAX_AUDIO_WORDS = 1200
MIN_AUDIO_SPEAKERS = 2
MIN_AUDIO_CHALLENGER_RATIO = 0.25

# v1.0 / v1.2 认知负荷门禁常量
MAX_SCHEMA_HOOK_CHARS = 45
MIN_GLOSSARY_TERMS = 3
MAX_COWAN_CHILDREN = 4
MIN_MINDMAP_LENSES = 2
MIN_DIRECTOR_BEATS = 4
MAX_DIRECTOR_BEATS = 5
MAX_MAYER_STAGE_CHARS = 65
MAX_MAYER_HEADLINE_CHARS = 45
MAX_MAYER_OVERLAP_RATIO = 0.72
MAX_EXECUTIVE_NOTE_CHARS = 120

ALLOWED_ARCHETYPES = {
    "domain_onboarding",
    "landscape",
    "competitive",
    "feasibility",
    "pitch_budget",
    "tradeoff_decision",
    "progress_pulse",
    "meeting_debrief",
}
ALLOWED_SUBTEXT_SIGNALS = {"opportunity", "objection", "trap"}
ALLOWED_BALL_HOLDERS = {"us", "partner", "client"}
ALLOWED_SLICE_KINDS = {"cost", "fee", "tax", "risk", "profit"}
ALLOWED_BEAT_TYPES = {"hook", "board", "risk", "decision"}
ALLOWED_BEAT_VIEWS = {"spotlight", "canvas", "mindmap", "l2", "l0"}
ALLOWED_POLARITY = {"+", "-", "⚡", "·"}
ALLOWED_FUNNEL_STATUS = {"blocked", "conditional", "pass"}
ALLOWED_FUNNEL_FATALITY = {"fatal", "high", "medium"}
ALLOWED_SG_STATUS = {"active", "locked", "done"}
ALLOWED_BLOCKER_SEV = {"critical", "warn"}

ALLOWED_KINDS = {"decision", "knowledge"}
ALLOWED_URGENCY = {"high", "medium", "low"}
ALLOWED_RISK_LEVELS = {"low", "medium", "high", "critical"}
ALLOWED_TIERS = {"firsthand_green", "external_amber", "assumption_red"}
ALLOWED_SEVERITY = {"critical", "high"}
ALLOWED_METRIC_FORMATS = {"currency", "percent", "number", "integer"}
ALLOWED_VERDICT_STATUS = {"go", "warn", "stop"}
ALLOWED_LINKED_LAYERS = {"l0", "l1", "l2", "l3"}

SAFE_FUNCTIONS = {
    "min": min,
    "max": max,
    "round": round,
    "abs": abs,
}

ARITH_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}

ARITH_UNARYOPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

COMPARE_OPS = {
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
}

IDENT_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
ROLE_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{1,31}$")


@dataclass
class LintIssue:
    code: str
    severity: str  # "error" | "warning"
    path: str
    message: str


@dataclass
class LintReport:
    issues: list[LintIssue] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)

    @property
    def errors(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def add_error(self, code: str, path: str, message: str) -> None:
        self.issues.append(LintIssue(code=code, severity="error", path=path, message=message))

    def add_warning(self, code: str, path: str, message: str) -> None:
        self.issues.append(LintIssue(code=code, severity="warning", path=path, message=message))


def count_non_ws(text: str) -> int:
    """去除所有空白字符后的精确字符数。"""
    return len(re.sub(r"\s+", "", text or ""))


# ============================
# 安全 AST 表达式校验与求值器（严禁 eval）
# ============================


class FormulaError(ValueError):
    """沙盘公式或条件表达式非法时抛出。"""


def _eval_ast_node(
    node: ast.AST,
    env: dict[str, float],
    allow_bool_ops: bool = False,
) -> float | bool:
    if isinstance(node, ast.Expression):
        return _eval_ast_node(node.body, env, allow_bool_ops=allow_bool_ops)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool):
            if allow_bool_ops:
                return node.value
            raise FormulaError("算术公式不允许布尔字面量")
        if isinstance(node.value, (int, float)):
            if not math.isfinite(node.value):
                raise FormulaError("公式包含非有限数值")
            return float(node.value)
        raise FormulaError(f"不允许的常量类型: {type(node.value).__name__}")

    if isinstance(node, ast.Name):
        if node.id in env:
            return float(env[node.id])
        if allow_bool_ops and node.id.lower() in {"true", "false"}:
            return node.id.lower() == "true"
        raise FormulaError(f"引用了未定义或越权变量: {node.id}")

    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.Not):
            if not allow_bool_ops:
                raise FormulaError("算术公式不允许逻辑非运算符 not")
            return not bool(_eval_ast_node(node.operand, env, allow_bool_ops=True))
        op_fn = ARITH_UNARYOPS.get(type(node.op))
        if op_fn is None:
            raise FormulaError(f"不允许的一元运算符: {type(node.op).__name__}")
        val = _eval_ast_node(node.operand, env, allow_bool_ops=False)
        return float(op_fn(float(val)))

    if isinstance(node, ast.BinOp):
        op_fn = ARITH_BINOPS.get(type(node.op))
        if op_fn is None:
            raise FormulaError(f"不允许的二元运算符: {type(node.op).__name__}")
        left = float(_eval_ast_node(node.left, env, allow_bool_ops=False))
        right = float(_eval_ast_node(node.right, env, allow_bool_ops=False))
        if isinstance(node.op, ast.Div):
            if right == 0:
                return 0.0
        result = float(op_fn(left, right))
        if not math.isfinite(result):
            raise FormulaError("公式计算结果溢出或为 NaN")
        return result

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise FormulaError("禁止属性调用或嵌套函数调用，仅允许白名单函数")
        fn_name = node.func.id
        if fn_name not in SAFE_FUNCTIONS:
            raise FormulaError(f"函数 {fn_name} 不在白名单 {sorted(SAFE_FUNCTIONS)} 中")
        if node.keywords:
            raise FormulaError("白名单函数不允许关键字参数")
        if not node.args:
            raise FormulaError(f"函数 {fn_name} 至少需要 1 个参数")
        args = [float(_eval_ast_node(arg, env, allow_bool_ops=False)) for arg in node.args]
        if fn_name == "round":
            if len(args) == 1:
                return float(round(args[0]))
            if len(args) == 2:
                return float(round(args[0], int(args[1])))
            raise FormulaError("round 最多接受 2 个参数")
        if fn_name == "abs":
            if len(args) != 1:
                raise FormulaError("abs 仅接受 1 个参数")
            return float(abs(args[0]))
        if fn_name in {"min", "max"}:
            if len(args) < 2:
                raise FormulaError(f"{fn_name} 至少需要 2 个参数")
            return float(SAFE_FUNCTIONS[fn_name](*args))
        raise FormulaError(f"未知函数: {fn_name}")

    if allow_bool_ops and isinstance(node, ast.Compare):
        left_val = _eval_ast_node(node.left, env, allow_bool_ops=False)
        for op, comparator in zip(node.ops, node.comparators):
            op_fn = COMPARE_OPS.get(type(op))
            if op_fn is None:
                raise FormulaError(f"不允许的比较运算符: {type(op).__name__}")
            right_val = _eval_ast_node(comparator, env, allow_bool_ops=False)
            if not op_fn(float(left_val), float(right_val)):
                return False
            left_val = right_val
        return True

    if allow_bool_ops and isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            return all(bool(_eval_ast_node(v, env, allow_bool_ops=True)) for v in node.values)
        if isinstance(node.op, ast.Or):
            return any(bool(_eval_ast_node(v, env, allow_bool_ops=True)) for v in node.values)
        raise FormulaError(f"不允许的布尔运算符: {type(node.op).__name__}")

    raise FormulaError(f"不允许的语法节点: {type(node).__name__}")


def validate_and_eval_formula(
    expr: str,
    env: dict[str, float],
    allow_bool_ops: bool = False,
) -> float | bool:
    """用白名单 AST 解析并求值，严禁 eval()。"""
    if not isinstance(expr, str) or not expr.strip():
        raise FormulaError("表达式不能为空")
    if "__" in expr:
        raise FormulaError("表达式包含非法双下划线片段")
    normalized = expr.strip()
    if allow_bool_ops:
        # 兼容 JSON 中常见的 true / false 小写布尔字面量
        normalized = re.sub(r"\btrue\b", "True", normalized)
        normalized = re.sub(r"\bfalse\b", "False", normalized)
    try:
        tree = ast.parse(normalized, mode="eval")
    except SyntaxError as exc:
        raise FormulaError(f"语法错误: {exc.msg}") from exc
    return _eval_ast_node(tree, env, allow_bool_ops=allow_bool_ops)


# ============================
# Brief IR 结构校验 + 3 条 Cognitive Budget Linter 门禁
# ============================


def _is_non_empty_str(val: Any) -> bool:
    return isinstance(val, str) and len(val.strip()) > 0


def validate_and_lint(ir: Any, strict: bool = False) -> LintReport:
    report = LintReport()

    if not isinstance(ir, dict):
        report.add_error("SCHEMA_ROOT", "$", "Brief IR 根节点必须是 JSON 对象")
        return report

    schema_ver = ir.get("schema_version")
    is_v1 = schema_ver in {"1.0", "1.2", "1.3", "1.4", "1.5", "1.5.1", "1.6"}
    is_external_clean = bool(isinstance(ir.get("meta"), dict) and ir["meta"].get("external_clean_edition") is True)
    if schema_ver not in SUPPORTED_SCHEMA_VERSIONS:
        report.add_error(
            "SCHEMA_VERSION",
            "$.schema_version",
            f"schema_version 必须是 {sorted(SUPPORTED_SCHEMA_VERSIONS)} 之一",
        )

    required_top = [
        "meta",
        "l0_pulse",
        "l2_critic_and_claims",
        "l3_evidence_index",
    ]
    if is_v1:
        required_top.extend(["glossary", "primary_canvas", "mindmap", "director_walkthrough"])
    else:
        required_top.append("l1_mental_model")
    for key in required_top:
        if key not in ir:
            report.add_error("SCHEMA_REQUIRED", f"$.{key}", f"缺少顶层必填区块: {key}")

    # 1. meta 校验
    meta = ir.get("meta")
    role_ids: set[str] = set()
    source_words = 0
    if isinstance(meta, dict):
        for field_name in ("title", "subtitle", "generated_at"):
            if not _is_non_empty_str(meta.get(field_name)):
                report.add_error("SCHEMA_META", f"$.meta.{field_name}", f"meta.{field_name} 必须为非空字符串")
        kind = meta.get("kind")
        if kind not in ALLOWED_KINDS:
            report.add_error("SCHEMA_META", "$.meta.kind", f"meta.kind 必须是 {sorted(ALLOWED_KINDS)} 之一")
        sw = meta.get("source_words")
        if not isinstance(sw, int) or isinstance(sw, bool) or sw < 1:
            report.add_error("SCHEMA_META", "$.meta.source_words", "meta.source_words 必须是大于 0 的整数")
        else:
            source_words = sw

        src_files = meta.get("source_files")
        if is_external_clean:
            if not isinstance(src_files, list) or not all(_is_non_empty_str(x) for x in src_files):
                report.add_error("SCHEMA_META", "$.meta.source_files", "Clean Edition 下 meta.source_files 必须是字符串数组（允许为空数组）")
        elif not isinstance(src_files, list) or not src_files or not all(_is_non_empty_str(x) for x in src_files):
            report.add_error("SCHEMA_META", "$.meta.source_files", "meta.source_files 必须是非空字符串数组")

        roles = meta.get("roles")
        if not isinstance(roles, list) or not roles:
            report.add_error("SCHEMA_META", "$.meta.roles", "meta.roles 必须至少包含 1 个角色")
        else:
            for idx, role in enumerate(roles):
                rpath = f"$.meta.roles[{idx}]"
                if not isinstance(role, dict):
                    report.add_error("SCHEMA_META", rpath, "角色项必须是对象")
                    continue
                rid = role.get("id")
                if not isinstance(rid, str) or not ROLE_ID_RE.match(rid):
                    report.add_error("SCHEMA_META", f"{rpath}.id", f"角色 id 非法: {rid!r}")
                elif rid in role_ids:
                    report.add_error("SCHEMA_META", f"{rpath}.id", f"角色 id 重复: {rid}")
                else:
                    role_ids.add(rid)
                if not _is_non_empty_str(role.get("label")):
                    report.add_error("SCHEMA_META", f"{rpath}.label", "角色 label 不能为空")
                if not _is_non_empty_str(role.get("focus")):
                    report.add_error("SCHEMA_META", f"{rpath}.focus", "角色 focus 不能为空")
        redact_map = meta.get("external_redact_map")
        if redact_map is not None:
            if not isinstance(redact_map, dict) or not all(
                isinstance(rk, str) and rk and isinstance(rv, str) for rk, rv in redact_map.items()
            ):
                report.add_error(
                    "SCHEMA_META",
                    "$.meta.external_redact_map",
                    "meta.external_redact_map 必须是非空字符串键到字符串值的映射对象",
                )
    else:
        report.add_error("SCHEMA_META", "$.meta", "meta 必须是对象")

    # 2. l3_evidence_index 校验（先收集锚点集合供 L1/L2 溯源校验）
    l3 = ir.get("l3_evidence_index")
    evidence_ids: set[str] = set()
    if not isinstance(l3, list) or not l3:
        report.add_error("SCHEMA_L3", "$.l3_evidence_index", "l3_evidence_index 必须至少包含 1 条底层证据")
    else:
        for idx, ev in enumerate(l3):
            epath = f"$.l3_evidence_index[{idx}]"
            if not isinstance(ev, dict):
                report.add_error("SCHEMA_L3", epath, "证据条目必须是对象")
                continue
            eid = ev.get("id")
            if not _is_non_empty_str(eid):
                report.add_error("SCHEMA_L3", f"{epath}.id", "证据 id 不能为空")
            elif eid in evidence_ids:
                report.add_error("SCHEMA_L3", f"{epath}.id", f"证据 id 重复: {eid}")
            else:
                evidence_ids.add(eid)
            for req in ("title", "file", "location", "excerpt", "note"):
                if not _is_non_empty_str(ev.get(req)):
                    report.add_error("SCHEMA_L3", f"{epath}.{req}", f"证据字段 {req} 不能为空")

    # 3. l0_pulse 校验 + 门禁 1（字数闸门）
    l0 = ir.get("l0_pulse")
    l0_words = 0
    if not isinstance(l0, dict):
        report.add_error("SCHEMA_L0", "$.l0_pulse", "l0_pulse 必须是对象")
    else:
        verdict = l0.get("verdict")
        delta = l0.get("delta")
        actions = l0.get("actions")

        if not _is_non_empty_str(verdict):
            report.add_error("SCHEMA_L0", "$.l0_pulse.verdict", "l0_pulse.verdict 不能为空")
        else:
            v_len = count_non_ws(verdict)
            l0_words += v_len
            if v_len > MAX_VERDICT_CHARS:
                report.add_error(
                    "LINT_BUDGET_VERDICT",
                    "$.l0_pulse.verdict",
                    f"字数闸门拦截：l0_pulse.verdict 去空白后为 {v_len} 字，超过硬上限 {MAX_VERDICT_CHARS} 字",
                )

        if not _is_non_empty_str(delta):
            report.add_error("SCHEMA_L0", "$.l0_pulse.delta", "l0_pulse.delta 不能为空")
        else:
            d_len = count_non_ws(delta)
            l0_words += d_len
            if d_len > MAX_DELTA_CHARS:
                report.add_error(
                    "LINT_BUDGET_DELTA",
                    "$.l0_pulse.delta",
                    f"字数闸门拦截：l0_pulse.delta 去空白后为 {d_len} 字，超过硬上限 {MAX_DELTA_CHARS} 字",
                )

        if not isinstance(actions, list) or not actions:
            report.add_error("SCHEMA_L0", "$.l0_pulse.actions", "l0_pulse.actions 必须是非空数组")
        else:
            if len(actions) > MAX_L0_ACTIONS:
                report.add_error(
                    "LINT_BUDGET_ACTIONS",
                    "$.l0_pulse.actions",
                    f"字数闸门拦截：l0_pulse.actions 共 {len(actions)} 条，超过硬上限 {MAX_L0_ACTIONS} 条",
                )
            for idx, act in enumerate(actions):
                apath = f"$.l0_pulse.actions[{idx}]"
                if not isinstance(act, dict):
                    report.add_error("SCHEMA_L0", apath, "action 项必须是对象")
                    continue
                if not _is_non_empty_str(act.get("id")):
                    report.add_error("SCHEMA_L0", f"{apath}.id", "action.id 不能为空")
                if not _is_non_empty_str(act.get("text")):
                    report.add_error("SCHEMA_L0", f"{apath}.text", "action.text 不能为空")
                else:
                    l0_words += count_non_ws(act["text"])
                if act.get("urgency") not in ALLOWED_URGENCY:
                    report.add_error("SCHEMA_L0", f"{apath}.urgency", f"urgency 必须是 {sorted(ALLOWED_URGENCY)} 之一")
                _check_roles_ref(act.get("roles"), role_ids, f"{apath}.roles", report)
                rtexts = act.get("role_texts")
                if rtexts is not None:
                    if not isinstance(rtexts, dict):
                        report.add_error("SCHEMA_L0", f"{apath}.role_texts", "role_texts 必须是对象")
                    else:
                        for rtk, rtv in rtexts.items():
                            if role_ids and rtk not in role_ids:
                                report.add_error("SCHEMA_L0", f"{apath}.role_texts.{rtk}", f"引用未定义角色: {rtk}")
                            if not _is_non_empty_str(rtv):
                                report.add_error("SCHEMA_L0", f"{apath}.role_texts.{rtk}", "role_texts 文案不能为空")

        role_verdicts = l0.get("role_verdicts")
        if role_verdicts is not None:
            if not isinstance(role_verdicts, dict):
                report.add_error("SCHEMA_L0", "$.l0_pulse.role_verdicts", "role_verdicts 必须是对象")
            else:
                for rid, rv in role_verdicts.items():
                    rv_path = f"$.l0_pulse.role_verdicts.{rid}"
                    if role_ids and rid not in role_ids:
                        report.add_error("SCHEMA_L0", rv_path, f"role_verdicts 引用了未声明角色: {rid}")
                    if not isinstance(rv, dict):
                        report.add_error("SCHEMA_L0", rv_path, "role_verdicts 项必须是对象")
                        continue
                    rv_v = rv.get("verdict")
                    rv_d = rv.get("delta")
                    if not _is_non_empty_str(rv_v):
                        report.add_error("SCHEMA_L0", f"{rv_path}.verdict", "角色定制 verdict 不能为空")
                    elif count_non_ws(rv_v) > MAX_VERDICT_CHARS:
                        report.add_error(
                            "LINT_BUDGET_VERDICT",
                            f"{rv_path}.verdict",
                            f"字数闸门拦截：角色 {rid} 的 verdict 为 {count_non_ws(rv_v)} 字，超上限 {MAX_VERDICT_CHARS} 字",
                        )
                    if not _is_non_empty_str(rv_d):
                        report.add_error("SCHEMA_L0", f"{rv_path}.delta", "角色定制 delta 不能为空")
                    elif count_non_ws(rv_d) > MAX_DELTA_CHARS:
                        report.add_error(
                            "LINT_BUDGET_DELTA",
                            f"{rv_path}.delta",
                            f"字数闸门拦截：角色 {rid} 的 delta 为 {count_non_ws(rv_d)} 字，超上限 {MAX_DELTA_CHARS} 字",
                        )

    # 4. L1 心智模型 / v1.0 专属画布与认知引擎校验
    archetype = meta.get("archetype") if isinstance(meta, dict) else None
    schema_hook_len = 0
    glossary_count = 0
    mindmap_stats: dict[str, Any] = {"lenses": 0, "max_branch_children": 0, "total_nodes": 0, "scent_nodes": 0}
    mayer_stats: dict[str, Any] = {"beats": 0, "max_stage_chars": 0, "avg_stage_chars": 0.0, "max_overlap_ratio": 0.0}

    if is_v1:
        if archetype not in ALLOWED_ARCHETYPES:
            report.add_error(
                "SCHEMA_META",
                "$.meta.archetype",
                f"v1.0 必填 meta.archetype，且必须是 {sorted(ALLOWED_ARCHETYPES)} 之一",
            )
        hook_val = meta.get("schema_hook") if isinstance(meta, dict) else None
        if not _is_non_empty_str(hook_val):
            report.add_error("LINT_TTFI_HOOK", "$.meta.schema_hook", "v1.0 必须提供一句话日常同构锚点 schema_hook")
        else:
            schema_hook_len = count_non_ws(hook_val)
            if schema_hook_len > MAX_SCHEMA_HOOK_CHARS:
                report.add_error(
                    "LINT_TTFI_HOOK",
                    "$.meta.schema_hook",
                    f"TTFI 闸门拦截：schema_hook 为 {schema_hook_len} 字，超过硬上限 {MAX_SCHEMA_HOOK_CHARS} 字",
                )

        glossary_count = _validate_glossary(ir.get("glossary"), report)
        _validate_primary_canvas(ir.get("primary_canvas"), archetype, role_ids, evidence_ids, report, is_external_clean=is_external_clean)
        mindmap_stats = _validate_mindmap(ir.get("mindmap"), evidence_ids, report, is_external_clean=is_external_clean)
    else:
        l1 = ir.get("l1_mental_model")
        if not isinstance(l1, dict):
            report.add_error("SCHEMA_L1", "$.l1_mental_model", "l1_mental_model 必须是对象")
        else:
            enabled_blocks = [k for k in ("sandbox", "flow_map", "quiz_gate") if k in l1 and l1[k] is not None]
            unknown_blocks = set(l1.keys()) - {"sandbox", "flow_map", "quiz_gate"}
            if unknown_blocks:
                report.add_error("SCHEMA_L1", "$.l1_mental_model", f"存在未定义的 L1 积木: {sorted(unknown_blocks)}")
            if not enabled_blocks:
                report.add_error("SCHEMA_L1", "$.l1_mental_model", "l1_mental_model 至少需要启用 1 个积木")

            if "sandbox" in enabled_blocks:
                _validate_sandbox(l1["sandbox"], role_ids, report)
            if "flow_map" in enabled_blocks:
                _validate_flow_map(l1["flow_map"], role_ids, evidence_ids, report)
            if "quiz_gate" in enabled_blocks:
                _validate_quiz_gate(l1["quiz_gate"], role_ids, evidence_ids, report)

    # 5. l2_critic_and_claims 校验 + 门禁 2（溯源闸门） + 门禁 3（红队闸门）
    l2 = ir.get("l2_critic_and_claims")
    tier_counts = {"firsthand_green": 0, "external_amber": 0, "assumption_red": 0}
    slop_cut_words = 0
    if not isinstance(l2, dict):
        report.add_error("SCHEMA_L2", "$.l2_critic_and_claims", "l2_critic_and_claims 必须是对象")
    else:
        claims = l2.get("claims")
        if not isinstance(claims, list) or not claims:
            report.add_error("SCHEMA_L2", "$.l2_critic_and_claims.claims", "claims 必须至少包含 1 条论断")
        else:
            for idx, claim in enumerate(claims):
                cpath = f"$.l2_critic_and_claims.claims[{idx}]"
                if not isinstance(claim, dict):
                    report.add_error("SCHEMA_L2", cpath, "claim 必须是对象")
                    continue
                for req in ("id", "statement", "anchor_id", "challenge"):
                    if not _is_non_empty_str(claim.get(req)):
                        report.add_error("SCHEMA_L2", f"{cpath}.{req}", f"claim.{req} 不能为空")
                tier = claim.get("tier")
                if tier not in ALLOWED_TIERS:
                    report.add_error("SCHEMA_L2", f"{cpath}.tier", f"tier 必须是 {sorted(ALLOWED_TIERS)} 之一")
                else:
                    tier_counts[tier] += 1
                aid = claim.get("anchor_id")
                if _is_non_empty_str(aid) and aid not in evidence_ids:
                    report.add_error(
                        "LINT_GROUNDING_MISSING",
                        f"{cpath}.anchor_id",
                        f"溯源闸门拦截：claim 锚点 '{aid}' 在 l3_evidence_index 中不存在",
                    )
                if claim.get("internal_only") is not None and not isinstance(claim.get("internal_only"), bool):
                    report.add_error("SCHEMA_L2", f"{cpath}.internal_only", "claim.internal_only 必须是布尔值")
                _check_roles_ref(claim.get("roles"), role_ids, f"{cpath}.roles", report)

            total_valid_claims = sum(tier_counts.values())
            if not is_external_clean and total_valid_claims > 0 and tier_counts["firsthand_green"] == total_valid_claims:
                msg = (
                    f"红队闸门告警：全部 {total_valid_claims} 条 claims 清一色标为 firsthand_green，"
                    "零假设/零外部核验暴露，存在自夸审稿嫌疑"
                )
                if strict:
                    report.add_error("LINT_REDTEAM_ALL_GREEN", "$.l2_critic_and_claims.claims", msg)
                else:
                    report.add_warning("LINT_REDTEAM_ALL_GREEN", "$.l2_critic_and_claims.claims", msg)

        objections = l2.get("objections")
        if not isinstance(objections, list):
            report.add_error("SCHEMA_L2", "$.l2_critic_and_claims.objections", "objections 必须是数组")
        else:
            if not is_external_clean and len(objections) < MIN_RED_TEAM_OBJECTIONS:
                report.add_error(
                    "LINT_REDTEAM_MIN_OBJECTIONS",
                    "$.l2_critic_and_claims.objections",
                    f"红队闸门拦截：objections 仅 {len(objections)} 条，低于硬下限 {MIN_RED_TEAM_OBJECTIONS} 条",
                )
            for idx, obj in enumerate(objections):
                opath = f"$.l2_critic_and_claims.objections[{idx}]"
                if not isinstance(obj, dict):
                    report.add_error("SCHEMA_L2", opath, "objection 必须是对象")
                    continue
                for req in ("id", "title", "detail", "mitigation"):
                    if not _is_non_empty_str(obj.get(req)):
                        report.add_error("SCHEMA_L2", f"{opath}.{req}", f"objection.{req} 不能为空")
                if obj.get("severity") not in ALLOWED_SEVERITY:
                    report.add_error("SCHEMA_L2", f"{opath}.severity", f"severity 必须是 {sorted(ALLOWED_SEVERITY)} 之一")
                _check_roles_ref(obj.get("roles"), role_ids, f"{opath}.roles", report)

        scw = l2.get("slop_cut_words")
        if not isinstance(scw, int) or isinstance(scw, bool) or scw < 0:
            report.add_error("SCHEMA_L2", "$.l2_critic_and_claims.slop_cut_words", "slop_cut_words 必须是非负整数")
        else:
            slop_cut_words = scw

        scn = l2.get("slop_cut_notes")
        if not isinstance(scn, list) or not scn or not all(_is_non_empty_str(x) for x in scn):
            report.add_error("SCHEMA_L2", "$.l2_critic_and_claims.slop_cut_notes", "slop_cut_notes 必须是非空字符串数组")

    # 6. 可选 audio_brief 校验与 3 条音频门禁（v0.2 / v1.0）
    audio_stats: dict[str, Any] | None = None
    audio_turn_texts: dict[str, str] = {}
    if "audio_brief" in ir and ir["audio_brief"] is not None:
        audio_stats = _validate_audio_brief(ir["audio_brief"], evidence_ids, report)
        if isinstance(ir["audio_brief"], dict) and isinstance(ir["audio_brief"].get("turns"), list):
            for t in ir["audio_brief"]["turns"]:
                if isinstance(t, dict) and _is_non_empty_str(t.get("id")) and _is_non_empty_str(t.get("text")):
                    audio_turn_texts[t["id"]] = t["text"]

    # 7. v1.0 / v1.2 / v1.5 总监 4 幕音画聚光灯校验（Mayer 门禁 + 溯源 + AST 沙盘一致性）与灵魂追问校验
    socratic_count = 0
    if "socratic_reflexes" in ir and ir["socratic_reflexes"] is not None:
        socratic_count = _validate_socratic_reflexes(ir["socratic_reflexes"], evidence_ids, report)

    if is_v1:
        mayer_stats = _validate_director_walkthrough(
            ir.get("director_walkthrough"),
            evidence_ids,
            audio_turn_texts,
            strict=strict,
            report=report,
            primary_canvas=ir.get("primary_canvas"),
            schema_version=str(schema_ver or "1.0"),
        )

    # 统计指标
    compression_ratio = 0.0
    if source_words > 0:
        compression_ratio = max(0.0, (1.0 - l0_words / source_words) * 100.0)
    # 按决策者 7.5 字/秒精读节奏估算 L0 耗时，最小 8 秒
    l0_read_seconds = max(8, round(l0_words / 7.5)) if l0_words > 0 else 0

    cognitive_profiler = None
    if is_v1:
        cognitive_profiler = _compute_cognitive_profiler(
            ir=ir,
            report=report,
            l0_words=l0_words,
            schema_hook_len=schema_hook_len,
            glossary_count=glossary_count,
            mindmap_stats=mindmap_stats,
            mayer_stats=mayer_stats,
            evidence_count=len(evidence_ids),
            tier_counts=tier_counts,
            audio_stats=audio_stats,
        )

    report.stats = {
        "schema_version": schema_ver,
        "archetype": archetype,
        "source_words": source_words,
        "l0_words": l0_words,
        "l0_read_seconds": l0_read_seconds,
        "compression_ratio": round(compression_ratio, 2),
        "slop_cut_words": slop_cut_words,
        "tier_counts": tier_counts,
        "evidence_count": len(evidence_ids),
        "objections_count": len(l2.get("objections", [])) if isinstance(l2, dict) and isinstance(l2.get("objections"), list) else 0,
        "audio_stats": audio_stats,
        "glossary_count": glossary_count,
        "socratic_count": socratic_count,
        "mindmap_stats": mindmap_stats if is_v1 else None,
        "mayer_stats": mayer_stats if is_v1 else None,
        "cognitive_profiler": cognitive_profiler,
    }
    return report


def _validate_audio_brief(
    ab: Any,
    evidence_ids: set[str],
    report: LintReport,
) -> dict[str, Any]:
    apath = "$.audio_brief"
    stats: dict[str, Any] = {
        "total_words": 0,
        "challenger_ratio_pct": 0.0,
        "turns_count": 0,
        "chapters_count": 0,
        "target_duration_sec": 180,
    }
    if not isinstance(ab, dict):
        report.add_error("SCHEMA_AUDIO", apath, "audio_brief 必须是对象")
        return stats

    if not _is_non_empty_str(ab.get("title")):
        report.add_error("SCHEMA_AUDIO", f"{apath}.title", "audio_brief.title 不能为空")

    target_dur = ab.get("target_duration_sec", 180)
    if not isinstance(target_dur, int) or isinstance(target_dur, bool) or not (60 <= target_dur <= 360):
        report.add_error("SCHEMA_AUDIO", f"{apath}.target_duration_sec", "target_duration_sec 必须是 60–360 之间的整数")
    else:
        stats["target_duration_sec"] = target_dur

    speaker_ids: list[str] = []
    speaker_set: set[str] = set()
    speakers = ab.get("speakers")
    if not isinstance(speakers, list) or len(speakers) < MIN_AUDIO_SPEAKERS:
        report.add_error(
            "LINT_AUDIO_DEBATE",
            f"{apath}.speakers",
            f"对抗辩论闸门拦截：audio_brief.speakers 至少需要 {MIN_AUDIO_SPEAKERS} 位角色",
        )
    else:
        for idx, sp in enumerate(speakers):
            spath = f"{apath}.speakers[{idx}]"
            if not isinstance(sp, dict):
                report.add_error("SCHEMA_AUDIO", spath, "speaker 必须是对象")
                continue
            sid = sp.get("id")
            if not isinstance(sid, str) or not ROLE_ID_RE.match(sid):
                report.add_error("SCHEMA_AUDIO", f"{spath}.id", f"speaker.id 非法: {sid!r}")
            elif sid in speaker_set:
                report.add_error("SCHEMA_AUDIO", f"{spath}.id", f"speaker.id 重复: {sid}")
            else:
                speaker_set.add(sid)
                speaker_ids.append(sid)
            for req in ("name", "role", "voice"):
                if not _is_non_empty_str(sp.get(req)):
                    report.add_error("SCHEMA_AUDIO", f"{spath}.{req}", f"speaker.{req} 不能为空")

    chapter_set: set[str] = set()
    chapters = ab.get("chapters")
    if not isinstance(chapters, list) or not chapters:
        report.add_error("SCHEMA_AUDIO", f"{apath}.chapters", "audio_brief.chapters 必须至少包含 1 个章节")
    else:
        stats["chapters_count"] = len(chapters)
        for idx, ch in enumerate(chapters):
            cpath = f"{apath}.chapters[{idx}]"
            if not isinstance(ch, dict):
                report.add_error("SCHEMA_AUDIO", cpath, "chapter 必须是对象")
                continue
            cid = ch.get("id")
            if not _is_non_empty_str(cid):
                report.add_error("SCHEMA_AUDIO", f"{cpath}.id", "chapter.id 不能为空")
            elif cid in chapter_set:
                report.add_error("SCHEMA_AUDIO", f"{cpath}.id", f"chapter.id 重复: {cid}")
            else:
                chapter_set.add(cid)
            if not _is_non_empty_str(ch.get("title")):
                report.add_error("SCHEMA_AUDIO", f"{cpath}.title", "chapter.title 不能为空")
            if ch.get("linked_layer") not in ALLOWED_LINKED_LAYERS:
                report.add_error(
                    "SCHEMA_AUDIO",
                    f"{cpath}.linked_layer",
                    f"linked_layer 必须是 {sorted(ALLOWED_LINKED_LAYERS)} 之一",
                )

    turns = ab.get("turns")
    if not isinstance(turns, list) or len(turns) < 2:
        report.add_error("SCHEMA_AUDIO", f"{apath}.turns", "audio_brief.turns 至少需要 2 句台词")
        return stats

    stats["turns_count"] = len(turns)
    total_words = 0
    speaker_words: dict[str, int] = {}
    turn_ids: set[str] = set()

    for idx, turn in enumerate(turns):
        tpath = f"{apath}.turns[{idx}]"
        if not isinstance(turn, dict):
            report.add_error("SCHEMA_AUDIO", tpath, "turn 必须是对象")
            continue
        tid = turn.get("id")
        if not _is_non_empty_str(tid):
            report.add_error("SCHEMA_AUDIO", f"{tpath}.id", "turn.id 不能为空")
        elif tid in turn_ids:
            report.add_error("SCHEMA_AUDIO", f"{tpath}.id", f"turn.id 重复: {tid}")
        else:
            turn_ids.add(tid)

        sp_id = turn.get("speaker")
        if not _is_non_empty_str(sp_id) or (speaker_set and sp_id not in speaker_set):
            report.add_error(
                "LINT_AUDIO_GROUNDING",
                f"{tpath}.speaker",
                f"音频溯源闸门拦截：speaker '{sp_id}' 未在 audio_brief.speakers 中定义",
            )

        ch_id = turn.get("chapter_id")
        if not _is_non_empty_str(ch_id) or (chapter_set and ch_id not in chapter_set):
            report.add_error(
                "LINT_AUDIO_GROUNDING",
                f"{tpath}.chapter_id",
                f"音频溯源闸门拦截：chapter_id '{ch_id}' 未在 audio_brief.chapters 中定义",
            )

        txt = turn.get("text")
        if not _is_non_empty_str(txt):
            report.add_error("SCHEMA_AUDIO", f"{tpath}.text", "turn.text 不能为空")
        else:
            w = count_non_ws(txt)
            total_words += w
            if isinstance(sp_id, str):
                speaker_words[sp_id] = speaker_words.get(sp_id, 0) + w

        aid = turn.get("anchor_id")
        if aid is not None:
            if not _is_non_empty_str(aid) or aid not in evidence_ids:
                report.add_error(
                    "LINT_AUDIO_GROUNDING",
                    f"{tpath}.anchor_id",
                    f"音频溯源闸门拦截：turn 锚点 '{aid}' 在 l3_evidence_index 中不存在",
                )

    stats["total_words"] = total_words

    # 音频门禁 1：时长/字数闸门（450–1,200 字）
    if total_words < MIN_AUDIO_WORDS or total_words > MAX_AUDIO_WORDS:
        report.add_error(
            "LINT_AUDIO_WORDS",
            f"{apath}.turns",
            f"音频字数闸门拦截：总有效字数为 {total_words} 字，必须控制在 {MIN_AUDIO_WORDS}–{MAX_AUDIO_WORDS} 字区间",
        )

    # 音频门禁 2：对抗辩论闸门（至少 2 位实际发言者 + 非主讲方占比 >= 25%）
    active_speakers = [sid for sid, wc in speaker_words.items() if wc > 0]
    if len(active_speakers) < MIN_AUDIO_SPEAKERS:
        report.add_error(
            "LINT_AUDIO_DEBATE",
            f"{apath}.turns",
            f"对抗辩论闸门拦截：实际发言角色仅 {len(active_speakers)} 位，禁止单人念稿",
        )
    elif total_words > 0 and speaker_ids:
        primary_id = speaker_ids[0]
        challenger_words = sum(wc for sid, wc in speaker_words.items() if sid != primary_id)
        challenger_ratio = challenger_words / total_words
        stats["challenger_ratio_pct"] = round(challenger_ratio * 100.0, 1)
        if challenger_ratio < MIN_AUDIO_CHALLENGER_RATIO:
            report.add_error(
                "LINT_AUDIO_DEBATE",
                f"{apath}.turns",
                f"对抗辩论闸门拦截：非主讲方发言字数占比仅 {stats['challenger_ratio_pct']}%，"
                f"低于硬下限 {int(MIN_AUDIO_CHALLENGER_RATIO * 100)}%",
            )

    return stats


def _check_roles_ref(roles_val: Any, valid_role_ids: set[str], path: str, report: LintReport) -> None:
    if not isinstance(roles_val, list) or not roles_val:
        report.add_error("SCHEMA_ROLES_REF", path, "roles 必须是非空角色 id 数组")
        return
    for rid in roles_val:
        if not isinstance(rid, str) or (valid_role_ids and rid not in valid_role_ids):
            report.add_error("SCHEMA_ROLES_REF", path, f"引用了未定义的角色 id: {rid!r}")


def _validate_sandbox(
    sb: Any,
    role_ids: set[str],
    report: LintReport,
    spath: str = "$.l1_mental_model.sandbox",
) -> set[str]:
    if not isinstance(sb, dict):
        report.add_error("SCHEMA_SANDBOX", spath, "sandbox 必须是对象")
        return set()
    for req in ("title", "description"):
        if not _is_non_empty_str(sb.get(req)):
            report.add_error("SCHEMA_SANDBOX", f"{spath}.{req}", f"sandbox.{req} 不能为空")

    env: dict[str, float] = {}
    inputs = sb.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        report.add_error("SCHEMA_SANDBOX", f"{spath}.inputs", "sandbox.inputs 必须是非空数组")
    else:
        for idx, inp in enumerate(inputs):
            ipath = f"{spath}.inputs[{idx}]"
            if not isinstance(inp, dict):
                report.add_error("SCHEMA_SANDBOX", ipath, "input 必须是对象")
                continue
            iid = inp.get("id")
            if not isinstance(iid, str) or not IDENT_RE.match(iid):
                report.add_error("SCHEMA_SANDBOX", f"{ipath}.id", f"参数变量名非法: {iid!r}")
                continue
            if iid in env:
                report.add_error("SCHEMA_SANDBOX", f"{ipath}.id", f"参数变量名重复: {iid}")
                continue
            if not _is_non_empty_str(inp.get("label")):
                report.add_error("SCHEMA_SANDBOX", f"{ipath}.label", "参数 label 不能为空")
            if not isinstance(inp.get("unit"), str):
                report.add_error("SCHEMA_SANDBOX", f"{ipath}.unit", "参数 unit 必须是字符串")
            nums_ok = True
            for num_f in ("min", "max", "step", "default"):
                v = inp.get(num_f)
                if not isinstance(v, (int, float)) or isinstance(v, bool):
                    report.add_error("SCHEMA_SANDBOX", f"{ipath}.{num_f}", f"参数 {num_f} 必须是数字")
                    nums_ok = False
            if nums_ok:
                if inp["step"] <= 0:
                    report.add_error("SCHEMA_SANDBOX", f"{ipath}.step", "step 必须大于 0")
                if inp["min"] >= inp["max"]:
                    report.add_error("SCHEMA_SANDBOX", f"{ipath}.min", "min 必须小于 max")
                if not (inp["min"] <= inp["default"] <= inp["max"]):
                    report.add_error("SCHEMA_SANDBOX", f"{ipath}.default", "default 必须位于 [min, max] 区间内")
                env[iid] = float(inp["default"])

    metrics = sb.get("metrics")
    if not isinstance(metrics, list) or not metrics:
        report.add_error("SCHEMA_SANDBOX", f"{spath}.metrics", "sandbox.metrics 必须是非空数组")
    else:
        for idx, met in enumerate(metrics):
            mpath = f"{spath}.metrics[{idx}]"
            if not isinstance(met, dict):
                report.add_error("SCHEMA_SANDBOX", mpath, "metric 必须是对象")
                continue
            mid = met.get("id")
            if not isinstance(mid, str) or not IDENT_RE.match(mid):
                report.add_error("SCHEMA_SANDBOX", f"{mpath}.id", f"指标变量名非法: {mid!r}")
                continue
            if mid in env:
                report.add_error("SCHEMA_SANDBOX", f"{mpath}.id", f"指标变量名与已有变量重名: {mid}")
                continue
            if not _is_non_empty_str(met.get("label")):
                report.add_error("SCHEMA_SANDBOX", f"{mpath}.label", "metric.label 不能为空")
            if not isinstance(met.get("unit"), str):
                report.add_error("SCHEMA_SANDBOX", f"{mpath}.unit", "metric.unit 必须是字符串")
            if met.get("format") not in ALLOWED_METRIC_FORMATS:
                report.add_error("SCHEMA_SANDBOX", f"{mpath}.format", f"format 必须是 {sorted(ALLOWED_METRIC_FORMATS)} 之一")
            formula = met.get("formula")
            try:
                val = validate_and_eval_formula(formula, env, allow_bool_ops=False)
                env[mid] = float(val)
            except FormulaError as exc:
                report.add_error("LINT_FORMULA_UNSAFE", f"{mpath}.formula", f"安全公式闸门拦截：{exc}")

    rules = sb.get("verdict_rules")
    if not isinstance(rules, list) or not rules:
        report.add_error("SCHEMA_SANDBOX", f"{spath}.verdict_rules", "verdict_rules 必须是非空数组")
    else:
        for idx, rule in enumerate(rules):
            rpath = f"{spath}.verdict_rules[{idx}]"
            if not isinstance(rule, dict):
                report.add_error("SCHEMA_SANDBOX", rpath, "verdict_rule 必须是对象")
                continue
            if rule.get("status") not in ALLOWED_VERDICT_STATUS:
                report.add_error("SCHEMA_SANDBOX", f"{rpath}.status", f"status 必须是 {sorted(ALLOWED_VERDICT_STATUS)} 之一")
            for req in ("label", "message"):
                if not _is_non_empty_str(rule.get(req)):
                    report.add_error("SCHEMA_SANDBOX", f"{rpath}.{req}", f"{req} 不能为空")
            try:
                validate_and_eval_formula(rule.get("condition", ""), env, allow_bool_ops=True)
            except FormulaError as exc:
                report.add_error("LINT_FORMULA_UNSAFE", f"{rpath}.condition", f"安全条件闸门拦截：{exc}")

    role_notes = sb.get("role_notes")
    if not isinstance(role_notes, dict):
        report.add_error("SCHEMA_SANDBOX", f"{spath}.role_notes", "role_notes 必须是对象")
    else:
        for rid, note in role_notes.items():
            if role_ids and rid not in role_ids:
                report.add_error("SCHEMA_SANDBOX", f"{spath}.role_notes.{rid}", f"引用了未定义角色: {rid}")
            if not _is_non_empty_str(note):
                report.add_error("SCHEMA_SANDBOX", f"{spath}.role_notes.{rid}", "role_note 不能为空")
    return set(env.keys())


def _validate_flow_map(fm: Any, role_ids: set[str], evidence_ids: set[str], report: LintReport) -> None:
    fpath = "$.l1_mental_model.flow_map"
    if not isinstance(fm, dict):
        report.add_error("SCHEMA_FLOW_MAP", fpath, "flow_map 必须是对象")
        return
    for req in ("title", "description"):
        if not _is_non_empty_str(fm.get(req)):
            report.add_error("SCHEMA_FLOW_MAP", f"{fpath}.{req}", f"flow_map.{req} 不能为空")
    nodes = fm.get("nodes")
    if not isinstance(nodes, list) or len(nodes) < 2:
        report.add_error("SCHEMA_FLOW_MAP", f"{fpath}.nodes", "flow_map.nodes 至少需要 2 个节点")
        return
    for idx, node in enumerate(nodes):
        npath = f"{fpath}.nodes[{idx}]"
        if not isinstance(node, dict):
            report.add_error("SCHEMA_FLOW_MAP", npath, "节点必须是对象")
            continue
        for req in ("id", "step", "label", "summary", "risk_note"):
            if not _is_non_empty_str(node.get(req)):
                report.add_error("SCHEMA_FLOW_MAP", f"{npath}.{req}", f"节点 {req} 不能为空")
        if node.get("risk_level") not in ALLOWED_RISK_LEVELS:
            report.add_error("SCHEMA_FLOW_MAP", f"{npath}.risk_level", f"risk_level 必须是 {sorted(ALLOWED_RISK_LEVELS)} 之一")
        _check_roles_ref(node.get("roles"), role_ids, f"{npath}.roles", report)
        aids = node.get("anchor_ids")
        if not isinstance(aids, list) or not aids:
            report.add_error("SCHEMA_FLOW_MAP", f"{npath}.anchor_ids", "节点 anchor_ids 必须是非空数组")
        else:
            for aid in aids:
                if not _is_non_empty_str(aid) or aid not in evidence_ids:
                    report.add_error(
                        "LINT_GROUNDING_MISSING",
                        f"{npath}.anchor_ids",
                        f"溯源闸门拦截：flow_map 节点锚点 '{aid}' 在 l3_evidence_index 中不存在",
                    )


def _validate_quiz_gate(
    qg: Any,
    role_ids: set[str],
    evidence_ids: set[str],
    report: LintReport,
    qpath: str = "$.l1_mental_model.quiz_gate",
) -> None:
    if not isinstance(qg, dict):
        report.add_error("SCHEMA_QUIZ", qpath, "quiz_gate 必须是对象")
        return
    for req in ("title", "description"):
        if not _is_non_empty_str(qg.get(req)):
            report.add_error("SCHEMA_QUIZ", f"{qpath}.{req}", f"quiz_gate.{req} 不能为空")
    questions = qg.get("questions")
    if not isinstance(questions, list) or not questions:
        report.add_error("SCHEMA_QUIZ", f"{qpath}.questions", "quiz_gate.questions 必须是非空数组")
        return
    for idx, q in enumerate(questions):
        item_path = f"{qpath}.questions[{idx}]"
        if not isinstance(q, dict):
            report.add_error("SCHEMA_QUIZ", item_path, "题目必须是对象")
            continue
        for req in ("id", "q", "explanation_if_wrong", "anchor_id"):
            if not _is_non_empty_str(q.get(req)):
                report.add_error("SCHEMA_QUIZ", f"{item_path}.{req}", f"题目 {req} 不能为空")
        options = q.get("options")
        if not isinstance(options, list) or len(options) < 2 or not all(_is_non_empty_str(o) for o in options):
            report.add_error("SCHEMA_QUIZ", f"{item_path}.options", "options 必须至少包含 2 个非空选项")
        else:
            ans = q.get("answer_index")
            if not isinstance(ans, int) or isinstance(ans, bool) or not (0 <= ans < len(options)):
                report.add_error("SCHEMA_QUIZ", f"{item_path}.answer_index", "answer_index 超出 options 索引范围")
        aid = q.get("anchor_id")
        if _is_non_empty_str(aid) and aid not in evidence_ids:
            report.add_error(
                "LINT_GROUNDING_MISSING",
                f"{item_path}.anchor_id",
                f"溯源闸门拦截：quiz_gate 题目锚点 '{aid}' 在 l3_evidence_index 中不存在",
            )
        _check_roles_ref(q.get("roles"), role_ids, f"{item_path}.roles", report)


# ============================
# Brief IR v1.0 专属校验与 6 维认知负荷体检仪
# ============================


def _check_anchor_ref(aid: Any, evidence_ids: set[str], path: str, label: str, report: LintReport) -> None:
    if not _is_non_empty_str(aid):
        report.add_error("SCHEMA_ANCHOR", path, f"{label} 锚点不能为空")
    elif aid not in evidence_ids:
        report.add_error(
            "LINT_GROUNDING_MISSING",
            path,
            f"溯源闸门拦截：{label} 锚点 '{aid}' 在 l3_evidence_index 中不存在",
        )


def _validate_glossary(glossary: Any, report: LintReport) -> int:
    gpath = "$.glossary"
    if not isinstance(glossary, list):
        report.add_error("LINT_JARGON_SHIELD", gpath, "行话护盾闸门拦截：glossary 必须是数组")
        return 0
    if len(glossary) < MIN_GLOSSARY_TERMS:
        report.add_error(
            "LINT_JARGON_SHIELD",
            gpath,
            f"行话护盾闸门拦截：glossary 仅定义 {len(glossary)} 个术语，低于硬下限 {MIN_GLOSSARY_TERMS} 个",
        )
    seen: set[str] = set()
    valid = 0
    for idx, item in enumerate(glossary):
        ipath = f"{gpath}[{idx}]"
        if not isinstance(item, dict):
            report.add_error("SCHEMA_GLOSSARY", ipath, "glossary 项必须是对象")
            continue
        term = item.get("term")
        if not _is_non_empty_str(term) or len(term.strip()) < 2:
            report.add_error("SCHEMA_GLOSSARY", f"{ipath}.term", "术语名称至少 2 个字符")
        elif term in seen:
            report.add_error("SCHEMA_GLOSSARY", f"{ipath}.term", f"术语或别名重复: {term}")
        else:
            seen.add(term)
            valid += 1
        aliases = item.get("aliases")
        if aliases is not None:
            if not isinstance(aliases, list):
                report.add_error("SCHEMA_GLOSSARY", f"{ipath}.aliases", "glossary.aliases 必须是字符串数组")
            else:
                for ai, al in enumerate(aliases):
                    if not _is_non_empty_str(al) or len(al.strip()) < 2:
                        report.add_error("SCHEMA_GLOSSARY", f"{ipath}.aliases[{ai}]", "别名至少 2 个字符")
                    elif al != term:
                        if al in seen:
                            report.add_error("SCHEMA_GLOSSARY", f"{ipath}.aliases[{ai}]", f"术语别名跨词条冲突: {al}")
                        else:
                            seen.add(al)
        for req in ("plain_explain", "why_it_matters"):
            if not _is_non_empty_str(item.get(req)):
                report.add_error("SCHEMA_GLOSSARY", f"{ipath}.{req}", f"glossary.{req} 不能为空")
    return valid


def _validate_primary_canvas(
    pc: Any,
    archetype: Any,
    role_ids: set[str],
    evidence_ids: set[str],
    report: LintReport,
    is_external_clean: bool = False,
) -> None:
    cpath = "$.primary_canvas"
    if not isinstance(pc, dict):
        report.add_error("SCHEMA_CANVAS", cpath, "primary_canvas 必须是对象")
        return

    if archetype == "domain_onboarding":
        kub = pc.get("known_unknown_bridge")
        bpath = f"{cpath}.known_unknown_bridge"
        if not isinstance(kub, dict):
            report.add_error("SCHEMA_CANVAS", bpath, "domain_onboarding 母型必须提供 primary_canvas.known_unknown_bridge")
        else:
            if not _is_non_empty_str(kub.get("title")):
                report.add_error("SCHEMA_CANVAS", f"{bpath}.title", "known_unknown_bridge.title 不能为空")
            bridges = kub.get("bridges")
            if not isinstance(bridges, list) or not (2 <= len(bridges) <= 5):
                report.add_error("SCHEMA_CANVAS", f"{bpath}.bridges", "known_unknown_bridge.bridges 须包含 2–5 道破冰桥")
            else:
                for i, br in enumerate(bridges):
                    bp = f"{bpath}.bridges[{i}]"
                    if not isinstance(br, dict):
                        report.add_error("SCHEMA_CANVAS", bp, "bridge 必须是对象")
                        continue
                    for req in ("id", "known_exp", "new_wall", "unlock_play"):
                        if not _is_non_empty_str(br.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{bp}.{req}", f"bridge.{req} 不能为空")
                    _check_anchor_ref(br.get("anchor_id"), evidence_ids, f"{bp}.anchor_id", "known_unknown_bridge", report)

        ua = pc.get("unit_anatomy")
        upath = f"{cpath}.unit_anatomy"
        if not isinstance(ua, dict):
            report.add_error("SCHEMA_CANVAS", upath, "domain_onboarding 母型必须提供 primary_canvas.unit_anatomy")
        else:
            for req in ("title", "unit_label"):
                if not _is_non_empty_str(ua.get(req)):
                    report.add_error("SCHEMA_CANVAS", f"{upath}.{req}", f"unit_anatomy.{req} 不能为空")
            slices = ua.get("slices")
            if not isinstance(slices, list) or len(slices) < 3:
                report.add_error("SCHEMA_CANVAS", f"{upath}.slices", "unit_anatomy.slices 至少需要 3 个比例拆解色块")
            else:
                for i, sl in enumerate(slices):
                    sp = f"{upath}.slices[{i}]"
                    if not isinstance(sl, dict):
                        report.add_error("SCHEMA_CANVAS", sp, "slice 必须是对象")
                        continue
                    for req in ("id", "label", "hidden_rule"):
                        if not _is_non_empty_str(sl.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{sp}.{req}", f"slice.{req} 不能为空")
                    sh = sl.get("share_pct")
                    if not isinstance(sh, (int, float)) or isinstance(sh, bool) or not (0 <= sh <= 100):
                        report.add_error("SCHEMA_CANVAS", f"{sp}.share_pct", "slice.share_pct 必须是 0–100 的数字")
                    if sl.get("kind") not in ALLOWED_SLICE_KINDS:
                        report.add_error("SCHEMA_CANVAS", f"{sp}.kind", f"slice.kind 必须是 {sorted(ALLOWED_SLICE_KINDS)} 之一")
                    if sl.get("anchor_id") is not None:
                        _check_anchor_ref(sl.get("anchor_id"), evidence_ids, f"{sp}.anchor_id", "unit_anatomy.slice", report)
            flows = ua.get("flows")
            if not isinstance(flows, list) or not (2 <= len(flows) <= 4):
                report.add_error("SCHEMA_CANVAS", f"{upath}.flows", "unit_anatomy.flows 须包含 2–4 条三流泳道")
            else:
                for i, fl in enumerate(flows):
                    fp = f"{upath}.flows[{i}]"
                    if not isinstance(fl, dict):
                        report.add_error("SCHEMA_CANVAS", fp, "flow 必须是对象")
                        continue
                    for req in ("id", "lane", "label", "choke_point"):
                        if not _is_non_empty_str(fl.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{fp}.{req}", f"flow.{req} 不能为空")
                    steps = fl.get("steps")
                    if not isinstance(steps, list) or len(steps) < 2 or not all(_is_non_empty_str(s) for s in steps):
                        report.add_error("SCHEMA_CANVAS", f"{fp}.steps", "flow.steps 至少需要 2 个非空节点")
                    if fl.get("anchor_id") is not None:
                        _check_anchor_ref(fl.get("anchor_id"), evidence_ids, f"{fp}.anchor_id", "unit_anatomy.flow", report)

        sc = pc.get("sect_compass")
        spath = f"{cpath}.sect_compass"
        if not isinstance(sc, dict):
            report.add_error("SCHEMA_CANVAS", spath, "domain_onboarding 母型必须提供 primary_canvas.sect_compass")
        else:
            if not _is_non_empty_str(sc.get("title")):
                report.add_error("SCHEMA_CANVAS", f"{spath}.title", "sect_compass.title 不能为空")
            traits = sc.get("traits")
            trait_ids: set[str] = set()
            if not isinstance(traits, list) or not (2 <= len(traits) <= 5):
                report.add_error("SCHEMA_CANVAS", f"{spath}.traits", "sect_compass.traits 须包含 2–5 个自身禀赋标签")
            else:
                for i, tr in enumerate(traits):
                    tp = f"{spath}.traits[{i}]"
                    if not isinstance(tr, dict):
                        report.add_error("SCHEMA_CANVAS", tp, "trait 必须是对象")
                        continue
                    for req in ("id", "label"):
                        if not _is_non_empty_str(tr.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{tp}.{req}", f"trait.{req} 不能为空")
                    if _is_non_empty_str(tr.get("id")):
                        trait_ids.add(tr["id"])
            sects = sc.get("sects")
            if not isinstance(sects, list) or len(sects) < 2:
                report.add_error("SCHEMA_CANVAS", f"{spath}.sects", "sect_compass.sects 至少需要 2 个主流门派")
            else:
                for i, st in enumerate(sects):
                    stp = f"{spath}.sects[{i}]"
                    if not isinstance(st, dict):
                        report.add_error("SCHEMA_CANVAS", stp, "sect 必须是对象")
                        continue
                    for req in ("id", "name", "capital_need", "core_play", "fatal_trap"):
                        if not _is_non_empty_str(st.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{stp}.{req}", f"sect.{req} 不能为空")
                    fts = st.get("fit_traits")
                    if not isinstance(fts, list) or not all(isinstance(x, str) and (not trait_ids or x in trait_ids) for x in fts):
                        report.add_error("SCHEMA_CANVAS", f"{stp}.fit_traits", "sect.fit_traits 必须引用已声明的 trait id")
                    tts = st.get("trap_traits")
                    if tts is not None and (not isinstance(tts, list) or not all(isinstance(x, str) and (not trait_ids or x in trait_ids) for x in tts)):
                        report.add_error("SCHEMA_CANVAS", f"{stp}.trap_traits", "sect.trap_traits 必须引用已声明的 trait id")
                    _check_anchor_ref(st.get("anchor_id"), evidence_ids, f"{stp}.anchor_id", "sect_compass.sect", report)

    elif archetype == "landscape":
        vc = pc.get("value_chain")
        vpath = f"{cpath}.value_chain"
        if not isinstance(vc, dict):
            report.add_error("SCHEMA_CANVAS", vpath, "landscape 母型必须提供 primary_canvas.value_chain")
            return
        for req in ("title", "description"):
            if not _is_non_empty_str(vc.get(req)):
                report.add_error("SCHEMA_CANVAS", f"{vpath}.{req}", f"value_chain.{req} 不能为空")
        stages = vc.get("stages")
        if not isinstance(stages, list) or len(stages) < 3:
            report.add_error("SCHEMA_CANVAS", f"{vpath}.stages", "value_chain.stages 至少需要 3 个价值链环节")
        else:
            for i, st in enumerate(stages):
                sp = f"{vpath}.stages[{i}]"
                if not isinstance(st, dict):
                    report.add_error("SCHEMA_CANVAS", sp, "stage 必须是对象")
                    continue
                for req in ("id", "name", "growth_label", "bottleneck", "winner_trait"):
                    if not _is_non_empty_str(st.get(req)):
                        report.add_error("SCHEMA_CANVAS", f"{sp}.{req}", f"stage.{req} 不能为空")
                for numf in ("margin_pct", "pool_weight"):
                    if not isinstance(st.get(numf), (int, float)) or isinstance(st.get(numf), bool):
                        report.add_error("SCHEMA_CANVAS", f"{sp}.{numf}", f"stage.{numf} 必须是数字")
                _check_anchor_ref(st.get("anchor_id"), evidence_ids, f"{sp}.anchor_id", "value_chain.stage", report)

    elif archetype == "competitive":
        quad = pc.get("quadrant")
        qpath = f"{cpath}.quadrant"
        if not isinstance(quad, dict):
            report.add_error("SCHEMA_CANVAS", qpath, "competitive 母型必须提供 primary_canvas.quadrant")
        else:
            for req in ("title", "description"):
                if not _is_non_empty_str(quad.get(req)):
                    report.add_error("SCHEMA_CANVAS", f"{qpath}.{req}", f"quadrant.{req} 不能为空")
            presets = quad.get("axes_presets")
            preset_ids: list[str] = []
            if not isinstance(presets, list) or not presets:
                report.add_error("SCHEMA_CANVAS", f"{qpath}.axes_presets", "quadrant.axes_presets 至少需要 1 套坐标轴")
            else:
                for i, pr in enumerate(presets):
                    pp = f"{qpath}.axes_presets[{i}]"
                    if not isinstance(pr, dict):
                        report.add_error("SCHEMA_CANVAS", pp, "axis preset 必须是对象")
                        continue
                    for req in ("id", "label", "x_label", "y_label", "x_low", "x_high", "y_low", "y_high"):
                        if not _is_non_empty_str(pr.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{pp}.{req}", f"axis preset.{req} 不能为空")
                    if _is_non_empty_str(pr.get("id")):
                        preset_ids.append(pr["id"])
            players = quad.get("players")
            if not isinstance(players, list) or len(players) < 3:
                report.add_error("SCHEMA_CANVAS", f"{qpath}.players", "quadrant.players 至少需要 3 个玩家（含我方）")
            else:
                for i, pl in enumerate(players):
                    pp = f"{qpath}.players[{i}]"
                    if not isinstance(pl, dict):
                        report.add_error("SCHEMA_CANVAS", pp, "player 必须是对象")
                        continue
                    for req in ("id", "name", "tag", "summary", "weakness"):
                        if not _is_non_empty_str(pl.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{pp}.{req}", f"player.{req} 不能为空")
                    if not isinstance(pl.get("is_us"), bool):
                        report.add_error("SCHEMA_CANVAS", f"{pp}.is_us", "player.is_us 必须是布尔值")
                    coords = pl.get("coords")
                    if not isinstance(coords, dict):
                        report.add_error("SCHEMA_CANVAS", f"{pp}.coords", "player.coords 必须是对象")
                    else:
                        for pid in preset_ids:
                            xy = coords.get(pid)
                            if (
                                not isinstance(xy, list)
                                or len(xy) != 2
                                or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 100 for v in xy)
                            ):
                                report.add_error("SCHEMA_CANVAS", f"{pp}.coords.{pid}", "坐标必须是 [0..100, 0..100] 二元组")
                    _check_anchor_ref(pl.get("anchor_id"), evidence_ids, f"{pp}.anchor_id", "quadrant.player", report)

        dt = pc.get("diff_table")
        dpath = f"{cpath}.diff_table"
        if not isinstance(dt, dict):
            report.add_error("SCHEMA_CANVAS", dpath, "competitive 母型必须提供 primary_canvas.diff_table")
        else:
            if not _is_non_empty_str(dt.get("title")):
                report.add_error("SCHEMA_CANVAS", f"{dpath}.title", "diff_table.title 不能为空")
            cols = dt.get("columns")
            if not isinstance(cols, list) or len(cols) < 3:
                report.add_error("SCHEMA_CANVAS", f"{dpath}.columns", "diff_table.columns 至少需要 3 列（维度、我方、竞品）")
            rows = dt.get("rows")
            if not isinstance(rows, list) or len(rows) < 2:
                report.add_error("SCHEMA_CANVAS", f"{dpath}.rows", "diff_table.rows 至少需要 2 行")
            else:
                for i, row in enumerate(rows):
                    rp = f"{dpath}.rows[{i}]"
                    if not isinstance(row, dict):
                        report.add_error("SCHEMA_CANVAS", rp, "row 必须是对象")
                        continue
                    for req in ("dimension", "us", "insight"):
                        if not _is_non_empty_str(row.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{rp}.{req}", f"diff_table row.{req} 不能为空")
                    if not isinstance(row.get("is_decisive"), bool):
                        report.add_error("SCHEMA_CANVAS", f"{rp}.is_decisive", "is_decisive 必须是布尔值")
                    if not isinstance(row.get("competitors"), list) or not row["competitors"]:
                        report.add_error("SCHEMA_CANVAS", f"{rp}.competitors", "competitors 必须是非空数组")
                    if row.get("anchor_id") is not None:
                        _check_anchor_ref(row.get("anchor_id"), evidence_ids, f"{rp}.anchor_id", "diff_table.row", report)

    elif archetype == "feasibility":
        kf = pc.get("kill_funnel")
        kpath = f"{cpath}.kill_funnel"
        if not isinstance(kf, dict):
            report.add_error("SCHEMA_CANVAS", kpath, "feasibility 母型必须提供 primary_canvas.kill_funnel")
        else:
            for req in ("title", "description"):
                if not _is_non_empty_str(kf.get(req)):
                    report.add_error("SCHEMA_CANVAS", f"{kpath}.{req}", f"kill_funnel.{req} 不能为空")
            gates = kf.get("gates")
            if not isinstance(gates, list) or len(gates) < 2:
                report.add_error("SCHEMA_CANVAS", f"{kpath}.gates", "kill_funnel.gates 至少需要 2 道生死闸门")
            else:
                for i, g in enumerate(gates):
                    gp = f"{kpath}.gates[{i}]"
                    if not isinstance(g, dict):
                        report.add_error("SCHEMA_CANVAS", gp, "gate 必须是对象")
                        continue
                    for req in ("id", "name", "reality", "workaround"):
                        if not _is_non_empty_str(g.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{gp}.{req}", f"gate.{req} 不能为空")
                    if not isinstance(g.get("order"), int) or isinstance(g.get("order"), bool) or g["order"] < 1:
                        report.add_error("SCHEMA_CANVAS", f"{gp}.order", "gate.order 必须是正整数")
                    if g.get("status") not in ALLOWED_FUNNEL_STATUS:
                        report.add_error("SCHEMA_CANVAS", f"{gp}.status", f"status 必须是 {sorted(ALLOWED_FUNNEL_STATUS)} 之一")
                    if g.get("fatality") not in ALLOWED_FUNNEL_FATALITY:
                        report.add_error("SCHEMA_CANVAS", f"{gp}.fatality", f"fatality 必须是 {sorted(ALLOWED_FUNNEL_FATALITY)} 之一")
                    _check_anchor_ref(g.get("anchor_id"), evidence_ids, f"{gp}.anchor_id", "kill_funnel.gate", report)
        if pc.get("quiz_gate") is not None:
            _validate_quiz_gate(pc["quiz_gate"], role_ids, evidence_ids, report, qpath=f"{cpath}.quiz_gate")
        else:
            report.add_error("SCHEMA_CANVAS", f"{cpath}.quiz_gate", "feasibility 母型必须配套 primary_canvas.quiz_gate 盲区反测卡")

    elif archetype == "pitch_budget":
        ds = pc.get("dupont_sandbox")
        dpath = f"{cpath}.dupont_sandbox"
        if not isinstance(ds, dict):
            report.add_error("SCHEMA_CANVAS", dpath, "pitch_budget 母型必须提供 primary_canvas.dupont_sandbox")
        else:
            env_keys = _validate_sandbox(ds, role_ids, report, spath=dpath)
            pmid = ds.get("primary_metric_id")
            if not _is_non_empty_str(pmid) or (env_keys and pmid not in env_keys):
                report.add_error("SCHEMA_CANVAS", f"{dpath}.primary_metric_id", f"primary_metric_id '{pmid}' 未在 metrics 中定义")
            dt = ds.get("driver_tree")
            if not isinstance(dt, dict):
                report.add_error("SCHEMA_CANVAS", f"{dpath}.driver_tree", "dupont_sandbox.driver_tree 必须是对象")
            else:
                for req in ("root_label", "formula_display"):
                    if not _is_non_empty_str(dt.get(req)):
                        report.add_error("SCHEMA_CANVAS", f"{dpath}.driver_tree.{req}", f"driver_tree.{req} 不能为空")
                branches = dt.get("branches")
                if not isinstance(branches, list) or not (2 <= len(branches) <= MAX_COWAN_CHILDREN):
                    report.add_error("SCHEMA_CANVAS", f"{dpath}.driver_tree.branches", "driver_tree.branches 须包含 2–4 个分支")
                else:
                    for i, br in enumerate(branches):
                        bp = f"{dpath}.driver_tree.branches[{i}]"
                        if not isinstance(br, dict):
                            report.add_error("SCHEMA_CANVAS", bp, "branch 必须是对象")
                            continue
                        for req in ("label", "metric_id", "desc"):
                            if not _is_non_empty_str(br.get(req)):
                                report.add_error("SCHEMA_CANVAS", f"{bp}.{req}", f"branch.{req} 不能为空")
                        if env_keys and br.get("metric_id") not in env_keys:
                            report.add_error("SCHEMA_CANVAS", f"{bp}.metric_id", f"引用了未定义的 metric_id: {br.get('metric_id')}")
            for preset_key in ("scenarios", "scenario_presets"):
                scenarios = ds.get(preset_key)
                if scenarios is not None:
                    if not isinstance(scenarios, list):
                        report.add_error("SCHEMA_CANVAS", f"{dpath}.{preset_key}", f"dupont_sandbox.{preset_key} 必须是数组")
                    else:
                        for si, sc_item in enumerate(scenarios):
                            scp = f"{dpath}.{preset_key}[{si}]"
                            if not isinstance(sc_item, dict):
                                report.add_error("SCHEMA_CANVAS", scp, "scenario 必须是对象")
                                continue
                            if not _is_non_empty_str(sc_item.get("label")):
                                report.add_error("SCHEMA_CANVAS", f"{scp}.label", "scenario.label 不能为空")
                            if sc_item.get("id") is not None and not _is_non_empty_str(sc_item.get("id")):
                                report.add_error("SCHEMA_CANVAS", f"{scp}.id", "scenario.id 若提供则不能为空")
                            if sc_item.get("note") is not None and not _is_non_empty_str(sc_item.get("note")):
                                report.add_error("SCHEMA_CANVAS", f"{scp}.note", "scenario.note 若提供则不能为空")
                            sc_vals = sc_item.get("values")
                            if not isinstance(sc_vals, dict) or not sc_vals:
                                report.add_error("SCHEMA_CANVAS", f"{scp}.values", "scenario.values 必须是非空对象")
                            else:
                                try:
                                    eval_dupont_sandbox_snapshot(ds, sc_vals)
                                except FormulaError as exc:
                                    report.add_error("SCHEMA_CANVAS", f"{scp}.values", f"scenario 参数校验失败: {exc}")

        sgs = pc.get("stage_gates")
        spath = f"{cpath}.stage_gates"
        if not isinstance(sgs, list) or len(sgs) < 2:
            report.add_error("SCHEMA_CANVAS", spath, "pitch_budget 母型必须提供至少 2 个 stage_gates 阶段止损闸门")
        else:
            for i, g in enumerate(sgs):
                gp = f"{spath}[{i}]"
                if not isinstance(g, dict):
                    report.add_error("SCHEMA_CANVAS", gp, "stage_gate 必须是对象")
                    continue
                for req in ("id", "stage", "cash_cap", "cumulative_cap", "unlock_condition", "stop_loss_rule"):
                    if not _is_non_empty_str(g.get(req)):
                        report.add_error("SCHEMA_CANVAS", f"{gp}.{req}", f"stage_gate.{req} 不能为空")
                if g.get("status") not in ALLOWED_SG_STATUS:
                    report.add_error("SCHEMA_CANVAS", f"{gp}.status", f"status 必须是 {sorted(ALLOWED_SG_STATUS)} 之一")
                _check_anchor_ref(g.get("anchor_id"), evidence_ids, f"{gp}.anchor_id", "stage_gate", report)

    elif archetype == "tradeoff_decision":
        pa = pc.get("pareto_arena")
        ppath = f"{cpath}.pareto_arena"
        if not isinstance(pa, dict):
            report.add_error("SCHEMA_CANVAS", ppath, "tradeoff_decision 母型必须提供 primary_canvas.pareto_arena")
        else:
            for req in ("title", "description"):
                if not _is_non_empty_str(pa.get(req)):
                    report.add_error("SCHEMA_CANVAS", f"{ppath}.{req}", f"pareto_arena.{req} 不能为空")
            criteria = pa.get("criteria")
            crit_ids: list[str] = []
            if not isinstance(criteria, list) or not (3 <= len(criteria) <= 4):
                report.add_error("SCHEMA_CANVAS", f"{ppath}.criteria", "pareto_arena.criteria 须包含 3–4 个权重维度")
            else:
                for i, c in enumerate(criteria):
                    cp = f"{ppath}.criteria[{i}]"
                    if not isinstance(c, dict):
                        report.add_error("SCHEMA_CANVAS", cp, "criterion 必须是对象")
                        continue
                    for req in ("id", "label", "desc"):
                        if not _is_non_empty_str(c.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{cp}.{req}", f"criterion.{req} 不能为空")
                    dw = c.get("default_weight")
                    if not isinstance(dw, (int, float)) or isinstance(dw, bool) or not (1 <= dw <= 10):
                        report.add_error("SCHEMA_CANVAS", f"{cp}.default_weight", "default_weight 必须是 1–10 的数字")
                    if _is_non_empty_str(c.get("id")):
                        crit_ids.append(c["id"])
            options = pa.get("options")
            if not isinstance(options, list) or len(options) < 2:
                report.add_error("SCHEMA_CANVAS", f"{ppath}.options", "pareto_arena.options 至少需要 2 个候选方案")
            else:
                for i, opt in enumerate(options):
                    op = f"{ppath}.options[{i}]"
                    if not isinstance(opt, dict):
                        report.add_error("SCHEMA_CANVAS", op, "option 必须是对象")
                        continue
                    for req in ("id", "name", "tagline", "pros", "cons"):
                        if not _is_non_empty_str(opt.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{op}.{req}", f"option.{req} 不能为空")
                    scores = opt.get("scores")
                    if not isinstance(scores, dict):
                        report.add_error("SCHEMA_CANVAS", f"{op}.scores", "option.scores 必须是对象")
                    else:
                        for cid in crit_ids:
                            sv = scores.get(cid)
                            if not isinstance(sv, (int, float)) or isinstance(sv, bool) or not (0 <= sv <= 10):
                                report.add_error("SCHEMA_CANVAS", f"{op}.scores.{cid}", "方案得分必须是 0–10 的数字")
                    _check_anchor_ref(opt.get("anchor_id"), evidence_ids, f"{op}.anchor_id", "pareto_arena.option", report)
            pa_presets = pa.get("scenario_presets")
            if pa_presets is not None:
                if not isinstance(pa_presets, list):
                    report.add_error("SCHEMA_CANVAS", f"{ppath}.scenario_presets", "pareto_arena.scenario_presets 必须是数组")
                else:
                    crit_set = set(crit_ids)
                    for pi, pr_item in enumerate(pa_presets):
                        prp = f"{ppath}.scenario_presets[{pi}]"
                        if not isinstance(pr_item, dict):
                            report.add_error("SCHEMA_CANVAS", prp, "scenario_preset 必须是对象")
                            continue
                        if not _is_non_empty_str(pr_item.get("label")):
                            report.add_error("SCHEMA_CANVAS", f"{prp}.label", "scenario_preset.label 不能为空")
                        pvals = pr_item.get("values")
                        if not isinstance(pvals, dict) or not pvals:
                            report.add_error("SCHEMA_CANVAS", f"{prp}.values", "scenario_preset.values 必须是非空对象")
                        else:
                            for ck, cv in pvals.items():
                                if crit_set and ck not in crit_set:
                                    report.add_error("SCHEMA_CANVAS", f"{prp}.values.{ck}", f"引用未定义的权重维度: {ck}")
                                if not isinstance(cv, (int, float)) or isinstance(cv, bool) or not (1 <= cv <= 10):
                                    report.add_error("SCHEMA_CANVAS", f"{prp}.values.{ck}", "预设权重值必须是 1–10 的数字")

    elif archetype == "progress_pulse":
        db = pc.get("delta_board")
        dpath = f"{cpath}.delta_board"
        if not isinstance(db, dict):
            report.add_error("SCHEMA_CANVAS", dpath, "progress_pulse 母型必须提供 primary_canvas.delta_board")
        else:
            for req in ("title", "description"):
                if not _is_non_empty_str(db.get(req)):
                    report.add_error("SCHEMA_CANVAS", f"{dpath}.{req}", f"delta_board.{req} 不能为空")
            if not isinstance(db.get("green_items"), list):
                report.add_error("SCHEMA_CANVAS", f"{dpath}.green_items", "delta_board.green_items 必须是数组")
            deltas = db.get("deltas")
            if not isinstance(deltas, list) or not deltas:
                report.add_error("SCHEMA_CANVAS", f"{dpath}.deltas", "delta_board.deltas 至少需要 1 条本期变化")
            blockers = db.get("blockers")
            if not isinstance(blockers, list) or not blockers:
                report.add_error("SCHEMA_CANVAS", f"{dpath}.blockers", "delta_board.blockers 至少需要 1 条阻塞/待拍板项")
            else:
                for i, b in enumerate(blockers):
                    bp = f"{dpath}.blockers[{i}]"
                    if not isinstance(b, dict):
                        report.add_error("SCHEMA_CANVAS", bp, "blocker 必须是对象")
                        continue
                    for req in ("id", "title", "owner", "deviation", "decision_needed"):
                        if not _is_non_empty_str(b.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{bp}.{req}", f"blocker.{req} 不能为空")
                    if b.get("severity") not in ALLOWED_BLOCKER_SEV:
                        report.add_error("SCHEMA_CANVAS", f"{bp}.severity", f"severity 必须是 {sorted(ALLOWED_BLOCKER_SEV)} 之一")
                    _check_anchor_ref(b.get("anchor_id"), evidence_ids, f"{bp}.anchor_id", "delta_board.blocker", report)

    elif archetype == "meeting_debrief":
        sd = pc.get("subtext_decoder")
        spath = f"{cpath}.subtext_decoder"
        if not isinstance(sd, dict):
            report.add_error("SCHEMA_CANVAS", spath, "meeting_debrief 母型必须提供 primary_canvas.subtext_decoder")
        else:
            if not _is_non_empty_str(sd.get("title")):
                report.add_error("SCHEMA_CANVAS", f"{spath}.title", "subtext_decoder.title 不能为空")
            errata = sd.get("asr_errata")
            if errata is not None:
                if not isinstance(errata, list):
                    report.add_error("SCHEMA_CANVAS", f"{spath}.asr_errata", "subtext_decoder.asr_errata 必须是数组")
                else:
                    for ei, er in enumerate(errata):
                        ep = f"{spath}.asr_errata[{ei}]"
                        if not isinstance(er, dict):
                            report.add_error("SCHEMA_CANVAS", ep, "asr_errata 项必须是对象")
                            continue
                        for req in ("asr_wrong", "actual_term", "impact"):
                            if not _is_non_empty_str(er.get(req)):
                                report.add_error("SCHEMA_CANVAS", f"{ep}.{req}", f"asr_errata.{req} 不能为空")
            sitems = sd.get("items")
            min_sitems = 1 if is_external_clean else 2
            if not isinstance(sitems, list) or len(sitems) < min_sitems:
                report.add_error("SCHEMA_CANVAS", f"{spath}.items", f"subtext_decoder.items 至少需要 {min_sitems} 条潜台词破译")
            else:
                for si, sitem in enumerate(sitems):
                    sip = f"{spath}.items[{si}]"
                    if not isinstance(sitem, dict):
                        report.add_error("SCHEMA_CANVAS", sip, "subtext_decoder.item 必须是对象")
                        continue
                    for req in ("id", "speaker_tag", "surface_quote", "subtext", "counter_play"):
                        if not _is_non_empty_str(sitem.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{sip}.{req}", f"subtext_decoder.item.{req} 不能为空")
                    sig = sitem.get("signal")
                    if sig is not None and sig not in ALLOWED_SUBTEXT_SIGNALS:
                        report.add_error("SCHEMA_CANVAS", f"{sip}.signal", f"signal 必须是 {sorted(ALLOWED_SUBTEXT_SIGNALS)} 之一")
                    if sitem.get("internal_only") is not None and not isinstance(sitem.get("internal_only"), bool):
                        report.add_error("SCHEMA_CANVAS", f"{sip}.internal_only", "internal_only 必须是布尔值")
                    _check_anchor_ref(sitem.get("anchor_id"), evidence_ids, f"{sip}.anchor_id", "subtext_decoder.item", report)

        cb_box = pc.get("consensus_boundary")
        cbpath = f"{cpath}.consensus_boundary"
        if not isinstance(cb_box, dict):
            report.add_error("SCHEMA_CANVAS", cbpath, "meeting_debrief 母型必须提供 primary_canvas.consensus_boundary")
        else:
            if not _is_non_empty_str(cb_box.get("title")):
                report.add_error("SCHEMA_CANVAS", f"{cbpath}.title", "consensus_boundary.title 不能为空")
            locked = cb_box.get("locked_consensus")
            if not isinstance(locked, list) or not locked:
                report.add_error("SCHEMA_CANVAS", f"{cbpath}.locked_consensus", "consensus_boundary.locked_consensus 至少需要 1 项硬共识")
            else:
                for li, litem in enumerate(locked):
                    lip = f"{cbpath}.locked_consensus[{li}]"
                    if not isinstance(litem, dict):
                        report.add_error("SCHEMA_CANVAS", lip, "locked_consensus 项必须是对象")
                        continue
                    for req in ("id", "title", "detail"):
                        if not _is_non_empty_str(litem.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{lip}.{req}", f"locked_consensus.{req} 不能为空")
                    _check_anchor_ref(litem.get("anchor_id"), evidence_ids, f"{lip}.anchor_id", "consensus_boundary.locked", report)
            grays = cb_box.get("open_gray_zones")
            if not isinstance(grays, list) or not grays:
                report.add_error("SCHEMA_CANVAS", f"{cbpath}.open_gray_zones", "consensus_boundary.open_gray_zones 至少需要 1 项待决灰区")
            else:
                for gi, gitem in enumerate(grays):
                    gip = f"{cbpath}.open_gray_zones[{gi}]"
                    if not isinstance(gitem, dict):
                        report.add_error("SCHEMA_CANVAS", gip, "open_gray_zones 项必须是对象")
                        continue
                    for req in ("id", "title", "risk_note"):
                        if not _is_non_empty_str(gitem.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{gip}.{req}", f"open_gray_zones.{req} 不能为空")
                    gsev = gitem.get("severity")
                    if gsev is not None and gsev not in ALLOWED_BLOCKER_SEV:
                        report.add_error("SCHEMA_CANVAS", f"{gip}.severity", f"severity 必须是 {sorted(ALLOWED_BLOCKER_SEV)} 之一")
                    _check_anchor_ref(gitem.get("anchor_id"), evidence_ids, f"{gip}.anchor_id", "consensus_boundary.gray_zone", report)

        bic = pc.get("ball_in_court")
        bpath_c = f"{cpath}.ball_in_court"
        if not isinstance(bic, dict):
            report.add_error("SCHEMA_CANVAS", bpath_c, "meeting_debrief 母型必须提供 primary_canvas.ball_in_court")
        else:
            for req in ("title", "status_banner"):
                if not _is_non_empty_str(bic.get(req)):
                    report.add_error("SCHEMA_CANVAS", f"{bpath_c}.{req}", f"ball_in_court.{req} 不能为空")
            if bic.get("current_holder") not in ALLOWED_BALL_HOLDERS:
                report.add_error("SCHEMA_CANVAS", f"{bpath_c}.current_holder", f"current_holder 必须是 {sorted(ALLOWED_BALL_HOLDERS)} 之一")
            moves = bic.get("moves")
            if not isinstance(moves, list) or not moves:
                report.add_error("SCHEMA_CANVAS", f"{bpath_c}.moves", "ball_in_court.moves 至少需要 1 项球权动作")
            else:
                for mi, mv in enumerate(moves):
                    mvp = f"{bpath_c}.moves[{mi}]"
                    if not isinstance(mv, dict):
                        report.add_error("SCHEMA_CANVAS", mvp, "ball_in_court.move 必须是对象")
                        continue
                    if mv.get("holder") not in ALLOWED_BALL_HOLDERS:
                        report.add_error("SCHEMA_CANVAS", f"{mvp}.holder", f"holder 必须是 {sorted(ALLOWED_BALL_HOLDERS)} 之一")
                    for req in ("id", "owner_label", "action", "unlock_trigger", "window"):
                        if not _is_non_empty_str(mv.get(req)):
                            report.add_error("SCHEMA_CANVAS", f"{mvp}.{req}", f"ball_in_court.move.{req} 不能为空")
                    if mv.get("anchor_id") is not None:
                        _check_anchor_ref(mv.get("anchor_id"), evidence_ids, f"{mvp}.anchor_id", "ball_in_court.move", report)


def _validate_mindmap(
    mm: Any,
    evidence_ids: set[str],
    report: LintReport,
    is_external_clean: bool = False,
) -> dict[str, Any]:
    mpath = "$.mindmap"
    stats = {"lenses": 0, "max_branch_children": 0, "total_nodes": 0, "scent_nodes": 0}
    if not isinstance(mm, dict):
        report.add_error("SCHEMA_MINDMAP", mpath, "mindmap 必须是对象")
        return stats
    if not _is_non_empty_str(mm.get("title")):
        report.add_error("SCHEMA_MINDMAP", f"{mpath}.title", "mindmap.title 不能为空")
    lenses = mm.get("lenses")
    min_lenses = 1 if is_external_clean else MIN_MINDMAP_LENSES
    if not isinstance(lenses, list) or len(lenses) < min_lenses:
        report.add_error(
            "LINT_COWAN_LENSES",
            f"{mpath}.lenses",
            f"多维思维导图至少需要 {min_lenses} 套视角投影（Multi-Lens Tree Flip）",
        )
        return stats

    stats["lenses"] = len(lenses)

    def walk_node(node: Any, path: str, depth: int) -> None:
        if not isinstance(node, dict):
            report.add_error("SCHEMA_MINDMAP", path, "导图节点必须是对象")
            return
        stats["total_nodes"] += 1
        for req in ("id", "label"):
            if not _is_non_empty_str(node.get(req)):
                report.add_error("SCHEMA_MINDMAP", f"{path}.{req}", f"导图节点 {req} 不能为空")
        if _is_non_empty_str(node.get("scent")):
            stats["scent_nodes"] += 1
        if node.get("tier") is not None and node.get("tier") not in ALLOWED_TIERS:
            report.add_error("SCHEMA_MINDMAP", f"{path}.tier", f"节点 tier 非法: {node.get('tier')!r}")
        if node.get("polarity") is not None and node.get("polarity") not in ALLOWED_POLARITY:
            report.add_error("SCHEMA_MINDMAP", f"{path}.polarity", f"节点 polarity 必须是 {sorted(ALLOWED_POLARITY)} 之一")
        if node.get("anchor_id") is not None:
            _check_anchor_ref(node.get("anchor_id"), evidence_ids, f"{path}.anchor_id", "mindmap.node", report)
        if node.get("internal_only") is not None and not isinstance(node.get("internal_only"), bool):
            report.add_error("SCHEMA_MINDMAP", f"{path}.internal_only", "导图节点 internal_only 必须是布尔值")

        children = node.get("children")
        if children is not None:
            if not isinstance(children, list):
                report.add_error("SCHEMA_MINDMAP", f"{path}.children", "children 必须是数组")
                return
            if len(children) > stats["max_branch_children"]:
                stats["max_branch_children"] = len(children)
            if len(children) > MAX_COWAN_CHILDREN:
                report.add_error(
                    "LINT_COWAN_CHUNK",
                    f"{path}.children",
                    f"Cowan 4-组块门禁拦截：节点 '{node.get('label', '?')}' 下直属子节点为 {len(children)} 个，"
                    f"超过工作记忆硬上限 {MAX_COWAN_CHILDREN} 个，请做更高阶抽象归纳",
                )
            for idx, child in enumerate(children):
                walk_node(child, f"{path}.children[{idx}]", depth + 1)

    for idx, lens in enumerate(lenses):
        lpath = f"{mpath}.lenses[{idx}]"
        if not isinstance(lens, dict):
            report.add_error("SCHEMA_MINDMAP", lpath, "lens 必须是对象")
            continue
        for req in ("id", "label", "focus"):
            if not _is_non_empty_str(lens.get(req)):
                report.add_error("SCHEMA_MINDMAP", f"{lpath}.{req}", f"lens.{req} 不能为空")
        root = lens.get("root")
        walk_node(root, f"{lpath}.root", 0)
        if isinstance(root, dict):
            kids = root.get("children")
            min_kids = 1 if is_external_clean else 2
            if not isinstance(kids, list) or len(kids) < min_kids:
                report.add_error("SCHEMA_MINDMAP", f"{lpath}.root.children", f"导图根节点至少需要 {min_kids} 个一级分支")

    return stats


def _validate_socratic_reflexes(
    reflexes: Any,
    evidence_ids: set[str],
    report: LintReport,
) -> int:
    spath = "$.socratic_reflexes"
    if not isinstance(reflexes, list) or not reflexes:
        report.add_error("SCHEMA_SOCRATIC", spath, "socratic_reflexes 若提供则必须是非空数组")
        return 0
    if len(reflexes) > 4:
        report.add_error("SCHEMA_SOCRATIC", spath, "socratic_reflexes 最多不超过 4 条（严守首屏认知克制）")
    valid = 0
    for idx, item in enumerate(reflexes):
        ipath = f"{spath}[{idx}]"
        if not isinstance(item, dict):
            report.add_error("SCHEMA_SOCRATIC", ipath, "socratic_reflex 项必须是对象")
            continue
        q = item.get("q")
        a = item.get("a")
        if not _is_non_empty_str(q):
            report.add_error("SCHEMA_SOCRATIC", f"{ipath}.q", "socratic_reflex.q 不能为空")
        if not _is_non_empty_str(a):
            report.add_error("SCHEMA_SOCRATIC", f"{ipath}.a", "socratic_reflex.a 不能为空")
        else:
            alen = count_non_ws(a)
            if alen > MAX_SOCRATIC_ANSWER_CHARS:
                report.add_error(
                    "LINT_SOCRATIC_LEN",
                    f"{ipath}.a",
                    f"灵魂追问字数门禁拦截：直答 a 为 {alen} 字，超过硬上限 {MAX_SOCRATIC_ANSWER_CHARS} 字",
                )
            else:
                valid += 1
        _check_anchor_ref(item.get("anchor_id"), evidence_ids, f"{ipath}.anchor_id", "socratic_reflex", report)
        if item.get("internal_only") is not None and not isinstance(item.get("internal_only"), bool):
            report.add_error("SCHEMA_SOCRATIC", f"{ipath}.internal_only", "internal_only 必须是布尔值")
    return valid


def _ngram_overlap_ratio(short_text: str, long_text: str) -> float:
    """计算大屏文字与口播台词的字面 2-gram 重合率（用于 Mayer 视听去冗余门禁）。"""
    s = re.sub(r"[\s，。！？；：、,.!?;:·—\-()（）【】《》\"'“”]+", "", short_text or "")
    l = re.sub(r"[\s，。！？；：、,.!?;:·—\-()（）【】《》\"'“”]+", "", long_text or "")
    if len(s) < 2 or len(l) < 2:
        return 0.0
    s_grams = [s[i : i + 2] for i in range(len(s) - 1)]
    l_set = {l[i : i + 2] for i in range(len(l) - 1)}
    hits = sum(1 for g in s_grams if g in l_set)
    return hits / len(s_grams)


def eval_dupont_sandbox_snapshot(
    ds: dict[str, Any],
    overrides: dict[str, Any] | None = None,
) -> dict[str, float]:
    """用白名单 AST 计算 dupont_sandbox 在默认参数或 demo_overrides 下的完整指标快照。"""
    env: dict[str, float] = {}
    input_specs: dict[str, dict[str, Any]] = {}
    for inp in ds.get("inputs", []):
        if isinstance(inp, dict) and isinstance(inp.get("id"), str) and isinstance(inp.get("default"), (int, float)):
            iid = inp["id"]
            env[iid] = float(inp["default"])
            input_specs[iid] = inp

    if isinstance(overrides, dict):
        for k, v in overrides.items():
            if k not in input_specs:
                raise FormulaError(f"demo_overrides 引用了未定义的沙盘输入变量: {k}")
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                raise FormulaError(f"demo_overrides.{k} 必须是数值")
            spec = input_specs[k]
            lo, hi = float(spec["min"]), float(spec["max"])
            if not (lo - 1e-6 <= float(v) <= hi + 1e-6):
                raise FormulaError(f"demo_overrides.{k}={v} 超出滑块允许区间 [{lo}, {hi}]")
            env[k] = float(v)

    for met in ds.get("metrics", []):
        if isinstance(met, dict) and isinstance(met.get("id"), str) and isinstance(met.get("formula"), str):
            env[met["id"]] = float(validate_and_eval_formula(met["formula"], env, allow_bool_ops=False))
    return env


def _format_metric_value(val: float, fmt: str, unit: str) -> str:
    sign = "+" if val > 0 else ""
    if fmt == "currency":
        if "万" in (unit or ""):
            return f"{sign}¥{val:.2f}万"
        return f"{sign}¥{round(val):,}{unit or ''}"
    if fmt == "percent":
        return f"{val:.1f}{unit or '%'}"
    if fmt == "integer":
        return f"{round(val):,}{unit or ''}"
    return f"{val:.2f}{unit or ''}"


def _validate_director_walkthrough(
    dw: Any,
    evidence_ids: set[str],
    audio_turn_texts: dict[str, str],
    strict: bool,
    report: LintReport,
    primary_canvas: Any = None,
    schema_version: str = "1.0",
) -> dict[str, Any]:
    dpath = "$.director_walkthrough"
    stats = {"beats": 0, "max_stage_chars": 0, "avg_stage_chars": 0.0, "max_overlap_ratio": 0.0}
    if not isinstance(dw, dict):
        report.add_error("SCHEMA_DIRECTOR", dpath, "director_walkthrough 必须是对象")
        return stats
    for req in ("title", "presenter_name", "presenter_role"):
        if not _is_non_empty_str(dw.get(req)):
            report.add_error("SCHEMA_DIRECTOR", f"{dpath}.{req}", f"director_walkthrough.{req} 不能为空")

    beats = dw.get("beats")
    if not isinstance(beats, list) or not (MIN_DIRECTOR_BEATS <= len(beats) <= MAX_DIRECTOR_BEATS):
        report.add_error(
            "SCHEMA_DIRECTOR",
            f"{dpath}.beats",
            f"总监带讲台必须包含 {MIN_DIRECTOR_BEATS}–{MAX_DIRECTOR_BEATS} 幕黄金节奏",
        )
        return stats

    stats["beats"] = len(beats)
    stage_char_counts: list[int] = []
    max_overlap = 0.0
    has_risk_beat = False
    dupont_sb = primary_canvas.get("dupont_sandbox") if isinstance(primary_canvas, dict) else None

    for idx, beat in enumerate(beats):
        bpath = f"{dpath}.beats[{idx}]"
        if not isinstance(beat, dict):
            report.add_error("SCHEMA_DIRECTOR", bpath, "beat 必须是对象")
            continue

        # AST 沙盘与分镜 KPI 自动计算 / 严格一致性校验门禁
        overrides = beat.get("demo_overrides") if beat.get("demo_overrides") is not None else beat.get("sandbox_demo")
        focal_mid = beat.get("focal_metric_id")
        if overrides is not None:
            if not isinstance(overrides, dict) or not overrides:
                report.add_error("SCHEMA_DIRECTOR", f"{bpath}.demo_overrides", "demo_overrides / sandbox_demo 必须是非空对象")
            elif isinstance(dupont_sb, dict):
                try:
                    demo_env = eval_dupont_sandbox_snapshot(dupont_sb, overrides)
                    metrics_by_id = {
                        m["id"]: m
                        for m in dupont_sb.get("metrics", [])
                        if isinstance(m, dict) and isinstance(m.get("id"), str)
                    }
                    target_mid = focal_mid
                    if target_mid is not None and target_mid not in metrics_by_id:
                        report.add_error(
                            "LINT_DEMO_KPI_MISMATCH",
                            f"{bpath}.focal_metric_id",
                            f"AST 一致性门禁拦截：focal_metric_id '{target_mid}' 未在 dupont_sandbox.metrics 中定义",
                        )
                        target_mid = None
                    if target_mid is None:
                        # 智能从 focal_caption 推断绑定的沙盘指标（例如包含“现金安全垫”或“净利”）
                        cap_txt = str(beat.get("focal_caption") or "")
                        for mid, mobj in metrics_by_id.items():
                            mlbl = str(mobj.get("label") or "")
                            core_lbl = re.sub(r"（.*?）|\(.*?\)|全周期|项目|生产", "", mlbl).strip()
                            if (mlbl and mlbl in cap_txt) or (len(core_lbl) >= 2 and core_lbl in cap_txt):
                                target_mid = mid
                                break
                    if target_mid and target_mid in demo_env:
                        expected_val = demo_env[target_mid]
                        mobj = metrics_by_id[target_mid]
                        raw_kpi = str(beat.get("focal_kpi") or "").strip()
                        if raw_kpi.lower() == "auto":
                            beat["focal_kpi"] = _format_metric_value(
                                expected_val,
                                str(mobj.get("format") or "number"),
                                str(mobj.get("unit") or ""),
                            )
                        else:
                            num_match = re.search(r"([+-]?\d+(?:\.\d+)?)", raw_kpi.replace(",", ""))
                            if num_match:
                                token = num_match.group(1)
                                parsed_num = float(token)
                                has_sign = token.startswith(("+", "-"))
                                diff = abs(parsed_num - expected_val) if has_sign else abs(abs(parsed_num) - abs(expected_val))
                                if diff > 0.06:
                                    report.add_error(
                                        "LINT_DEMO_KPI_MISMATCH",
                                        f"{bpath}.focal_kpi",
                                        f"AST 沙盘与分镜 KPI 打架拦截：指标 '{target_mid}' 在 demo 参数下 AST 实算为 {expected_val:.2f}，"
                                        f"但 focal_kpi 写为 '{raw_kpi}'（偏差 {diff:.2f}）",
                                    )
                except FormulaError as exc:
                    report.add_error("LINT_DEMO_KPI_MISMATCH", f"{bpath}.demo_overrides", f"AST 压测参数校验失败：{exc}")

        for req in ("id", "label", "slide_headline", "focal_kpi", "focal_caption"):
            if not _is_non_empty_str(beat.get(req)):
                report.add_error("SCHEMA_DIRECTOR", f"{bpath}.{req}", f"beat.{req} 不能为空")
        if beat.get("beat_type") not in ALLOWED_BEAT_TYPES:
            report.add_error("SCHEMA_DIRECTOR", f"{bpath}.beat_type", f"beat_type 必须是 {sorted(ALLOWED_BEAT_TYPES)} 之一")
        elif beat.get("beat_type") == "risk":
            has_risk_beat = True
        if beat.get("target_view") not in ALLOWED_BEAT_VIEWS:
            report.add_error("SCHEMA_DIRECTOR", f"{bpath}.target_view", f"target_view 必须是 {sorted(ALLOWED_BEAT_VIEWS)} 之一")

        exec_note = beat.get("executive_note")
        if exec_note is not None:
            if not _is_non_empty_str(exec_note):
                report.add_error("SCHEMA_DIRECTOR", f"{bpath}.executive_note", "executive_note 若提供则不能为空字符串")
            elif count_non_ws(exec_note) > MAX_EXECUTIVE_NOTE_CHARS:
                report.add_error(
                    "LINT_MAYER_STAGE",
                    f"{bpath}.executive_note",
                    f"总监静音手记过长（{count_non_ws(exec_note)} 字 > {MAX_EXECUTIVE_NOTE_CHARS} 字），请精炼为 1–2 句点拨",
                )
        elif schema_version in {"1.2", "1.3", "1.4", "1.5", "1.5.1", "1.6"}:
            report.add_error(
                "SCHEMA_DIRECTOR",
                f"{bpath}.executive_note",
                f"Brief IR v{schema_version} 必填 beat.executive_note（静音速刷模式下的 1–2 句总监手记）",
            )

        qqid = beat.get("quiz_question_id")
        if qqid is not None:
            if not _is_non_empty_str(qqid):
                report.add_error("SCHEMA_DIRECTOR", f"{bpath}.quiz_question_id", "quiz_question_id 不能为空字符串")
            elif isinstance(primary_canvas, dict) and isinstance(primary_canvas.get("quiz_gate"), dict):
                qids = {
                    q.get("id")
                    for q in (primary_canvas["quiz_gate"].get("questions") or [])
                    if isinstance(q, dict)
                }
                if qids and qqid not in qids:
                    report.add_error(
                        "SCHEMA_DIRECTOR",
                        f"{bpath}.quiz_question_id",
                        f"quiz_question_id '{qqid}' 在 primary_canvas.quiz_gate.questions 中不存在",
                    )

        # Mayer 视听去冗余门禁 1：舞台屏幕可见字数 <= 65 字（headline <= 45 字）
        hl_len = count_non_ws(beat.get("slide_headline", ""))
        kpi_len = count_non_ws(beat.get("focal_kpi", ""))
        total_stage = hl_len + kpi_len
        stage_char_counts.append(total_stage)
        if total_stage > stats["max_stage_chars"]:
            stats["max_stage_chars"] = total_stage

        if hl_len > MAX_MAYER_HEADLINE_CHARS or total_stage > MAX_MAYER_STAGE_CHARS:
            report.add_error(
                "LINT_MAYER_STAGE",
                f"{bpath}.slide_headline",
                f"Mayer 去冗余门禁拦截：第 {idx + 1} 幕大屏标题 {hl_len} 字 + 核心数字 {kpi_len} 字 = {total_stage} 字，"
                f"超过硬上限（标题 ≤{MAX_MAYER_HEADLINE_CHARS} 字、合计 ≤{MAX_MAYER_STAGE_CHARS} 字），请删除念稿长句",
            )

        # 绑定 turn_ids 核查 + 字面重合度检测
        tids = beat.get("turn_ids")
        if not isinstance(tids, list) or not tids:
            report.add_error("SCHEMA_DIRECTOR", f"{bpath}.turn_ids", "beat.turn_ids 必须绑定至少 1 句音频台词 id")
        elif audio_turn_texts:
            bound_texts: list[str] = []
            for tid in tids:
                if not _is_non_empty_str(tid) or tid not in audio_turn_texts:
                    report.add_error(
                        "LINT_AUDIO_GROUNDING",
                        f"{bpath}.turn_ids",
                        f"总监分镜引用了不存在的音频台词 turn_id: '{tid}'",
                    )
                else:
                    bound_texts.append(audio_turn_texts[tid])
            if bound_texts and _is_non_empty_str(beat.get("slide_headline")):
                ratio = _ngram_overlap_ratio(beat["slide_headline"], " ".join(bound_texts))
                if ratio > max_overlap:
                    max_overlap = ratio
                if ratio > MAX_MAYER_OVERLAP_RATIO:
                    msg = (
                        f"Mayer 视听冗余告警：第 {idx + 1} 幕大屏文案与口播逐字稿 2-gram 重合率达 {round(ratio * 100, 1)}% "
                        f"（上限 {int(MAX_MAYER_OVERLAP_RATIO * 100)}%），屏幕应只留锚点结论，让耳朵听潜台词"
                    )
                    if strict:
                        report.add_error("LINT_MAYER_REDUNDANCY", f"{bpath}.slide_headline", msg)
                    else:
                        report.add_warning("LINT_MAYER_REDUNDANCY", f"{bpath}.slide_headline", msg)

        if beat.get("anchor_id") is not None:
            _check_anchor_ref(beat.get("anchor_id"), evidence_ids, f"{bpath}.anchor_id", "director_walkthrough.beat", report)

        t_spots = beat.get("turn_spotlights")
        if t_spots is not None:
            if not isinstance(t_spots, list):
                report.add_error("SCHEMA_DIRECTOR", f"{bpath}.turn_spotlights", "turn_spotlights 必须是数组")
            else:
                for tsi, tsp in enumerate(t_spots):
                    tsp_path = f"{bpath}.turn_spotlights[{tsi}]"
                    if not isinstance(tsp, dict):
                        report.add_error("SCHEMA_DIRECTOR", tsp_path, "turn_spotlight 必须是对象")
                        continue
                    for req in ("turn_id", "selector"):
                        if not _is_non_empty_str(tsp.get(req)):
                            report.add_error("SCHEMA_DIRECTOR", f"{tsp_path}.{req}", f"turn_spotlight.{req} 不能为空")
                    if audio_turn_texts and _is_non_empty_str(tsp.get("turn_id")) and tsp["turn_id"] not in audio_turn_texts:
                        report.add_error(
                            "LINT_AUDIO_GROUNDING",
                            f"{tsp_path}.turn_id",
                            f"turn_spotlights 引用了不存在的音频台词 turn_id: '{tsp['turn_id']}'",
                        )

    if not has_risk_beat:
        report.add_error("LINT_REDTEAM_BEAT", f"{dpath}.beats", "对抗红队门禁拦截：director_walkthrough 必须包含至少 1 幕 risk 掀风险底牌环节")

    stats["avg_stage_chars"] = round(sum(stage_char_counts) / len(stage_char_counts), 1) if stage_char_counts else 0.0
    stats["max_overlap_ratio"] = round(max_overlap, 3)
    return stats


def _compute_cognitive_profiler(
    ir: dict[str, Any],
    report: LintReport,
    l0_words: int,
    schema_hook_len: int,
    glossary_count: int,
    mindmap_stats: dict[str, Any],
    mayer_stats: dict[str, Any],
    evidence_count: int,
    tier_counts: dict[str, int],
    audio_stats: dict[str, Any] | None,
) -> dict[str, Any]:
    """计算 6 维认知负荷体检仪评分（0–100 分）。"""
    err_codes = {e.code for e in report.errors}
    dims: list[dict[str, Any]] = []

    # 1. TTFI 首屏脉冲负荷 (20)
    ttfi_score = 20
    if any(c in err_codes for c in ("LINT_BUDGET_VERDICT", "LINT_BUDGET_DELTA", "LINT_BUDGET_ACTIONS", "LINT_TTFI_HOOK")):
        ttfi_score -= 10
    if l0_words > 140:
        ttfi_score -= 3
    elif l0_words > 115:
        ttfi_score -= 1
    if schema_hook_len > 36:
        ttfi_score -= 1
    ttfi_score = max(0, ttfi_score)
    dims.append({
        "id": "ttfi",
        "name": "1. 首屏脉冲负荷（TTFI Gate）",
        "score": ttfi_score,
        "max_score": 20,
        "note": f"L0 共 {l0_words} 字、生活类比锚点 {schema_hook_len} 字，首屏预计 {max(8, round(l0_words / 7.5))} 秒建图。",
    })

    # 2. Cowan 4-组块密度 (20)
    cowan_score = 20
    if "LINT_COWAN_CHUNK" in err_codes or "LINT_COWAN_LENSES" in err_codes:
        cowan_score -= 12
    scent_ratio = (
        mindmap_stats["scent_nodes"] / max(1, mindmap_stats["total_nodes"] - mindmap_stats["lenses"])
        if mindmap_stats["total_nodes"] > mindmap_stats["lenses"]
        else 0.0
    )
    if scent_ratio < 0.7:
        cowan_score -= 3
    cowan_score = max(0, cowan_score)
    dims.append({
        "id": "cowan",
        "name": "2. Cowan 4-组块密度（Chunk Gate）",
        "score": cowan_score,
        "max_score": 20,
        "note": f"{mindmap_stats['lenses']} 套视角树重投影，单父节点最大子节点 {mindmap_stats['max_branch_children']}/4，信息气味覆盖 {round(scent_ratio * 100)}%。",
    })

    # 3. 行话护盾覆盖 (15)
    jargon_score = 15
    if "LINT_JARGON_SHIELD" in err_codes:
        jargon_score = 4
    elif glossary_count == 3:
        jargon_score = 13
    elif glossary_count == 4:
        jargon_score = 14
    dims.append({
        "id": "jargon",
        "name": "3. 行话护盾覆盖（Inline X-Ray）",
        "score": jargon_score,
        "max_score": 15,
        "note": f"内置 {glossary_count} 个专业术语原位大白话解码（零跳出悬停/轻点即看）。",
    })

    # 4. Mayer 视听去冗余 (15)
    mayer_score = 15
    if "LINT_MAYER_STAGE" in err_codes or "LINT_MAYER_REDUNDANCY" in err_codes:
        mayer_score -= 8
    elif mayer_stats["avg_stage_chars"] > 42:
        mayer_score -= 2
    elif mayer_stats["max_overlap_ratio"] > 0.55:
        mayer_score -= 1
    mayer_score = max(0, mayer_score)
    dims.append({
        "id": "mayer",
        "name": "4. Mayer 视听去冗余（Spotlight Gate）",
        "score": mayer_score,
        "max_score": 15,
        "note": f"{mayer_stats['beats']} 幕总监分镜，大屏均字数 {mayer_stats['avg_stage_chars']} 字，视听最高重合率 {round(mayer_stats['max_overlap_ratio'] * 100, 1)}%。",
    })

    # 5. 100% 实证溯源与 AST 数表一致 (15)
    prov_score = 15 if "LINT_GROUNDING_MISSING" not in err_codes and "LINT_AUDIO_GROUNDING" not in err_codes and "LINT_DEMO_KPI_MISMATCH" not in err_codes else 3
    if evidence_count < 4:
        prov_score = max(0, prov_score - 2)
    dims.append({
        "id": "provenance",
        "name": "5. 100% 实证溯源（Provenance Gate）",
        "score": prov_score,
        "max_score": 15,
        "note": f"共索引 {evidence_count} 条 L3 实名原文锚点，全部跨层引用 100% 命中无悬空。",
    })

    # 6. 对抗红队与母型匹配 (15)
    adv_score = 15
    if any(c in err_codes for c in ("LINT_REDTEAM_MIN_OBJECTIONS", "LINT_REDTEAM_ALL_GREEN", "LINT_REDTEAM_BEAT", "LINT_AUDIO_DEBATE")):
        adv_score -= 9
    if tier_counts.get("assumption_red", 0) == 0:
        adv_score -= 2
    if audio_stats and audio_stats.get("challenger_ratio_pct", 0) < 30:
        adv_score -= 1
    adv_score = max(0, adv_score)
    chal_pct = audio_stats.get("challenger_ratio_pct", 0) if audio_stats else 0
    dims.append({
        "id": "adversarial",
        "name": "6. 对抗红队与母型匹配（Cognitive Fit）",
        "score": adv_score,
        "max_score": 15,
        "note": f"专属母型 {ir.get('meta', {}).get('archetype', '?')}；红队暴露 {tier_counts.get('assumption_red', 0)} 条高危假设，音频挑战方占比 {chal_pct}%。",
    })

    total = sum(d["score"] for d in dims)
    grade = "S · 10x 标杆级" if total >= 95 else ("A · 高管即读级" if total >= 85 else ("B · 合格可交付" if total >= 75 else "C · 需减负返工"))
    return {"total_score": total, "grade": grade, "dimensions": dims}


# ============================
# 离线单文件活体 HTML 编译器
# ============================


def _safe_json_for_script(data: Any) -> str:
    """将对象序列化为可安全嵌入 <script> 标签的 JSON 字符串，防范 </script> 注入。"""
    raw = json.dumps(data, ensure_ascii=False, indent=None)
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def render_living_html(
    ir: dict[str, Any],
    stats: dict[str, Any],
    audio_data_uri: str | None = None,
    audio_manifest: dict[str, Any] | None = None,
) -> str:
    """编译出 100% 离线自包含、零 CDN、零 eval 的活体决策简报 HTML（支持 v0.2 内嵌通勤音频）。"""
    title = html.escape(ir["meta"]["title"])
    subtitle = html.escape(ir["meta"]["subtitle"])
    kind_label = "商业拍板决策简报" if ir["meta"]["kind"] == "decision" else "认知风控速通简报"
    ver_label = f"v{ir.get('schema_version', '0.2')}"
    payload = _safe_json_for_script(
        {
            "ir": ir,
            "stats": stats,
            "audio": {
                "data_uri": audio_data_uri,
                "manifest": audio_manifest,
            }
            if audio_data_uri and audio_manifest
            else None,
        }
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} · Brief IR {ver_label} 活体简报</title>
  <style>
    :root {{
      --bg: #f6f4ef;
      --bg-subtle: #eeeae1;
      --surface: #ffffff;
      --surface-elevated: #fcfbf8;
      --border: #e2dcd0;
      --border-strong: #cfc7b8;
      --text: #181715;
      --text-secondary: #534e47;
      --text-muted: #7a7369;
      --accent: #1d3f72;
      --accent-soft: #eaf0f9;
      --accent-border: #bfd0ea;
      --green: #146c43;
      --green-bg: #ebf7f0;
      --green-border: #b6e0c7;
      --amber: #9a5b08;
      --amber-bg: #fdf6e7;
      --amber-border: #edd39a;
      --red: #a61e22;
      --red-bg: #fdf0f0;
      --red-border: #efc1c2;
      --shadow-sm: 0 1px 2px rgba(24, 23, 21, 0.05);
      --shadow-md: 0 8px 24px rgba(24, 23, 21, 0.08);
      --shadow-lg: 0 16px 40px rgba(24, 23, 21, 0.16);
      --radius-sm: 8px;
      --radius-md: 12px;
      --radius-lg: 16px;
      --font-sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", "Segoe UI", sans-serif;
      --font-serif: "Songti SC", "Noto Serif CJK SC", "Source Han Serif SC", Georgia, serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}

    html[data-theme="dark"] {{
      --bg: #0f1217;
      --bg-subtle: #161b23;
      --surface: #181e27;
      --surface-elevated: #1e2632;
      --border: #2a3342;
      --border-strong: #3a4659;
      --text: #f0f3f7;
      --text-secondary: #b7c0ce;
      --text-muted: #8490a3;
      --accent: #7da8f5;
      --accent-soft: #1a2740;
      --accent-border: #2f4a78;
      --green: #5ad197;
      --green-bg: #12291f;
      --green-border: #23533d;
      --amber: #f2be5c;
      --amber-bg: #2d220f;
      --amber-border: #5c4319;
      --red: #f27c7e;
      --red-bg: #2f1517;
      --red-border: #63282b;
      --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.25);
      --shadow-md: 0 10px 28px rgba(0, 0, 0, 0.36);
      --shadow-lg: 0 20px 48px rgba(0, 0, 0, 0.52);
    }}

    * {{
      box-sizing: border-box;
    }}

    html, body {{
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-sans);
      line-height: 1.65;
      -webkit-font-smoothing: antialiased;
      overflow-x: hidden;
    }}

    button, input, textarea {{
      font-family: inherit;
      color: inherit;
    }}

    .app-shell {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 0 24px 72px;
    }}

    /* 顶部认知账单头 */
    .masthead {{
      position: sticky;
      top: 0;
      z-index: 30;
      background: color-mix(in srgb, var(--bg) 92%, transparent);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      margin: 0 -24px 20px;
      padding: 16px 24px 14px;
    }}

    .masthead-inner {{
      max-width: 1132px;
      margin: 0 auto;
    }}

    .masthead-top {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 16px;
      flex-wrap: wrap;
    }}

    .brand-col {{
      min-width: 0;
      flex: 1 1 440px;
    }}

    .eyebrow-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 6px;
      flex-wrap: wrap;
    }}

    .kind-pill {{
      display: inline-flex;
      align-items: center;
      padding: 2px 10px;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.04em;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      border: 1px solid var(--accent-border);
    }}

    .meta-stamp {{
      font-size: 12px;
      color: var(--text-muted);
      font-family: var(--font-mono);
    }}

    .doc-title {{
      margin: 0;
      font-family: var(--font-serif);
      font-size: 24px;
      line-height: 1.28;
      letter-spacing: -0.01em;
      font-weight: 700;
    }}

    .doc-subtitle {{
      margin: 4px 0 0;
      font-size: 13.5px;
      color: var(--text-secondary);
    }}

    .controls-col {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }}

    .role-switcher {{
      display: inline-flex;
      align-items: center;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 3px;
      gap: 2px;
      box-shadow: var(--shadow-sm);
    }}

    .role-btn {{
      border: none;
      background: transparent;
      padding: 6px 13px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 500;
      color: var(--text-secondary);
      cursor: pointer;
      transition: background 0.16s ease, color 0.16s ease;
      white-space: nowrap;
    }}

    .role-btn.active {{
      background: var(--accent);
      color: #ffffff;
    }}

    html[data-theme="dark"] .role-btn.active {{
      color: #0b1220;
      font-weight: 600;
    }}

    .theme-btn {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      border-radius: 999px;
      padding: 7px 13px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      box-shadow: var(--shadow-sm);
      transition: border-color 0.15s ease, color 0.15s ease;
      white-space: nowrap;
    }}

    .theme-btn:hover {{
      border-color: var(--border-strong);
      color: var(--text);
    }}

    /* 认知账单指标条 */
    .budget-strip {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 10px;
      margin-top: 14px;
      padding-top: 12px;
      border-top: 1px dashed var(--border);
    }}

    .budget-cell {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 8px 12px;
      min-width: 0;
    }}

    .budget-label {{
      font-size: 11px;
      color: var(--text-muted);
      letter-spacing: 0.02em;
      display: block;
    }}

    .budget-val {{
      font-size: 15px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      color: var(--text);
      margin-top: 2px;
      display: flex;
      align-items: baseline;
      gap: 6px;
      flex-wrap: wrap;
    }}

    .budget-sub {{
      font-size: 11.5px;
      font-weight: 500;
      color: var(--text-muted);
    }}

    .tier-mini {{
      display: inline-flex;
      gap: 8px;
      font-size: 13px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }}

    /* 视角聚焦条 + L0-L3 导航 */
    .zoom-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 18px;
    }}

    .zoom-tabs {{
      display: inline-flex;
      gap: 6px;
      flex-wrap: wrap;
      background: var(--bg-subtle);
      padding: 4px;
      border-radius: var(--radius-md);
      border: 1px solid var(--border);
    }}

    .zoom-tab {{
      border: none;
      background: transparent;
      padding: 8px 16px;
      border-radius: var(--radius-sm);
      font-size: 13.5px;
      font-weight: 600;
      color: var(--text-secondary);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      transition: all 0.16s ease;
    }}

    .zoom-tab:hover {{
      color: var(--text);
    }}

    .zoom-tab.active {{
      background: var(--surface);
      color: var(--accent);
      box-shadow: var(--shadow-sm);
    }}

    .zoom-code {{
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 1px 6px;
      border-radius: 5px;
      background: var(--bg-subtle);
      color: var(--text-muted);
    }}

    .zoom-tab.active .zoom-code {{
      background: var(--accent-soft);
      color: var(--accent);
    }}

    .role-focus-banner {{
      font-size: 12.5px;
      color: var(--text-secondary);
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 6px 14px;
      max-width: 100%;
    }}

    .role-focus-banner strong {{
      color: var(--accent);
    }}

    /* 面板通用样式 */
    .zoom-panel {{
      display: none;
      animation: fadeSlide 0.18s ease-out;
    }}

    .zoom-panel.active {{
      display: block;
    }}

    @keyframes fadeSlide {{
      from {{ opacity: 0; transform: translateY(4px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}

    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 22px 24px;
      box-shadow: var(--shadow-sm);
      margin-bottom: 18px;
    }}

    .section-head {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      margin-bottom: 14px;
      flex-wrap: wrap;
    }}

    .section-title {{
      margin: 0;
      font-size: 17px;
      font-weight: 700;
      letter-spacing: -0.01em;
    }}

    .section-desc {{
      margin: 4px 0 0;
      font-size: 13.5px;
      color: var(--text-secondary);
    }}

    /* L0 15秒脉冲 */
    .pulse-grid {{
      display: grid;
      grid-template-columns: 1.15fr 1fr;
      gap: 16px;
      margin-bottom: 18px;
    }}

    .verdict-card {{
      background: var(--surface);
      border: 1px solid var(--accent-border);
      border-left: 4px solid var(--accent);
      border-radius: var(--radius-lg);
      padding: 22px 24px;
      box-shadow: var(--shadow-sm);
    }}

    .delta-card {{
      background: var(--surface-elevated);
      border: 1px solid var(--amber-border);
      border-left: 4px solid var(--amber);
      border-radius: var(--radius-lg);
      padding: 22px 24px;
      box-shadow: var(--shadow-sm);
    }}

    .card-kicker {{
      font-size: 11.5px;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--text-muted);
      margin-bottom: 8px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}

    .verdict-text {{
      margin: 0;
      font-family: var(--font-serif);
      font-size: 21px;
      line-height: 1.48;
      font-weight: 700;
      color: var(--text);
    }}

    .delta-text {{
      margin: 0;
      font-size: 15.5px;
      line-height: 1.65;
      color: var(--text);
    }}

    .role-tip-line {{
      margin-top: 12px;
      padding-top: 10px;
      border-top: 1px dashed var(--border);
      font-size: 12.5px;
      color: var(--text-secondary);
    }}

    .action-list {{
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .action-item {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface-elevated);
      transition: border-color 0.15s ease, background 0.15s ease;
    }}

    .action-item.role-match {{
      border-color: var(--accent-border);
      background: color-mix(in srgb, var(--accent-soft) 32%, var(--surface));
    }}

    .action-item.role-dim {{
      opacity: 0.72;
    }}

    .action-top {{
      display: flex;
      align-items: flex-start;
      gap: 12px;
      justify-content: space-between;
      flex-wrap: wrap;
    }}

    .action-check-wrap {{
      display: flex;
      align-items: flex-start;
      gap: 10px;
      flex: 1 1 360px;
      cursor: pointer;
    }}

    .action-check-wrap input[type="checkbox"] {{
      width: 17px;
      height: 17px;
      margin-top: 4px;
      accent-color: var(--accent);
      cursor: pointer;
      flex-shrink: 0;
    }}

    .action-text {{
      font-size: 14.5px;
      font-weight: 500;
      color: var(--text);
    }}

    .action-controls {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}

    .badge {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 11.5px;
      font-weight: 600;
      padding: 2px 9px;
      border-radius: 999px;
      white-space: nowrap;
      border: 1px solid transparent;
    }}

    .badge-high, .badge-critical, .badge-red {{
      background: var(--red-bg);
      color: var(--red);
      border-color: var(--red-border);
    }}

    .badge-medium, .badge-amber {{
      background: var(--amber-bg);
      color: var(--amber);
      border-color: var(--amber-border);
    }}

    .badge-low, .badge-green {{
      background: var(--green-bg);
      color: var(--green);
      border-color: var(--green-border);
    }}

    .badge-neutral {{
      background: var(--bg-subtle);
      color: var(--text-secondary);
      border-color: var(--border);
    }}

    .stance-select {{
      border: 1px solid var(--border);
      background: var(--surface);
      border-radius: 8px;
      padding: 4px 8px;
      font-size: 12px;
      color: var(--text);
      cursor: pointer;
    }}

    .action-note-input {{
      width: 100%;
      margin-top: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      border-radius: 8px;
      padding: 7px 11px;
      font-size: 12.5px;
    }}

    .action-note-input:focus {{
      outline: 2px solid var(--accent-border);
      border-color: var(--accent);
    }}

    .reply-toolbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-top: 16px;
      padding-top: 14px;
      border-top: 1px solid var(--border);
      flex-wrap: wrap;
    }}

    .primary-btn {{
      border: none;
      background: var(--accent);
      color: #ffffff;
      border-radius: var(--radius-sm);
      padding: 9px 16px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      transition: opacity 0.15s ease;
      white-space: nowrap;
      flex-shrink: 0;
    }}

    html[data-theme="dark"] .primary-btn {{
      color: #0b1220;
    }}

    .primary-btn:hover {{
      opacity: 0.92;
    }}

    .ghost-btn {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      border-radius: var(--radius-sm);
      padding: 7px 12px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
    }}

    .ghost-btn:hover {{
      border-color: var(--border-strong);
      color: var(--text);
    }}

    .copy-feedback {{
      font-size: 12.5px;
      color: var(--green);
      font-weight: 600;
    }}

    .reply-preview {{
      margin-top: 12px;
      padding: 12px 14px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      font-family: var(--font-mono);
      font-size: 12px;
      white-space: pre-wrap;
      color: var(--text-secondary);
      display: none;
    }}

    .reply-preview.visible {{
      display: block;
    }}

    /* L1 · Sandbox 沙盘 */
    .sandbox-layout {{
      display: grid;
      grid-template-columns: 1.05fr 1fr;
      gap: 20px;
      align-items: start;
    }}

    .slider-group {{
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}

    .slider-row {{
      padding: 12px 14px;
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      background: var(--surface-elevated);
    }}

    .slider-head {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
      margin-bottom: 8px;
    }}

    .slider-label {{
      font-size: 13.5px;
      font-weight: 600;
    }}

    .slider-value {{
      font-family: var(--font-mono);
      font-size: 14px;
      font-weight: 700;
      color: var(--accent);
      font-variant-numeric: tabular-nums;
    }}

    .slider-input {{
      width: 100%;
      accent-color: var(--accent);
      cursor: pointer;
    }}

    .slider-scale {{
      display: flex;
      justify-content: space-between;
      font-size: 11px;
      color: var(--text-muted);
      margin-top: 2px;
      font-variant-numeric: tabular-nums;
    }}

    .slider-hint {{
      font-size: 11.5px;
      color: var(--text-muted);
      margin-top: 5px;
    }}

    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 14px;
    }}

    .kpi-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface-elevated);
    }}

    .kpi-card.highlight {{
      border-color: var(--accent-border);
      background: color-mix(in srgb, var(--accent-soft) 45%, var(--surface));
    }}

    .kpi-label {{
      font-size: 12px;
      color: var(--text-muted);
    }}

    .kpi-val {{
      font-size: 23px;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      margin-top: 4px;
      letter-spacing: -0.02em;
    }}

    .verdict-banner {{
      border-radius: var(--radius-md);
      padding: 14px 16px;
      border: 1px solid var(--border);
      margin-bottom: 12px;
    }}

    .verdict-banner.status-go {{
      background: var(--green-bg);
      border-color: var(--green-border);
      color: var(--green);
    }}

    .verdict-banner.status-warn {{
      background: var(--amber-bg);
      border-color: var(--amber-border);
      color: var(--amber);
    }}

    .verdict-banner.status-stop {{
      background: var(--red-bg);
      border-color: var(--red-border);
      color: var(--red);
    }}

    .verdict-banner-title {{
      font-weight: 700;
      font-size: 14px;
      margin-bottom: 4px;
    }}

    .verdict-banner-msg {{
      font-size: 13px;
      color: var(--text);
    }}

    .sandbox-role-note {{
      font-size: 13px;
      color: var(--text-secondary);
      padding: 10px 14px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      border-left: 3px solid var(--accent);
    }}

    /* L1 · Flow Map 链路雷区图 */
    .flow-track {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}

    .flow-node {{
      text-align: left;
      border: 1px solid var(--border);
      border-top: 3px solid var(--border-strong);
      border-radius: var(--radius-md);
      background: var(--surface-elevated);
      padding: 14px 14px 12px;
      cursor: pointer;
      transition: transform 0.14s ease, border-color 0.14s ease, box-shadow 0.14s ease;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}

    .flow-node:hover {{
      transform: translateY(-2px);
      box-shadow: var(--shadow-sm);
    }}

    .flow-node.risk-critical {{ border-top-color: var(--red); }}
    .flow-node.risk-high {{ border-top-color: #d9480f; }}
    .flow-node.risk-medium {{ border-top-color: var(--amber); }}
    .flow-node.risk-low {{ border-top-color: var(--green); }}

    .flow-node.selected {{
      border-color: var(--accent);
      box-shadow: 0 0 0 2px var(--accent-soft);
      background: var(--surface);
    }}

    .flow-node.role-dim {{
      opacity: 0.7;
    }}

    .flow-step {{
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--text-muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 6px;
    }}

    .flow-label {{
      font-size: 14.5px;
      font-weight: 700;
      color: var(--text);
    }}

    .flow-summary {{
      font-size: 12.5px;
      color: var(--text-secondary);
      line-height: 1.5;
    }}

    .flow-detail-box {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 16px 18px;
      background: var(--surface-elevated);
    }}

    .flow-detail-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 8px;
    }}

    .flow-detail-title {{
      font-size: 15.5px;
      font-weight: 700;
    }}

    .flow-detail-risk {{
      font-size: 13.5px;
      color: var(--text);
      margin: 8px 0 12px;
      padding: 10px 12px;
      border-radius: var(--radius-sm);
      background: var(--surface);
      border-left: 3px solid var(--red);
    }}

    /* L1 · Quiz Gate 盲区反测卡 */
    .quiz-progress {{
      font-size: 12.5px;
      color: var(--text-secondary);
      font-family: var(--font-mono);
    }}

    .quiz-list {{
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}

    .quiz-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 16px 18px;
      background: var(--surface-elevated);
    }}

    .quiz-card.answered-right {{
      border-color: var(--green-border);
      background: color-mix(in srgb, var(--green-bg) 55%, var(--surface));
    }}

    .quiz-card.answered-wrong {{
      border-color: var(--red-border);
      background: color-mix(in srgb, var(--red-bg) 45%, var(--surface));
    }}

    .quiz-q {{
      font-size: 14.5px;
      font-weight: 700;
      margin-bottom: 12px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px;
    }}

    .quiz-options {{
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}

    .quiz-opt-btn {{
      text-align: left;
      border: 1px solid var(--border);
      background: var(--surface);
      border-radius: var(--radius-sm);
      padding: 10px 13px;
      font-size: 13.5px;
      cursor: pointer;
      transition: border-color 0.14s ease, background 0.14s ease;
    }}

    .quiz-opt-btn:hover {{
      border-color: var(--accent);
    }}

    .quiz-opt-btn.opt-correct {{
      border-color: var(--green);
      background: var(--green-bg);
      color: var(--green);
      font-weight: 600;
    }}

    .quiz-opt-btn.opt-wrong {{
      border-color: var(--red);
      background: var(--red-bg);
      color: var(--red);
      font-weight: 600;
    }}

    .quiz-feedback {{
      margin-top: 12px;
      padding: 12px 14px;
      border-radius: var(--radius-sm);
      background: var(--surface);
      border: 1px solid var(--border);
      font-size: 13.5px;
    }}

    .quiz-collapsed-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 13.5px;
      color: var(--green);
      font-weight: 600;
    }}

    /* L2 · 红队与三色标 */
    .objections-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }}

    .objection-card {{
      border: 1px solid var(--red-border);
      border-left: 4px solid var(--red);
      border-radius: var(--radius-md);
      padding: 16px 18px;
      background: var(--surface);
    }}

    .objection-card.role-dim {{
      opacity: 0.72;
    }}

    .objection-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
      margin-bottom: 8px;
    }}

    .objection-title {{
      font-size: 15px;
      font-weight: 700;
      color: var(--text);
    }}

    .objection-detail {{
      font-size: 13.5px;
      color: var(--text-secondary);
      margin-bottom: 10px;
    }}

    .objection-mitigation {{
      font-size: 13px;
      padding: 9px 11px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
      color: var(--text);
    }}

    .slop-box {{
      border: 1px dashed var(--border-strong);
      border-radius: var(--radius-md);
      padding: 14px 16px;
      background: var(--surface-elevated);
      margin-bottom: 18px;
    }}

    .slop-list {{
      margin: 8px 0 0;
      padding-left: 18px;
      font-size: 13px;
      color: var(--text-secondary);
    }}

    .filter-bar {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }}

    .filter-pill {{
      border: 1px solid var(--border);
      background: var(--surface);
      padding: 6px 13px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      color: var(--text-secondary);
    }}

    .filter-pill.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #ffffff;
    }}

    html[data-theme="dark"] .filter-pill.active {{
      color: #0b1220;
    }}

    .claims-list {{
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .claim-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 15px 18px;
      background: var(--surface);
    }}

    .claim-card.tier-assumption_red {{ border-left: 4px solid var(--red); }}
    .claim-card.tier-external_amber {{ border-left: 4px solid var(--amber); }}
    .claim-card.tier-firsthand_green {{ border-left: 4px solid var(--green); }}
    .claim-card.role-dim {{ opacity: 0.7; }}

    .claim-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 8px;
    }}

    .claim-stmt {{
      font-size: 14.5px;
      font-weight: 600;
      color: var(--text);
      margin-bottom: 8px;
    }}

    .claim-challenge {{
      font-size: 13px;
      color: var(--text-secondary);
      padding: 8px 11px;
      border-radius: var(--radius-sm);
      background: var(--bg-subtle);
    }}

    .anchor-btn {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      border: 1px solid var(--accent-border);
      background: var(--accent-soft);
      color: var(--accent);
      border-radius: 6px;
      padding: 4px 10px;
      font-size: 12px;
      font-weight: 600;
      font-family: var(--font-mono);
      cursor: pointer;
    }}

    .anchor-btn:hover {{
      filter: brightness(0.95);
    }}

    /* L3 · 证据库 */
    .search-input {{
      width: 100%;
      max-width: 420px;
      border: 1px solid var(--border);
      background: var(--surface);
      border-radius: var(--radius-sm);
      padding: 9px 13px;
      font-size: 13.5px;
      margin-bottom: 14px;
    }}

    .evidence-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 14px;
    }}

    .evidence-card {{
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 16px 18px;
      background: var(--surface);
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}

    .evidence-meta {{
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--text-muted);
      word-break: break-all;
    }}

    .evidence-excerpt {{
      margin: 0;
      padding: 10px 12px;
      border-left: 3px solid var(--accent-border);
      background: var(--bg-subtle);
      border-radius: 0 8px 8px 0;
      font-size: 13px;
      color: var(--text);
    }}

    .evidence-note {{
      font-size: 12.5px;
      color: var(--text-secondary);
    }}

    /* 右侧原文溯源抽屉 */
    .drawer-backdrop {{
      position: fixed;
      inset: 0;
      background: rgba(15, 18, 23, 0.45);
      z-index: 60;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease;
    }}

    .drawer-backdrop.open {{
      opacity: 1;
      pointer-events: auto;
    }}

    .evidence-drawer {{
      position: fixed;
      top: 0;
      right: 0;
      width: min(480px, 94vw);
      height: 100vh;
      background: var(--surface);
      border-left: 1px solid var(--border);
      box-shadow: var(--shadow-lg);
      z-index: 70;
      transform: translateX(100%);
      transition: transform 0.22s ease;
      display: flex;
      flex-direction: column;
    }}

    .evidence-drawer.open {{
      transform: translateX(0);
    }}

    .drawer-header {{
      padding: 18px 20px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }}

    .drawer-body {{
      padding: 20px;
      overflow-y: auto;
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}

    .drawer-field-label {{
      font-size: 11.5px;
      font-weight: 700;
      color: var(--text-muted);
      letter-spacing: 0.04em;
      text-transform: uppercase;
      margin-bottom: 4px;
    }}

    .drawer-file-pill {{
      font-family: var(--font-mono);
      font-size: 12px;
      padding: 8px 10px;
      border-radius: 8px;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      word-break: break-all;
    }}

    .footer-bar {{
      margin-top: 32px;
      padding-top: 16px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--text-muted);
    }}

    /* v0.2 通勤音频播放器（精简紧凑，默认收起逐字稿保首屏呼吸感） */
    .audio-dock {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 10px 14px;
      margin-bottom: 14px;
      box-shadow: var(--shadow-sm);
    }}

    .audio-bar {{
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }}

    .audio-play-btn {{
      width: 34px;
      height: 34px;
      border-radius: 999px;
      border: none;
      background: var(--accent);
      color: #ffffff;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }}

    html[data-theme="dark"] .audio-play-btn {{
      color: #0b1220;
    }}

    .audio-meta-inline {{
      display: flex;
      flex-direction: column;
      min-width: 140px;
      max-width: 240px;
    }}

    .audio-title-sm {{
      font-size: 12.5px;
      font-weight: 700;
      color: var(--text);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}

    .audio-time-sm {{
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--text-muted);
      font-variant-numeric: tabular-nums;
    }}

    .audio-seek-wrap {{
      flex: 1 1 200px;
      display: flex;
      align-items: center;
      min-width: 140px;
    }}

    .audio-seek {{
      width: 100%;
      accent-color: var(--accent);
      cursor: pointer;
    }}

    .speed-group {{
      display: inline-flex;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 2px;
      gap: 2px;
      flex-shrink: 0;
    }}

    .speed-btn {{
      border: none;
      background: transparent;
      padding: 3px 8px;
      border-radius: 999px;
      font-family: var(--font-mono);
      font-size: 11.5px;
      font-weight: 600;
      color: var(--text-secondary);
      cursor: pointer;
    }}

    .speed-btn.active {{
      background: var(--accent);
      color: #ffffff;
    }}

    html[data-theme="dark"] .speed-btn.active {{
      color: #0b1220;
    }}

    .audio-chapters {{
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px dashed var(--border);
    }}

    .chapter-chip {{
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      color: var(--text-secondary);
      border-radius: 999px;
      padding: 3px 10px;
      font-size: 11.5px;
      font-weight: 500;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      transition: border-color 0.14s ease, background 0.14s ease;
    }}

    .chapter-chip:hover {{
      border-color: var(--accent-border);
      color: var(--text);
    }}

    .chapter-chip.active {{
      background: var(--accent-soft);
      border-color: var(--accent-border);
      color: var(--accent);
      font-weight: 600;
    }}

    .chapter-ts {{
      font-family: var(--font-mono);
      font-size: 10.5px;
      opacity: 0.78;
    }}

    .transcript-panel {{
      display: none;
      margin-top: 10px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
      max-height: 300px;
      overflow-y: auto;
    }}

    .transcript-panel.open {{
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}

    .turn-row {{
      border: 1px solid var(--border);
      border-left: 3px solid var(--accent-border);
      border-radius: var(--radius-sm);
      padding: 9px 12px;
      background: var(--surface-elevated);
      cursor: pointer;
      transition: border-color 0.14s ease, background 0.14s ease;
    }}

    .turn-row.is-challenger {{
      border-left-color: var(--red-border);
    }}

    .turn-row:hover {{
      border-color: var(--border-strong);
    }}

    .turn-row.active {{
      border-color: var(--accent);
      background: color-mix(in srgb, var(--accent-soft) 55%, var(--surface));
    }}

    .turn-row.is-challenger.active {{
      border-color: var(--red);
      background: color-mix(in srgb, var(--red-bg) 55%, var(--surface));
    }}

    .turn-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 4px;
    }}

    .turn-speaker {{
      font-size: 12px;
      font-weight: 700;
      color: var(--accent);
    }}

    .turn-row.is-challenger .turn-speaker {{
      color: var(--red);
    }}

    .turn-text {{
      font-size: 13px;
      line-height: 1.55;
      color: var(--text);
    }}

    @media (max-width: 920px) {{
      .budget-strip {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}
      .pulse-grid,
      .sandbox-layout {{
        grid-template-columns: 1fr;
      }}
    }}

    @media (max-width: 560px) {{
      .app-shell {{
        padding: 0 14px 56px;
      }}
      .masthead {{
        margin: 0 -14px 16px;
        padding: 14px 14px 12px;
      }}
      .doc-title {{
        font-size: 20px;
      }}
      .kpi-grid {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
  <div class="app-shell">
    <header class="masthead">
      <div class="masthead-inner">
        <div class="masthead-top">
          <div class="brand-col">
            <div class="eyebrow-row">
              <span class="kind-pill">{kind_label}</span>
              <span class="meta-stamp" id="meta-stamp">Brief IR v0.1</span>
            </div>
            <h1 class="doc-title">{title}</h1>
            <p class="doc-subtitle">{subtitle}</p>
          </div>
          <div class="controls-col">
            <div class="role-switcher" id="role-switcher" role="tablist" aria-label="读者角色视角切换"></div>
            <button type="button" class="theme-btn" id="theme-toggle" aria-label="切换明暗主题">暗色模式</button>
          </div>
        </div>
        <div class="budget-strip" id="budget-strip"></div>
      </div>
    </header>

    <section id="audio-dock-slot" aria-label="双人通勤音频简报"></section>

    <nav class="zoom-bar" aria-label="L0至L3语义变焦导航">
      <div class="zoom-tabs" id="zoom-tabs">
        <button type="button" class="zoom-tab active" data-zoom="l0"><span class="zoom-code">L0</span> 15秒脉冲</button>
        <button type="button" class="zoom-tab" data-zoom="l1"><span class="zoom-code">L1</span> 可操纵心智模型</button>
        <button type="button" class="zoom-tab" data-zoom="l2"><span class="zoom-code">L2</span> 红队与三色标</button>
        <button type="button" class="zoom-tab" data-zoom="l3"><span class="zoom-code">L3</span> 底层证据库</button>
      </div>
      <div class="role-focus-banner" id="role-focus-banner"></div>
    </nav>

    <main>
      <section class="zoom-panel active" id="panel-l0" aria-label="L0 15秒脉冲"></section>
      <section class="zoom-panel" id="panel-l1" aria-label="L1 可操纵心智模型"></section>
      <section class="zoom-panel" id="panel-l2" aria-label="L2 独立红队预审与三色标"></section>
      <section class="zoom-panel" id="panel-l3" aria-label="L3 底层证据库"></section>
    </main>

    <footer class="footer-bar">
      <span>认知压缩实验室 · Brief IR {ver_label} 离线单文件活体简报（零外链 / 零 eval）</span>
      <span>快捷键：1–4 切换 L0–L3 · / 检索 L3 证据 · Esc 关闭原文抽屉</span>
    </footer>
  </div>

  <div class="drawer-backdrop" id="drawer-backdrop"></div>
  <aside class="evidence-drawer" id="evidence-drawer" aria-hidden="true" aria-label="L3 原文溯源抽屉">
    <div class="drawer-header">
      <div>
        <span class="badge badge-neutral" id="drawer-anchor-id">ANCHOR</span>
        <div style="font-weight:700;font-size:15.5px;margin-top:4px;" id="drawer-title">原文证据核验</div>
      </div>
      <button type="button" class="ghost-btn" id="drawer-close">关闭</button>
    </div>
    <div class="drawer-body" id="drawer-body"></div>
  </aside>

  <script id="brief-ir-payload" type="application/json">{payload}</script>
  <script>
    (function () {{
      "use strict";

      const PAYLOAD = JSON.parse(document.getElementById("brief-ir-payload").textContent);
      const IR = PAYLOAD.ir;
      const STATS = PAYLOAD.stats;
      const AUDIO_PACK = PAYLOAD.audio || null;

      const EVIDENCE_MAP = new Map();
      (IR.l3_evidence_index || []).forEach((ev) => EVIDENCE_MAP.set(ev.id, ev));

      const state = {{
        zoom: "l0",
        role: IR.meta.roles[0].id,
        claimFilter: "all",
        evidenceQuery: "",
        selectedFlowNodeId:
          IR.l1_mental_model && IR.l1_mental_model.flow_map && IR.l1_mental_model.flow_map.nodes.length
            ? IR.l1_mental_model.flow_map.nodes[0].id
            : null,
        sandboxValues: {{}},
        actionDecisions: {{}},
        quizAnswers: {{}},
        quizExpandedRight: {{}},
        audioTranscriptOpen: false,
        audioRate: 1.0,
        activeTurnId: null,
        activeChapterId: null,
      }};

      if (IR.l1_mental_model && IR.l1_mental_model.sandbox) {{
        IR.l1_mental_model.sandbox.inputs.forEach((inp) => {{
          state.sandboxValues[inp.id] = Number(inp.default);
        }});
      }}

      (IR.l0_pulse.actions || []).forEach((act) => {{
        state.actionDecisions[act.id] = {{
          checked: act.urgency === "high",
          stance: act.urgency === "high" ? "同意执行" : "纳入跟踪",
          note: "",
        }};
      }});

      /* =======================================================
         安全递归下降表达式求值器（严禁 eval / Function）
         支持: 数字、变量、()、+ - * /、> >= < <= == !=、
               and/or/not、true/false、min/max/round/abs
         ======================================================= */
      const SAFE_FUNCS = {{
        min: (...args) => Math.min(...args),
        max: (...args) => Math.max(...args),
        abs: (x) => Math.abs(x),
        round: (x, d) => {{
          if (d === undefined) return Math.round(x);
          const factor = Math.pow(10, Math.trunc(d));
          return Math.round(x * factor) / factor;
        }},
      }};

      function tokenizeExpr(expr) {{
        const tokens = [];
        let i = 0;
        const n = expr.length;
        while (i < n) {{
          const ch = expr[i];
          if (/\\s/.test(ch)) {{
            i++;
            continue;
          }}
          if (/[0-9.]/.test(ch)) {{
            let start = i;
            let dotCount = 0;
            while (i < n && /[0-9.]/.test(expr[i])) {{
              if (expr[i] === ".") dotCount++;
              i++;
            }}
            if (dotCount > 1) throw new Error("Invalid number");
            tokens.push({{ type: "num", val: parseFloat(expr.slice(start, i)) }});
            continue;
          }}
          if (/[a-zA-Z_]/.test(ch)) {{
            let start = i;
            while (i < n && /[a-zA-Z0-9_]/.test(expr[i])) i++;
            const word = expr.slice(start, i);
            const low = word.toLowerCase();
            if (low === "and" || low === "or" || low === "not") {{
              tokens.push({{ type: "op", val: low }});
            }} else if (low === "true" || low === "false") {{
              tokens.push({{ type: "bool", val: low === "true" }});
            }} else {{
              tokens.push({{ type: "ident", val: word }});
            }}
            continue;
          }}
          const two = expr.slice(i, i + 2);
          if ([">=", "<=", "==", "!="].includes(two)) {{
            tokens.push({{ type: "op", val: two }});
            i += 2;
            continue;
          }}
          if (["+", "-", "*", "/", "(", ")", ",", ">", "<"].includes(ch)) {{
            tokens.push({{ type: ch === "(" || ch === ")" || ch === "," ? ch : "op", val: ch }});
            i++;
            continue;
          }}
          throw new Error("Unsupported token: " + ch);
        }}
        tokens.push({{ type: "eof", val: "" }});
        return tokens;
      }}

      function evalSafeExpr(expr, env) {{
        const tokens = tokenizeExpr(expr);
        let pos = 0;
        const peek = () => tokens[pos];
        const consume = () => tokens[pos++];

        function parseOr() {{
          let left = parseAnd();
          while (peek().type === "op" && peek().val === "or") {{
            consume();
            const right = parseAnd();
            left = Boolean(left) || Boolean(right);
          }}
          return left;
        }}

        function parseAnd() {{
          let left = parseNot();
          while (peek().type === "op" && peek().val === "and") {{
            consume();
            const right = parseNot();
            left = Boolean(left) && Boolean(right);
          }}
          return left;
        }}

        function parseNot() {{
          if (peek().type === "op" && peek().val === "not") {{
            consume();
            return !Boolean(parseNot());
          }}
          return parseCompare();
        }}

        function parseCompare() {{
          let left = parseAdd();
          while (peek().type === "op" && [">", ">=", "<", "<=", "==", "!="].includes(peek().val)) {{
            const op = consume().val;
            const right = parseAdd();
            const l = Number(left);
            const r = Number(right);
            if (op === ">") left = l > r;
            else if (op === ">=") left = l >= r;
            else if (op === "<") left = l < r;
            else if (op === "<=") left = l <= r;
            else if (op === "==") left = l === r;
            else if (op === "!=") left = l !== r;
          }}
          return left;
        }}

        function parseAdd() {{
          let left = parseMul();
          while (peek().type === "op" && (peek().val === "+" || peek().val === "-")) {{
            const op = consume().val;
            const right = parseMul();
            left = op === "+" ? Number(left) + Number(right) : Number(left) - Number(right);
          }}
          return left;
        }}

        function parseMul() {{
          let left = parseUnary();
          while (peek().type === "op" && (peek().val === "*" || peek().val === "/")) {{
            const op = consume().val;
            const right = parseUnary();
            if (op === "*") left = Number(left) * Number(right);
            else left = Number(right) === 0 ? 0 : Number(left) / Number(right);
          }}
          return left;
        }}

        function parseUnary() {{
          if (peek().type === "op" && (peek().val === "+" || peek().val === "-")) {{
            const op = consume().val;
            const v = Number(parseUnary());
            return op === "-" ? -v : v;
          }}
          return parsePrimary();
        }}

        function parsePrimary() {{
          const tok = peek();
          if (tok.type === "num") {{
            consume();
            return tok.val;
          }}
          if (tok.type === "bool") {{
            consume();
            return tok.val;
          }}
          if (tok.type === "ident") {{
            consume();
            if (peek().type === "(") {{
              consume();
              const fn = SAFE_FUNCS[tok.val];
              if (!fn) throw new Error("Disallowed function: " + tok.val);
              const args = [];
              if (peek().type !== ")") {{
                args.push(Number(parseOr()));
                while (peek().type === ",") {{
                  consume();
                  args.push(Number(parseOr()));
                }}
              }}
              if (peek().type !== ")") throw new Error("Expected )");
              consume();
              return fn(...args);
            }}
            if (!(tok.val in env)) throw new Error("Unknown var: " + tok.val);
            return Number(env[tok.val]);
          }}
          if (tok.type === "(") {{
            consume();
            const val = parseOr();
            if (peek().type !== ")") throw new Error("Expected )");
            consume();
            return val;
          }}
          throw new Error("Unexpected token: " + tok.val);
        }}

        const res = parseOr();
        if (peek().type !== "eof") throw new Error("Trailing token");
        return res;
      }}

      /* ===================== 工具函数 ===================== */
      function esc(str) {{
        return String(str ?? "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
      }}

      function fmtNum(val, format, unit) {{
        const num = Number(val);
        if (!Number.isFinite(num)) return "—";
        if (format === "currency") {{
          if (unit && unit.includes("万")) {{
            return "¥" + num.toFixed(2) + " " + unit;
          }}
          return "¥" + Math.round(num).toLocaleString("zh-CN") + (unit ? " " + unit : "");
        }}
        if (format === "percent") {{
          return num.toFixed(1) + (unit || "%");
        }}
        if (format === "integer") {{
          return Math.round(num).toLocaleString("zh-CN") + (unit ? " " + unit : "");
        }}
        return (Math.round(num * 100) / 100).toLocaleString("zh-CN") + (unit ? " " + unit : "");
      }}

      function tierMeta(tier) {{
        if (tier === "firsthand_green") return {{ icon: "🟢", label: "一手实证", cls: "badge-green" }};
        if (tier === "external_amber") return {{ icon: "🟡", label: "外部核验", cls: "badge-amber" }};
        return {{ icon: "🔴", label: "高危假设", cls: "badge-red" }};
      }}

      function riskMeta(level) {{
        if (level === "critical") return {{ label: "致命红线", cls: "badge-critical" }};
        if (level === "high") return {{ label: "高危雷区", cls: "badge-high" }};
        if (level === "medium") return {{ label: "中度约束", cls: "badge-medium" }};
        return {{ label: "安全可控", cls: "badge-low" }};
      }}

      function urgencyMeta(u) {{
        if (u === "high") return {{ label: "立即拍板", cls: "badge-high" }};
        if (u === "medium") return {{ label: "近期推进", cls: "badge-medium" }};
        return {{ label: "观察储备", cls: "badge-low" }};
      }}

      function isRoleMatch(roles) {{
        return !roles || !roles.length || roles.includes(state.role);
      }}

      function getCurrentRoleObj() {{
        return IR.meta.roles.find((r) => r.id === state.role) || IR.meta.roles[0];
      }}

      /* ===================== 顶部账单与角色切换 ===================== */
      function renderHeader() {{
        const verTag = "Brief IR v" + (IR.schema_version || "0.2");
        document.getElementById("meta-stamp").textContent =
          verTag + " · " + IR.meta.generated_at + " · " + IR.meta.source_files.length + " 份源文档";

        const roleHost = document.getElementById("role-switcher");
        roleHost.innerHTML = IR.meta.roles
          .map(
            (r) =>
              `<button type="button" class="role-btn ${{r.id === state.role ? "active" : ""}}" data-role="${{esc(r.id)}}">${{esc(r.label)}}</button>`
          )
          .join("");

        const tc = STATS.tier_counts || {{}};
        document.getElementById("budget-strip").innerHTML = `
          <div class="budget-cell">
            <span class="budget-label">原稿语料规模</span>
            <span class="budget-val">${{STATS.source_words.toLocaleString("zh-CN")}} <span class="budget-sub">字</span></span>
          </div>
          <div class="budget-cell">
            <span class="budget-label">L0 脉冲速读</span>
            <span class="budget-val">约 ${{STATS.l0_read_seconds}} 秒 <span class="budget-sub">(${{STATS.l0_words}} 字)</span></span>
          </div>
          <div class="budget-cell">
            <span class="budget-label">认知压缩率</span>
            <span class="budget-val">${{STATS.compression_ratio.toFixed(2)}}% <span class="budget-sub">直达结论</span></span>
          </div>
          <div class="budget-cell">
            <span class="budget-label">红队拦掉噪音</span>
            <span class="budget-val">${{STATS.slop_cut_words.toLocaleString("zh-CN")}} <span class="budget-sub">字冗余</span></span>
          </div>
          <div class="budget-cell">
            <span class="budget-label">L2 三色信任分布</span>
            <span class="budget-val">
              <span class="tier-mini">
                <span style="color:var(--green)">🟢 ${{tc.firsthand_green || 0}}</span>
                <span style="color:var(--amber)">🟡 ${{tc.external_amber || 0}}</span>
                <span style="color:var(--red)">🔴 ${{tc.assumption_red || 0}}</span>
              </span>
            </span>
          </div>
        `;

        const roleObj = getCurrentRoleObj();
        document.getElementById("role-focus-banner").innerHTML =
          `当前视角：<strong>${{esc(roleObj.label)}}</strong> — ${{esc(roleObj.focus)}}`;
      }}

      /* ===================== v0.2 通勤音频播放器 ===================== */
      function fmtClock(sec) {{
        const s = Math.max(0, Math.floor(Number(sec) || 0));
        const mm = String(Math.floor(s / 60)).padStart(2, "0");
        const ss = String(s % 60).padStart(2, "0");
        return mm + ":" + ss;
      }}

      function initAudioDock() {{
        const slot = document.getElementById("audio-dock-slot");
        if (!slot || !AUDIO_PACK || !AUDIO_PACK.data_uri || !AUDIO_PACK.manifest) {{
          if (slot) slot.innerHTML = "";
          return;
        }}
        const mf = AUDIO_PACK.manifest;
        const primarySpeakerId = mf.speakers && mf.speakers.length ? mf.speakers[0].id : "";
        const speakerNameMap = new Map();
        (mf.speakers || []).forEach((s) => speakerNameMap.set(s.id, s));
        const totalSec = Math.round((mf.duration_ms || 0) / 1000);

        const chaptersHtml = (mf.chapters || [])
          .map(
            (ch) => `
              <button type="button" class="chapter-chip" data-audio-chapter="${{esc(ch.id)}}" data-start-ms="${{ch.start_ms}}" data-linked-layer="${{esc(ch.linked_layer)}}">
                <span>${{esc(ch.title)}}</span>
                <span class="chapter-ts">${{fmtClock(ch.start_ms / 1000)}}</span>
              </button>
            `
          )
          .join("");

        const turnsHtml = (mf.turns || [])
          .map((t) => {{
            const sp = speakerNameMap.get(t.speaker) || {{ name: t.speaker, role: "" }};
            const isChallenger = t.speaker !== primarySpeakerId;
            const anchorHtml = t.anchor_id
              ? `<button type="button" class="anchor-btn" data-anchor-id="${{esc(t.anchor_id)}}">原文 · ${{esc(t.anchor_id)}}</button>`
              : "";
            return `
              <div class="turn-row ${{isChallenger ? "is-challenger" : ""}}" data-turn-id="${{esc(t.id)}}" data-start-ms="${{t.start_ms}}" data-chapter-id="${{esc(t.chapter_id)}}">
                <div class="turn-head">
                  <span class="turn-speaker">${{esc(sp.name)}} <span style="font-weight:400;color:var(--text-muted);">· ${{fmtClock(t.start_ms / 1000)}}</span></span>
                  ${{anchorHtml}}
                </div>
                <div class="turn-text">${{esc(t.text)}}</div>
              </div>
            `;
          }})
          .join("");

        slot.innerHTML = `
          <div class="audio-dock" id="audio-dock">
            <audio id="brief-audio" preload="metadata" src="${{AUDIO_PACK.data_uri}}"></audio>
            <div class="audio-bar">
              <button type="button" class="audio-play-btn" id="audio-play-btn" aria-label="播放或暂停通勤音频">▶</button>
              <div class="audio-meta-inline">
                <span class="audio-title-sm" title="${{esc(mf.title)}}">🎧 ${{esc(mf.title)}}</span>
                <span class="audio-time-sm"><span id="audio-cur-time">00:00</span> / <span id="audio-total-time">${{fmtClock(totalSec)}}</span></span>
              </div>
              <div class="audio-seek-wrap">
                <input type="range" id="audio-seek" class="audio-seek" min="0" max="${{Math.max(1, Math.round((mf.duration_ms || 1000) / 1000))}}" step="0.1" value="0" aria-label="音频播放进度条" />
              </div>
              <div class="speed-group" role="group" aria-label="播放倍速切换">
                <button type="button" class="speed-btn active" data-audio-rate="1">1.0x</button>
                <button type="button" class="speed-btn" data-audio-rate="1.25">1.25x</button>
                <button type="button" class="speed-btn" data-audio-rate="1.5">1.5x</button>
                <button type="button" class="speed-btn" data-audio-rate="2">2.0x</button>
              </div>
              <button type="button" class="ghost-btn" id="audio-transcript-toggle" aria-expanded="false">双人逐字稿 (${{(mf.turns || []).length}}句)</button>
            </div>
            <div class="audio-chapters" id="audio-chapters">
              <span style="font-size:11.5px;color:var(--text-muted);margin-right:2px;">章节跳听：</span>
              ${{chaptersHtml}}
            </div>
            <div class="transcript-panel" id="audio-transcript-panel">${{turnsHtml}}</div>
          </div>
        `;

        const audioEl = document.getElementById("brief-audio");
        const playBtn = document.getElementById("audio-play-btn");
        const seekEl = document.getElementById("audio-seek");
        const curEl = document.getElementById("audio-cur-time");
        const totEl = document.getElementById("audio-total-time");

        function syncAudioHighlight(curSec) {{
          const ms = Math.round(curSec * 1000);
          let activeTurn = null;
          for (const t of mf.turns || []) {{
            if (ms >= t.start_ms && ms <= t.end_ms + 300) {{
              activeTurn = t;
            }}
          }}
          if (activeTurn && activeTurn.id !== state.activeTurnId) {{
            state.activeTurnId = activeTurn.id;
            document.querySelectorAll(".turn-row").forEach((row) => {{
              row.classList.toggle("active", row.dataset.turnId === activeTurn.id);
            }});
            const panel = document.getElementById("audio-transcript-panel");
            const activeRow = panel && panel.querySelector(`.turn-row[data-turn-id="${{activeTurn.id}}"]`);
            if (panel && state.audioTranscriptOpen && activeRow) {{
              const targetTop = activeRow.offsetTop - panel.offsetTop - 40;
              panel.scrollTo({{ top: Math.max(0, targetTop), behavior: "smooth" }});
            }}
          }}
          let activeCh = activeTurn ? activeTurn.chapter_id : null;
          if (!activeCh) {{
            for (const ch of mf.chapters || []) {{
              if (ms >= ch.start_ms && ms <= ch.end_ms + 400) activeCh = ch.id;
            }}
          }}
          if (activeCh && activeCh !== state.activeChapterId) {{
            state.activeChapterId = activeCh;
            document.querySelectorAll(".chapter-chip").forEach((chip) => {{
              chip.classList.toggle("active", chip.dataset.audioChapter === activeCh);
            }});
          }}
        }}

        audioEl.addEventListener("loadedmetadata", () => {{
          if (Number.isFinite(audioEl.duration) && audioEl.duration > 0) {{
            seekEl.max = String(audioEl.duration);
            totEl.textContent = fmtClock(audioEl.duration);
          }}
        }});

        audioEl.addEventListener("play", () => {{
          playBtn.textContent = "❚❚";
        }});
        audioEl.addEventListener("pause", () => {{
          playBtn.textContent = "▶";
        }});
        audioEl.addEventListener("ended", () => {{
          playBtn.textContent = "▶";
        }});
        audioEl.addEventListener("timeupdate", () => {{
          curEl.textContent = fmtClock(audioEl.currentTime);
          seekEl.value = String(audioEl.currentTime);
          syncAudioHighlight(audioEl.currentTime);
        }});

        seekEl.addEventListener("input", () => {{
          const t = Number(seekEl.value);
          audioEl.currentTime = t;
          curEl.textContent = fmtClock(t);
          syncAudioHighlight(t);
        }});

        window.__briefSeekToMs = function (ms, autoPlay) {{
          const targetSec = Math.max(0, Number(ms) / 1000);
          audioEl.currentTime = targetSec;
          curEl.textContent = fmtClock(targetSec);
          seekEl.value = String(targetSec);
          syncAudioHighlight(targetSec);
          if (autoPlay) {{
            const p = audioEl.play();
            if (p && typeof p.catch === "function") p.catch(() => {{}});
          }}
        }};
      }}

      /* ===================== L0 · 15秒脉冲 ===================== */
      function computeSandboxSnapshot() {{
        const sb = IR.l1_mental_model && IR.l1_mental_model.sandbox;
        if (!sb) return null;
        const env = {{ ...state.sandboxValues }};
        const metricsOut = sb.metrics.map((m) => {{
          let val = NaN;
          try {{
            val = Number(evalSafeExpr(m.formula, env));
          }} catch (_e) {{
            val = NaN;
          }}
          env[m.id] = val;
          return {{ ...m, val, formatted: fmtNum(val, m.format, m.unit) }};
        }});
        let matched = sb.verdict_rules[sb.verdict_rules.length - 1];
        for (const rule of sb.verdict_rules) {{
          try {{
            if (Boolean(evalSafeExpr(rule.condition, env))) {{
              matched = rule;
              break;
            }}
          }} catch (_e) {{
            /* skip */
          }}
        }}
        return {{ inputs: sb.inputs, env, metricsOut, matched }};
      }}

      function buildStructuredReply() {{
        const roleObj = getCurrentRoleObj();
        const lines = [
          `## 【拍板决策纪要】${{IR.meta.title}}`,
          `- 决策视角：${{roleObj.label}} | 基准日期：${{IR.meta.generated_at}}`,
          "",
          "### 一、拍板动作与批注",
        ];
        IR.l0_pulse.actions.forEach((act, idx) => {{
          const dec = state.actionDecisions[act.id];
          const mark = dec.checked ? "[已确认]" : "[待定]";
          lines.push(`${{idx + 1}}. ${{mark}} ${{dec.stance}} — ${{act.text}}`);
          if (dec.note && dec.note.trim()) {{
            lines.push(`   - 批注：${{dec.note.trim()}}`);
          }}
        }});

        const snap = computeSandboxSnapshot();
        if (snap) {{
          lines.push("", "### 二、L1 沙盘当前锁定参数与判定");
          const paramPairs = snap.inputs.map((inp) => `${{inp.label}}=${{snap.env[inp.id]}}${{inp.unit}}`);
          lines.push(`- 调参结果：${{paramPairs.join(" ｜ ")}}`);
          const kpiPairs = snap.metricsOut.map((m) => `${{m.label}}=${{m.formatted}}`);
          lines.push(`- 核心测算：${{kpiPairs.join(" ｜ ")}}`);
          if (snap.matched) {{
            const lamp = snap.matched.status === "go" ? "🟢" : snap.matched.status === "warn" ? "🟡" : "🔴";
            lines.push(`- 沙盘判定：${{lamp}} ${{snap.matched.label}}（${{snap.matched.message}}）`);
          }}
        }}
        return lines.join("\\n");
      }}

      function renderL0() {{
        const rv = IR.l0_pulse.role_verdicts && IR.l0_pulse.role_verdicts[state.role];
        const verdictText = rv ? rv.verdict : IR.l0_pulse.verdict;
        const deltaText = rv ? rv.delta : IR.l0_pulse.delta;
        const focusTip = rv && rv.focus_tip ? `<div class="role-tip-line">视角要点：${{esc(rv.focus_tip)}}</div>` : "";

        const actionsHtml = IR.l0_pulse.actions
          .map((act) => {{
            const dec = state.actionDecisions[act.id];
            const um = urgencyMeta(act.urgency);
            const matchCls = isRoleMatch(act.roles) ? "role-match" : "role-dim";
            return `
              <div class="action-item ${{matchCls}}" data-action-id="${{esc(act.id)}}">
                <div class="action-top">
                  <label class="action-check-wrap">
                    <input type="checkbox" class="action-chk" data-action-id="${{esc(act.id)}}" ${{dec.checked ? "checked" : ""}} />
                    <span class="action-text">${{esc(act.text)}}</span>
                  </label>
                  <div class="action-controls">
                    <span class="badge ${{um.cls}}">${{um.label}}</span>
                    <select class="stance-select" data-action-id="${{esc(act.id)}}" aria-label="拍板态度">
                      <option value="同意执行" ${{dec.stance === "同意执行" ? "selected" : ""}}>同意执行</option>
                      <option value="需微调" ${{dec.stance === "需微调" ? "selected" : ""}}>需微调</option>
                      <option value="暂缓观察" ${{dec.stance === "暂缓观察" ? "selected" : ""}}>暂缓观察</option>
                      <option value="纳入跟踪" ${{dec.stance === "纳入跟踪" ? "selected" : ""}}>纳入跟踪</option>
                    </select>
                  </div>
                </div>
                <input
                  type="text"
                  class="action-note-input"
                  data-action-id="${{esc(act.id)}}"
                  value="${{esc(dec.note)}}"
                  placeholder="可选：写一句补充批注（将自动编入结构化拍板回复）..."
                />
              </div>
            `;
          }})
          .join("");

        document.getElementById("panel-l0").innerHTML = `
          <div class="pulse-grid">
            <div class="verdict-card">
              <div class="card-kicker">
                <span>核心裁决 · VERDICT</span>
                <span class="badge badge-neutral">${{esc(getCurrentRoleObj().label)}}</span>
              </div>
              <p class="verdict-text">${{esc(verdictText)}}</p>
              ${{focusTip}}
            </div>
            <div class="delta-card">
              <div class="card-kicker">
                <span>关键变化与直觉纠偏 · DELTA</span>
                <span>红队核验</span>
              </div>
              <p class="delta-text">${{esc(deltaText)}}</p>
            </div>
          </div>

          <div class="card">
            <div class="section-head">
              <div>
                <h2 class="section-title">待拍板与底线动作（硬上限 ≤ 3 条）</h2>
                <p class="section-desc">勾选确认或填写简短批注，点击下方按钮一键生成结构化拍板回复。</p>
              </div>
              <button type="button" class="ghost-btn" data-jump-zoom="l1">进入 L1 心智模型推演 →</button>
            </div>
            <div class="action-list">${{actionsHtml}}</div>
            <div class="reply-toolbar">
              <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
                <button type="button" class="primary-btn" id="copy-reply-btn">一键复制结构化拍板回复</button>
                <button type="button" class="ghost-btn" id="toggle-reply-preview">预览文本</button>
                <span class="copy-feedback" id="copy-feedback" aria-live="polite"></span>
              </div>
              <button type="button" class="ghost-btn" data-jump-zoom="l2">查看红队致命漏洞 (${{STATS.objections_count}}) →</button>
            </div>
            <pre class="reply-preview" id="reply-preview">${{esc(buildStructuredReply())}}</pre>
          </div>
        `;
      }}

      /* ===================== L1 · 可操纵心智模型 ===================== */
      let sandboxMounted = false;

      function initL1Structure() {{
        const l1 = IR.l1_mental_model || {{}};
        const parts = [];

        if (l1.sandbox) {{
          const sb = l1.sandbox;
          const slidersHtml = sb.inputs
            .map((inp) => {{
              const val = state.sandboxValues[inp.id];
              return `
                <div class="slider-row">
                  <div class="slider-head">
                    <label class="slider-label" for="sb-input-${{esc(inp.id)}}">${{esc(inp.label)}}</label>
                    <span class="slider-value" id="sb-val-${{esc(inp.id)}}">${{val}} ${{esc(inp.unit)}}</span>
                  </div>
                  <input
                    id="sb-input-${{esc(inp.id)}}"
                    class="slider-input"
                    type="range"
                    data-sb-id="${{esc(inp.id)}}"
                    min="${{inp.min}}"
                    max="${{inp.max}}"
                    step="${{inp.step}}"
                    value="${{val}}"
                  />
                  <div class="slider-scale">
                    <span>${{inp.min}} ${{esc(inp.unit)}}</span>
                    <span>默认 ${{inp.default}}</span>
                    <span>${{inp.max}} ${{esc(inp.unit)}}</span>
                  </div>
                  ${{inp.hint ? `<div class="slider-hint">${{esc(inp.hint)}}</div>` : ""}}
                </div>
              `;
            }})
            .join("");

          const kpiCardsHtml = sb.metrics
            .map(
              (m) => `
              <div class="kpi-card ${{m.highlight ? "highlight" : ""}}">
                <div class="kpi-label">${{esc(m.label)}}</div>
                <div class="kpi-val" id="sb-metric-${{esc(m.id)}}">—</div>
              </div>
            `
            )
            .join("");

          parts.push(`
            <div class="card" id="l1-sandbox-card">
              <div class="section-head">
                <div>
                  <h2 class="section-title">${{esc(sb.title)}}</h2>
                  <p class="section-desc">${{esc(sb.description)}}</p>
                </div>
                <button type="button" class="ghost-btn" id="sb-reset-btn">恢复默认参数</button>
              </div>
              <div class="sandbox-layout">
                <div class="slider-group">${{slidersHtml}}</div>
                <div>
                  <div class="kpi-grid">${{kpiCardsHtml}}</div>
                  <div class="verdict-banner" id="sb-verdict-banner">
                    <div class="verdict-banner-title" id="sb-verdict-label"></div>
                    <div class="verdict-banner-msg" id="sb-verdict-msg"></div>
                  </div>
                  <div class="sandbox-role-note" id="sb-role-note"></div>
                </div>
              </div>
            </div>
          `);
        }}

        if (l1.flow_map) {{
          parts.push(`<div class="card" id="l1-flowmap-card"></div>`);
        }}

        if (l1.quiz_gate) {{
          parts.push(`<div class="card" id="l1-quiz-card"></div>`);
        }}

        document.getElementById("panel-l1").innerHTML = parts.join("");
        sandboxMounted = Boolean(l1.sandbox);
      }}

      function updateSandboxOutputs() {{
        const sb = IR.l1_mental_model && IR.l1_mental_model.sandbox;
        if (!sb || !sandboxMounted) return;

        const env = {{ ...state.sandboxValues }};
        sb.inputs.forEach((inp) => {{
          const valEl = document.getElementById("sb-val-" + inp.id);
          if (valEl) valEl.textContent = env[inp.id] + (inp.unit ? " " + inp.unit : "");
        }});

        sb.metrics.forEach((m) => {{
          let val = 0;
          try {{
            val = Number(evalSafeExpr(m.formula, env));
          }} catch (_e) {{
            val = NaN;
          }}
          env[m.id] = val;
          const el = document.getElementById("sb-metric-" + m.id);
          if (el) el.textContent = fmtNum(val, m.format, m.unit);
        }});

        let matched = sb.verdict_rules[sb.verdict_rules.length - 1];
        for (const rule of sb.verdict_rules) {{
          try {{
            if (Boolean(evalSafeExpr(rule.condition, env))) {{
              matched = rule;
              break;
            }}
          }} catch (_e) {{
            /* skip invalid rule */
          }}
        }}

        const banner = document.getElementById("sb-verdict-banner");
        const labelEl = document.getElementById("sb-verdict-label");
        const msgEl = document.getElementById("sb-verdict-msg");
        if (banner && matched) {{
          banner.className = "verdict-banner status-" + matched.status;
          const prefix = matched.status === "go" ? "✅ " : matched.status === "warn" ? "⚠️ " : "🛑 ";
          labelEl.textContent = prefix + matched.label;
          msgEl.textContent = matched.message;
        }}

        const roleNoteEl = document.getElementById("sb-role-note");
        if (roleNoteEl) {{
          const note = (sb.role_notes && sb.role_notes[state.role]) || Object.values(sb.role_notes || {{}})[0] || "";
          roleNoteEl.innerHTML = `<strong>${{esc(getCurrentRoleObj().label)}}沙盘指引：</strong>${{esc(note)}}`;
        }}

        const prev = document.getElementById("reply-preview");
        if (prev && prev.classList.contains("visible")) {{
          prev.textContent = buildStructuredReply();
        }}
      }}

      function renderFlowMap() {{
        const fm = IR.l1_mental_model && IR.l1_mental_model.flow_map;
        const host = document.getElementById("l1-flowmap-card");
        if (!fm || !host) return;

        const selected = fm.nodes.find((n) => n.id === state.selectedFlowNodeId) || fm.nodes[0];
        state.selectedFlowNodeId = selected.id;

        const nodesHtml = fm.nodes
          .map((node) => {{
            const rm = riskMeta(node.risk_level);
            const selCls = node.id === selected.id ? "selected" : "";
            const dimCls = isRoleMatch(node.roles) ? "" : "role-dim";
            return `
              <button type="button" class="flow-node risk-${{esc(node.risk_level)}} ${{selCls}} ${{dimCls}}" data-flow-node="${{esc(node.id)}}">
                <span class="flow-step">
                  <span>${{esc(node.step)}}</span>
                  <span class="badge ${{rm.cls}}">${{rm.label}}</span>
                </span>
                <span class="flow-label">${{esc(node.label)}}</span>
                <span class="flow-summary">${{esc(node.summary)}}</span>
              </button>
            `;
          }})
          .join("");

        const selRm = riskMeta(selected.risk_level);
        const anchorsHtml = selected.anchor_ids
          .map((aid) => `<button type="button" class="anchor-btn" data-anchor-id="${{esc(aid)}}">查证原文 · ${{esc(aid)}}</button>`)
          .join(" ");

        host.innerHTML = `
          <div class="section-head">
            <div>
              <h2 class="section-title">${{esc(fm.title)}}</h2>
              <p class="section-desc">${{esc(fm.description)}}</p>
            </div>
            <span class="badge badge-neutral">点击任意节点展开红线解剖</span>
          </div>
          <div class="flow-track">${{nodesHtml}}</div>
          <div class="flow-detail-box" id="flow-detail-box">
            <div class="flow-detail-head">
              <div class="flow-detail-title">${{esc(selected.step)}} · ${{esc(selected.label)}}</div>
              <span class="badge ${{selRm.cls}}">${{selRm.label}}</span>
            </div>
            <div style="font-size:13.5px;color:var(--text-secondary);">${{esc(selected.summary)}}</div>
            <div class="flow-detail-risk"><strong>雷区与约束解析：</strong>${{esc(selected.risk_note)}}</div>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
              <span style="font-size:12px;color:var(--text-muted);">关联证据锚点：</span>
              ${{anchorsHtml}}
            </div>
          </div>
        `;
      }}

      function renderQuizGate() {{
        const qg = IR.l1_mental_model && IR.l1_mental_model.quiz_gate;
        const host = document.getElementById("l1-quiz-card");
        if (!qg || !host) return;

        const total = qg.questions.length;
        let answered = 0;
        let rightCount = 0;
        qg.questions.forEach((q) => {{
          if (state.quizAnswers[q.id] !== undefined) {{
            answered++;
            if (state.quizAnswers[q.id] === q.answer_index) rightCount++;
          }}
        }});

        const qHtml = qg.questions
          .map((q, qIdx) => {{
            const chosen = state.quizAnswers[q.id];
            const isAnswered = chosen !== undefined;
            const isRight = isAnswered && chosen === q.answer_index;
            const expanded = !isRight || Boolean(state.quizExpandedRight[q.id]);

            if (isRight && !expanded) {{
              return `
                <div class="quiz-card answered-right" data-quiz-id="${{esc(q.id)}}">
                  <div class="quiz-collapsed-bar">
                    <span>✅ 第 ${{qIdx + 1}} 题已避坑：${{esc(q.q)}}</span>
                    <div style="display:flex;gap:8px;align-items:center;">
                      <button type="button" class="anchor-btn" data-anchor-id="${{esc(q.anchor_id)}}">原文 · ${{esc(q.anchor_id)}}</button>
                      <button type="button" class="ghost-btn" data-quiz-expand="${{esc(q.id)}}">展开复看</button>
                    </div>
                  </div>
                </div>
              `;
            }}

            const optsHtml = q.options
              .map((opt, oIdx) => {{
                let optCls = "";
                if (isAnswered) {{
                  if (oIdx === q.answer_index) optCls = "opt-correct";
                  else if (oIdx === chosen) optCls = "opt-wrong";
                }}
                return `<button type="button" class="quiz-opt-btn ${{optCls}}" data-quiz-q="${{esc(q.id)}}" data-quiz-opt="${{oIdx}}">${{String.fromCharCode(65 + oIdx)}}. ${{esc(opt)}}</button>`;
              }})
              .join("");

            let feedbackHtml = "";
            if (isAnswered) {{
              if (isRight) {{
                const msg = q.explanation_if_right || q.explanation_if_wrong;
                feedbackHtml = `
                  <div class="quiz-feedback" style="border-color:var(--green-border);">
                    <strong style="color:var(--green);">✅ 判断准确：</strong>${{esc(msg)}}
                    <div style="margin-top:8px;display:flex;gap:8px;align-items:center;">
                      <button type="button" class="anchor-btn" data-anchor-id="${{esc(q.anchor_id)}}">查证原文 · ${{esc(q.anchor_id)}}</button>
                      <button type="button" class="ghost-btn" data-quiz-collapse="${{esc(q.id)}}">收起本题</button>
                    </div>
                  </div>
                `;
              }} else {{
                feedbackHtml = `
                  <div class="quiz-feedback" style="border-color:var(--red-border);">
                    <strong style="color:var(--red);">🚨 命中认知盲区（纠偏）：</strong>${{esc(q.explanation_if_wrong)}}
                    <div style="margin-top:8px;">
                      <button type="button" class="anchor-btn" data-anchor-id="${{esc(q.anchor_id)}}">查证 L3 铁证 · ${{esc(q.anchor_id)}}</button>
                    </div>
                  </div>
                `;
              }}
            }}

            return `
              <div class="quiz-card ${{isAnswered ? (isRight ? "answered-right" : "answered-wrong") : ""}}" data-quiz-id="${{esc(q.id)}}">
                <div class="quiz-q">
                  <span>Q${{qIdx + 1}}. ${{esc(q.q)}}</span>
                  <span class="badge badge-neutral">${{isAnswered ? (isRight ? "已掌握" : "已纠偏") : "待作答"}}</span>
                </div>
                <div class="quiz-options">${{optsHtml}}</div>
                ${{feedbackHtml}}
              </div>
            `;
          }})
          .join("");

        host.innerHTML = `
          <div class="section-head">
            <div>
              <h2 class="section-title">${{esc(qg.title)}}</h2>
              <p class="section-desc">${{esc(qg.description)}}</p>
            </div>
            <div style="display:flex;align-items:center;gap:10px;">
              <span class="quiz-progress">进度 ${{answered}}/${{total}} · 正确 ${{rightCount}}</span>
              <button type="button" class="ghost-btn" id="quiz-reset-btn">重新自测</button>
            </div>
          </div>
          <div class="quiz-list">${{qHtml}}</div>
        `;
      }}

      /* ===================== L2 · 红队预审与三色标 ===================== */
      function renderL2() {{
        const l2 = IR.l2_critic_and_claims;
        const objHtml = l2.objections
          .map((obj) => {{
            const sevLabel = obj.severity === "critical" ? "致命漏洞 · CRITICAL" : "高危隐患 · HIGH";
            const dimCls = isRoleMatch(obj.roles) ? "" : "role-dim";
            return `
              <div class="objection-card ${{dimCls}}">
                <div class="objection-head">
                  <div class="objection-title">${{esc(obj.title)}}</div>
                  <span class="badge ${{obj.severity === "critical" ? "badge-critical" : "badge-high"}}">${{sevLabel}}</span>
                </div>
                <div class="objection-detail">${{esc(obj.detail)}}</div>
                <div class="objection-mitigation"><strong>拆雷与兜底方案：</strong>${{esc(obj.mitigation)}}</div>
              </div>
            `;
          }})
          .join("");

        const slopNotesHtml = l2.slop_cut_notes.map((n) => `<li>${{esc(n)}}</li>`).join("");

        const tc = STATS.tier_counts || {{}};
        const filteredClaims = l2.claims.filter((c) => state.claimFilter === "all" || c.tier === state.claimFilter);
        const claimsHtml = filteredClaims
          .map((c) => {{
            const tm = tierMeta(c.tier);
            const dimCls = isRoleMatch(c.roles) ? "" : "role-dim";
            return `
              <div class="claim-card tier-${{esc(c.tier)}} ${{dimCls}}">
                <div class="claim-top">
                  <span class="badge ${{tm.cls}}">${{tm.icon}} ${{tm.label}}</span>
                  <button type="button" class="anchor-btn" data-anchor-id="${{esc(c.anchor_id)}}">核验原文 · ${{esc(c.anchor_id)}}</button>
                </div>
                <div class="claim-stmt">${{esc(c.statement)}}</div>
                <div class="claim-challenge"><strong>红队追问 / 核验要求：</strong>${{esc(c.challenge)}}</div>
              </div>
            `;
          }})
          .join("");

        document.getElementById("panel-l2").innerHTML = `
          <div class="card">
            <div class="section-head">
              <div>
                <h2 class="section-title">独立红队预审 · 致命漏洞置顶（${{l2.objections.length}} 项）</h2>
                <p class="section-desc">生产与审稿分离：先暴露最可能导致亏损、违约或合规触雷的结构性短板。</p>
              </div>
            </div>
            <div class="objections-grid">${{objHtml}}</div>
            <div class="slop-box">
              <div style="font-size:13.5px;font-weight:700;">🧹 红队去水账单：共剔除约 ${{l2.slop_cut_words.toLocaleString("zh-CN")}} 字低决策价值噪音</div>
              <ul class="slop-list">${{slopNotesHtml}}</ul>
            </div>
          </div>

          <div class="card">
            <div class="section-head">
              <div>
                <h2 class="section-title">三色信任分级论断清单（每条强制绑定 L3 原文锚点）</h2>
                <p class="section-desc">点击任意论断右侧锚点，无需离页即可在右侧抽屉核对原始出处。</p>
              </div>
            </div>
            <div class="filter-bar">
              <button type="button" class="filter-pill ${{state.claimFilter === "all" ? "active" : ""}}" data-claim-filter="all">全部 (${{l2.claims.length}})</button>
              <button type="button" class="filter-pill ${{state.claimFilter === "assumption_red" ? "active" : ""}}" data-claim-filter="assumption_red">🔴 高危假设 (${{tc.assumption_red || 0}})</button>
              <button type="button" class="filter-pill ${{state.claimFilter === "external_amber" ? "active" : ""}}" data-claim-filter="external_amber">🟡 外部核验 (${{tc.external_amber || 0}})</button>
              <button type="button" class="filter-pill ${{state.claimFilter === "firsthand_green" ? "active" : ""}}" data-claim-filter="firsthand_green">🟢 一手实证 (${{tc.firsthand_green || 0}})</button>
            </div>
            <div class="claims-list">${{claimsHtml || '<div style="color:var(--text-muted);font-size:13.5px;">该过滤条件下暂无论断。</div>'}}</div>
          </div>
        `;
      }}

      /* ===================== L3 · 底层证据库 ===================== */
      function renderL3() {{
        const q = (state.evidenceQuery || "").trim().toLowerCase();
        const items = (IR.l3_evidence_index || []).filter((ev) => {{
          if (!q) return true;
          return [ev.id, ev.title, ev.file, ev.location, ev.excerpt, ev.note]
            .join(" ")
            .toLowerCase()
            .includes(q);
        }});

        const cardsHtml = items
          .map(
            (ev) => `
            <article class="evidence-card" id="ev-${{esc(ev.id)}}">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                <span class="badge badge-neutral" style="font-family:var(--font-mono);">${{esc(ev.id)}}</span>
                <button type="button" class="anchor-btn" data-anchor-id="${{esc(ev.id)}}">抽屉展开</button>
              </div>
              <div style="font-size:15px;font-weight:700;">${{esc(ev.title)}}</div>
              <div class="evidence-meta">${{esc(ev.file)}} · ${{esc(ev.location)}}</div>
              <blockquote class="evidence-excerpt">${{esc(ev.excerpt)}}</blockquote>
              <div class="evidence-note"><strong>支撑说明：</strong>${{esc(ev.note)}}</div>
            </article>
          `
          )
          .join("");

        const panel = document.getElementById("panel-l3");
        const existingInput = document.getElementById("l3-search-input");
        if (!existingInput) {{
          panel.innerHTML = `
            <div class="card">
              <div class="section-head">
                <div>
                  <h2 class="section-title">L3 · 底层原始证据库（共 ${{IR.l3_evidence_index.length}} 条锚点）</h2>
                  <p class="section-desc">默认折叠于底层，支撑 L1/L2 全部论断的零幻觉查证。</p>
                </div>
              </div>
              <input type="search" id="l3-search-input" class="search-input" placeholder="按锚点 ID、文件名、法规或原文关键词检索..." value="${{esc(state.evidenceQuery)}}" />
              <div class="evidence-grid" id="l3-evidence-grid">${{cardsHtml}}</div>
            </div>
          `;
        }} else {{
          document.getElementById("l3-evidence-grid").innerHTML =
            cardsHtml || '<div style="color:var(--text-muted);font-size:13.5px;">未检索到匹配的原始证据。</div>';
        }}
      }}

      /* ===================== 右侧原文溯源抽屉 ===================== */
      function openEvidenceDrawer(anchorId) {{
        const ev = EVIDENCE_MAP.get(anchorId);
        if (!ev) return;
        document.getElementById("drawer-anchor-id").textContent = ev.id;
        document.getElementById("drawer-title").textContent = ev.title;
        document.getElementById("drawer-body").innerHTML = `
          <div>
            <div class="drawer-field-label">源文件与精确位置</div>
            <div class="drawer-file-pill">${{esc(ev.file)}}<br />定位：${{esc(ev.location)}}</div>
          </div>
          <div>
            <div class="drawer-field-label">忠实原文摘录</div>
            <blockquote class="evidence-excerpt" style="font-size:14px;line-height:1.7;">${{esc(ev.excerpt)}}</blockquote>
          </div>
          <div>
            <div class="drawer-field-label">红队核验与决策支撑</div>
            <div style="font-size:13.5px;color:var(--text-secondary);">${{esc(ev.note)}}</div>
          </div>
        `;
        document.getElementById("drawer-backdrop").classList.add("open");
        const drawer = document.getElementById("evidence-drawer");
        drawer.classList.add("open");
        drawer.setAttribute("aria-hidden", "false");
      }}

      function closeEvidenceDrawer() {{
        document.getElementById("drawer-backdrop").classList.remove("open");
        const drawer = document.getElementById("evidence-drawer");
        drawer.classList.remove("open");
        drawer.setAttribute("aria-hidden", "true");
      }}

      function setZoom(zoomId) {{
        state.zoom = zoomId;
        document.querySelectorAll(".zoom-tab").forEach((btn) => {{
          btn.classList.toggle("active", btn.dataset.zoom === zoomId);
        }});
        document.querySelectorAll(".zoom-panel").forEach((panel) => {{
          panel.classList.toggle("active", panel.id === "panel-" + zoomId);
        }});
      }}

      function renderAllRoleDependent() {{
        renderHeader();
        renderL0();
        updateSandboxOutputs();
        renderFlowMap();
        renderQuizGate();
        renderL2();
      }}

      /* ===================== 事件绑定 ===================== */
      document.addEventListener("click", (e) => {{
        const roleBtn = e.target.closest(".role-btn");
        if (roleBtn) {{
          state.role = roleBtn.dataset.role;
          renderAllRoleDependent();
          return;
        }}

        const zoomTab = e.target.closest(".zoom-tab");
        if (zoomTab) {{
          setZoom(zoomTab.dataset.zoom);
          return;
        }}

        const jumpBtn = e.target.closest("[data-jump-zoom]");
        if (jumpBtn) {{
          setZoom(jumpBtn.dataset.jumpZoom);
          window.scrollTo({{ top: 0, behavior: "smooth" }});
          return;
        }}

        const anchorBtn = e.target.closest("[data-anchor-id]");
        if (anchorBtn) {{
          openEvidenceDrawer(anchorBtn.dataset.anchorId);
          return;
        }}

        const flowBtn = e.target.closest("[data-flow-node]");
        if (flowBtn) {{
          state.selectedFlowNodeId = flowBtn.dataset.flowNode;
          renderFlowMap();
          return;
        }}

        const quizOpt = e.target.closest("[data-quiz-q]");
        if (quizOpt) {{
          const qid = quizOpt.dataset.quizQ;
          const optIdx = Number(quizOpt.dataset.quizOpt);
          state.quizAnswers[qid] = optIdx;
          const q = IR.l1_mental_model.quiz_gate.questions.find((item) => item.id === qid);
          if (q && optIdx === q.answer_index) {{
            state.quizExpandedRight[qid] = false;
          }}
          renderQuizGate();
          return;
        }}

        const expandRight = e.target.closest("[data-quiz-expand]");
        if (expandRight) {{
          state.quizExpandedRight[expandRight.dataset.quizExpand] = true;
          renderQuizGate();
          return;
        }}

        const collapseRight = e.target.closest("[data-quiz-collapse]");
        if (collapseRight) {{
          state.quizExpandedRight[collapseRight.dataset.quizCollapse] = false;
          renderQuizGate();
          return;
        }}

        if (e.target.closest("#quiz-reset-btn")) {{
          state.quizAnswers = {{}};
          state.quizExpandedRight = {{}};
          renderQuizGate();
          return;
        }}

        if (e.target.closest("#sb-reset-btn")) {{
          const sb = IR.l1_mental_model.sandbox;
          sb.inputs.forEach((inp) => {{
            state.sandboxValues[inp.id] = Number(inp.default);
            const el = document.getElementById("sb-input-" + inp.id);
            if (el) el.value = String(inp.default);
          }});
          updateSandboxOutputs();
          return;
        }}

        const filterPill = e.target.closest("[data-claim-filter]");
        if (filterPill) {{
          state.claimFilter = filterPill.dataset.claimFilter;
          renderL2();
          return;
        }}

        if (e.target.closest("#copy-reply-btn")) {{
          const text = buildStructuredReply();
          const fb = document.getElementById("copy-feedback");
          const prev = document.getElementById("reply-preview");
          if (prev) prev.textContent = text;

          const done = () => {{
            if (fb) fb.textContent = "已复制结构化拍板回复，可直接粘贴发送";
          }};
          if (navigator.clipboard && navigator.clipboard.writeText) {{
            navigator.clipboard.writeText(text).then(done).catch(() => {{
              fallbackCopy(text);
              done();
            }});
          }} else {{
            fallbackCopy(text);
            done();
          }}
          return;
        }}

        if (e.target.closest("#toggle-reply-preview")) {{
          const prev = document.getElementById("reply-preview");
          if (prev) {{
            prev.textContent = buildStructuredReply();
            prev.classList.toggle("visible");
          }}
          return;
        }}

        if (e.target.closest("#drawer-close") || e.target.id === "drawer-backdrop") {{
          closeEvidenceDrawer();
          return;
        }}

        if (e.target.closest("#theme-toggle")) {{
          const htmlEl = document.documentElement;
          const next = htmlEl.getAttribute("data-theme") === "dark" ? "light" : "dark";
          htmlEl.setAttribute("data-theme", next);
          document.getElementById("theme-toggle").textContent = next === "dark" ? "浅色模式" : "暗色模式";
          return;
        }}

        if (e.target.closest("#audio-play-btn")) {{
          const audioEl = document.getElementById("brief-audio");
          if (audioEl) {{
            if (audioEl.paused) {{
              const p = audioEl.play();
              if (p && typeof p.catch === "function") p.catch(() => {{}});
            }} else {{
              audioEl.pause();
            }}
          }}
          return;
        }}

        const speedBtn = e.target.closest("[data-audio-rate]");
        if (speedBtn) {{
          const rate = Number(speedBtn.dataset.audioRate);
          state.audioRate = rate;
          const audioEl = document.getElementById("brief-audio");
          if (audioEl) audioEl.playbackRate = rate;
          document.querySelectorAll("[data-audio-rate]").forEach((b) => {{
            b.classList.toggle("active", Number(b.dataset.audioRate) === rate);
          }});
          return;
        }}

        if (e.target.closest("#audio-transcript-toggle")) {{
          state.audioTranscriptOpen = !state.audioTranscriptOpen;
          const panel = document.getElementById("audio-transcript-panel");
          const btn = document.getElementById("audio-transcript-toggle");
          if (panel) panel.classList.toggle("open", state.audioTranscriptOpen);
          if (btn) btn.setAttribute("aria-expanded", state.audioTranscriptOpen ? "true" : "false");
          return;
        }}

        const chapterChip = e.target.closest("[data-audio-chapter]");
        if (chapterChip) {{
          const startMs = Number(chapterChip.dataset.startMs || 0);
          if (typeof window.__briefSeekToMs === "function") {{
            window.__briefSeekToMs(startMs, true);
          }}
          return;
        }}

        const turnRow = e.target.closest(".turn-row");
        if (turnRow && !e.target.closest("[data-anchor-id]")) {{
          const startMs = Number(turnRow.dataset.startMs || 0);
          if (typeof window.__briefSeekToMs === "function") {{
            window.__briefSeekToMs(startMs, true);
          }}
          return;
        }}
      }});

      function fallbackCopy(text) {{
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        try {{
          document.execCommand("copy");
        }} catch (_e) {{
          /* ignore */
        }}
        document.body.removeChild(ta);
      }}

      document.addEventListener("input", (e) => {{
        if (e.target.classList.contains("slider-input")) {{
          const sid = e.target.dataset.sbId;
          state.sandboxValues[sid] = Number(e.target.value);
          updateSandboxOutputs();
          return;
        }}

        if (e.target.classList.contains("action-note-input")) {{
          const aid = e.target.dataset.actionId;
          state.actionDecisions[aid].note = e.target.value;
          const prev = document.getElementById("reply-preview");
          if (prev && prev.classList.contains("visible")) prev.textContent = buildStructuredReply();
          return;
        }}

        if (e.target.id === "l3-search-input") {{
          state.evidenceQuery = e.target.value;
          renderL3();
          return;
        }}
      }});

      document.addEventListener("change", (e) => {{
        if (e.target.classList.contains("action-chk")) {{
          const aid = e.target.dataset.actionId;
          state.actionDecisions[aid].checked = e.target.checked;
          const prev = document.getElementById("reply-preview");
          if (prev && prev.classList.contains("visible")) prev.textContent = buildStructuredReply();
          return;
        }}
        if (e.target.classList.contains("stance-select")) {{
          const aid = e.target.dataset.actionId;
          state.actionDecisions[aid].stance = e.target.value;
          const prev = document.getElementById("reply-preview");
          if (prev && prev.classList.contains("visible")) prev.textContent = buildStructuredReply();
          return;
        }}
      }});

      document.addEventListener("keydown", (e) => {{
        if (e.key === "Escape") {{
          closeEvidenceDrawer();
          return;
        }}
        if (e.metaKey || e.ctrlKey || e.altKey) return;
        const active = document.activeElement;
        const tag = (active && active.tagName || "").toLowerCase();
        const isEditable = Boolean(active && active.isContentEditable);
        if (tag === "input" || tag === "textarea" || tag === "select" || tag === "button" || isEditable) return;

        if (e.key === "1") setZoom("l0");
        else if (e.key === "2") setZoom("l1");
        else if (e.key === "3") setZoom("l2");
        else if (e.key === "4") setZoom("l3");
        else if (e.key === "/") {{
          e.preventDefault();
          setZoom("l3");
          const searchEl = document.getElementById("l3-search-input");
          if (searchEl) searchEl.focus();
        }}
      }});

      /* ===================== 初始化首屏 ===================== */
      initAudioDock();
      initL1Structure();
      renderAllRoleDependent();
      renderL3();
    }})();
  </script>
</body>
</html>
"""


# ============================
# CLI 入口
# ============================


def compile_file(
    input_path: Path,
    output_path: Path | None = None,
    strict: bool = False,
    lint_only: bool = False,
    audio_mp3_path: Path | None = None,
    audio_manifest_path: Path | None = None,
) -> LintReport:
    raw_text = input_path.read_text(encoding="utf-8")
    try:
        ir = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        report = LintReport()
        report.add_error("JSON_SYNTAX", "$", f"JSON 解析失败: {exc}")
        return report

    report = validate_and_lint(ir, strict=strict)
    if not report.ok:
        return report

    if (audio_mp3_path is None) != (audio_manifest_path is None):
        raise ValueError("--audio-mp3 与 --audio-manifest 必须同时提供")

    audio_data_uri: str | None = None
    audio_manifest: dict[str, Any] | None = None
    if audio_mp3_path is not None and audio_manifest_path is not None:
        mp3_bytes = audio_mp3_path.read_bytes()
        audio_data_uri = "data:audio/mpeg;base64," + base64.b64encode(mp3_bytes).decode("ascii")
        audio_manifest = json.loads(audio_manifest_path.read_text(encoding="utf-8"))

    if not lint_only:
        if output_path is None:
            raise ValueError("非 --lint-only 模式下必须提供 --output 参数")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if ir.get("schema_version") in {"1.0", "1.2", "1.3", "1.4", "1.5", "1.5.1", "1.6"}:
            compiler_dir = str(Path(__file__).resolve().parent)
            if compiler_dir not in sys.path:
                sys.path.insert(0, compiler_dir)
            import v1_template

            html_str = v1_template.render_v1_html(
                ir,
                report.stats,
                audio_data_uri=audio_data_uri,
                audio_manifest=audio_manifest,
            )
        else:
            html_str = render_living_html(
                ir,
                report.stats,
                audio_data_uri=audio_data_uri,
                audio_manifest=audio_manifest,
            )
        output_path.write_text(html_str, encoding="utf-8")

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Brief IR v1.0（兼容 v0.1 / v0.2）校验、6 维认知负荷体检仪与活体 HTML 编译器（纯标准库）"
    )
    parser.add_argument("--input", required=True, help="输入的 Brief IR JSON 文件路径")
    parser.add_argument("--output", help="输出的离线单文件活体 HTML 路径（--lint-only 时可省略）")
    parser.add_argument("--audio-mp3", help="可选：要内嵌为 Base64 的通勤音频 MP3 路径")
    parser.add_argument("--audio-manifest", help="可选：与 MP3 配套的精确时间戳清单 JSON 路径")
    parser.add_argument("--strict", action="store_true", help="开启严格红队门禁（全绿告警升级为阻断错误）")
    parser.add_argument("--lint-only", action="store_true", help="仅运行结构与门禁校验，不写出 HTML")
    args = parser.parse_args(argv)

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[ERROR] 输入文件不存在: {input_path}", file=sys.stderr)
        return 2

    if not args.lint_only and not args.output:
        print("[ERROR] 编译模式必须指定 --output，或附加 --lint-only", file=sys.stderr)
        return 2

    if bool(args.audio_mp3) != bool(args.audio_manifest):
        print("[ERROR] --audio-mp3 与 --audio-manifest 必须成对传入", file=sys.stderr)
        return 2

    audio_mp3_path = Path(args.audio_mp3) if args.audio_mp3 else None
    audio_manifest_path = Path(args.audio_manifest) if args.audio_manifest else None
    if audio_mp3_path and not audio_mp3_path.exists():
        print(f"[ERROR] 音频文件不存在: {audio_mp3_path}", file=sys.stderr)
        return 2
    if audio_manifest_path and not audio_manifest_path.exists():
        print(f"[ERROR] 音频清单文件不存在: {audio_manifest_path}", file=sys.stderr)
        return 2

    output_path = Path(args.output) if args.output else None
    report = compile_file(
        input_path,
        output_path,
        strict=args.strict,
        lint_only=args.lint_only,
        audio_mp3_path=audio_mp3_path,
        audio_manifest_path=audio_manifest_path,
    )

    for w in report.warnings:
        print(f"[WARN]  {w.code} @ {w.path}: {w.message}")
    for err in report.errors:
        print(f"[ERROR] {err.code} @ {err.path}: {err.message}", file=sys.stderr)

    if not report.ok:
        print(f"校验失败：共 {len(report.errors)} 项阻断错误，{len(report.warnings)} 项告警。", file=sys.stderr)
        return 1

    st = report.stats
    tc = st["tier_counts"]
    mode_txt = "LINT PASS" if args.lint_only else f"COMPILED -> {output_path}"
    audio_info = ""
    if st.get("audio_stats"):
        astats = st["audio_stats"]
        audio_info = (
            f" | 音频脚本 {astats['total_words']} 字 (挑战方占比 {astats['challenger_ratio_pct']}%)"
            + (" [已内嵌MP3]" if audio_mp3_path else "")
        )
    prof_info = ""
    if st.get("cognitive_profiler"):
        cp = st["cognitive_profiler"]
        prof_info = f" | 认知体检 {cp['total_score']}/100 ({cp['grade']})"
    print(
        f"[OK] {mode_txt} | 原稿 {st['source_words']} 字 -> L0 {st['l0_words']} 字 "
        f"(压缩率 {st['compression_ratio']}%, 预计 {st['l0_read_seconds']}s) | "
        f"拦掉废话 {st['slop_cut_words']} 字 | "
        f"三色标 🟢{tc['firsthand_green']} / 🟡{tc['external_amber']} / 🔴{tc['assumption_red']}{audio_info}{prof_info}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
