#!/usr/bin/env python3
"""
Brief IR v0.2 双人对抗通勤音频编译器（纯 Python 3 标准库编排）。

支持三大合成后端：
  - edge   : 默认，调用本机 `uvx --from edge-tts edge-tts` 微软中文神经声线，零付费 Key
  - say    : macOS `/usr/bin/say` 离线兜底
  - dry-run: 不联网、确定性按字数生成精确模拟时间戳清单（专供单元测试秒跑）

音质与拼接规范：
  - 每句片段统一解码为 24kHz mono 16-bit PCM WAV，用 ffprobe 读取精确毫秒时长；
  - 纯标准库 `wave` 无缝拼接人声与自然气口停顿（同人 200ms / 换人 380ms / 换章 650ms），
    保证时间戳清单与音频波形 1:1 精确对齐；
  - 最终整轨经 `ffmpeg` loudnorm (-16 LUFS) 标准化，编码为 48kbps / 24kHz mono MP3。
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any

# 同目录导入校验函数
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import compile_brief as cb  # noqa: E402

SAMPLE_RATE = 24000
SAMPLE_WIDTH = 2  # 16-bit PCM
CHANNELS = 1
BITRATE_KBPS = 48

PAUSE_SAME_SPEAKER_MS = 200
PAUSE_SWITCH_SPEAKER_MS = 380
PAUSE_NEW_CHAPTER_MS = 650

DEFAULT_VOICE_BY_INDEX = [
    "zh-CN-XiaoxiaoNeural",
    "zh-CN-YunjianNeural",
    "zh-CN-YunxiNeural",
    "zh-CN-XiaoyiNeural",
]

DEFAULT_SAY_VOICE_BY_INDEX = ["Tingting", "Meijia", "Sinji"]

# 最小合法静音 MP3 帧（供 dry-run 生成可被 Base64 内嵌的占位文件）
DRY_RUN_MP3_STUB = bytes(
    [
        0x49, 0x44, 0x33, 0x03, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0xFF, 0xF3, 0x44, 0xC4, 0x00, 0x00, 0x00, 0x03, 0x48, 0x00,
        0x00, 0x00, 0x00, 0x4C, 0x41, 0x4D, 0x45, 0x33, 0x2E, 0x31,
        0x30, 0x30, 0x55, 0x55, 0x55, 0x55, 0x55, 0x55, 0x55, 0x55,
    ]
)


def _find_binary(name: str, extra_paths: list[str] | None = None) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for candidate in extra_paths or []:
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def _run_cmd(cmd: list[str], retries: int = 1, retry_delay: float = 1.2) -> subprocess.CompletedProcess[str]:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            proc = subprocess.run(
                cmd,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            return proc
        except subprocess.CalledProcessError as exc:
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(retry_delay * (attempt + 1))
    assert last_err is not None
    raise RuntimeError(
        f"命令执行失败: {' '.join(cmd)}\nstderr: {getattr(last_err, 'stderr', '')}"
    ) from last_err


def probe_duration_ms(media_path: Path, ffprobe_bin: str) -> int:
    """使用 ffprobe 精确读取音频时长（毫秒）。"""
    proc = _run_cmd(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ]
    )
    raw = proc.stdout.strip()
    if not raw:
        raise RuntimeError(f"ffprobe 无法读取时长: {media_path}")
    return max(1, int(round(float(raw) * 1000.0)))


def _make_silence_frames(duration_ms: int) -> bytes:
    """生成 24kHz mono 16-bit 静音 PCM 字节。"""
    num_frames = int(round(SAMPLE_RATE * duration_ms / 1000.0))
    return b"\x00" * (num_frames * SAMPLE_WIDTH * CHANNELS)


def _compute_pause_ms(prev_turn: dict[str, Any] | None, curr_turn: dict[str, Any]) -> int:
    if prev_turn is None:
        return 0
    if prev_turn["chapter_id"] != curr_turn["chapter_id"]:
        return PAUSE_NEW_CHAPTER_MS
    if prev_turn["speaker"] != curr_turn["speaker"]:
        return PAUSE_SWITCH_SPEAKER_MS
    return PAUSE_SAME_SPEAKER_MS


def _clean_text_for_tts(text: str) -> str:
    """去除可能干扰朗读的 Markdown 装饰字符，保留标点自然停顿。"""
    cleaned = re.sub(r"[`*_#]", "", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def _synthesize_turn_edge(
    turn_idx: int,
    turn: dict[str, Any],
    voice: str,
    rate: str,
    tmp_dir: Path,
    uvx_bin: str,
    ffmpeg_bin: str,
    ffprobe_bin: str,
) -> tuple[int, Path, int]:
    raw_mp3 = tmp_dir / f"turn_{turn_idx:03d}.mp3"
    norm_wav = tmp_dir / f"turn_{turn_idx:03d}.wav"
    tts_text = _clean_text_for_tts(turn["text"])

    _run_cmd(
        [
            uvx_bin,
            "--from",
            "edge-tts",
            "edge-tts",
            "--voice",
            voice,
            "--rate",
            rate,
            "--text",
            tts_text,
            "--write-media",
            str(raw_mp3),
        ],
        retries=3,
        retry_delay=1.5,
    )

    _run_cmd(
        [
            ffmpeg_bin,
            "-y",
            "-v",
            "error",
            "-i",
            str(raw_mp3),
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            str(CHANNELS),
            "-c:a",
            "pcm_s16le",
            str(norm_wav),
        ]
    )
    dur_ms = probe_duration_ms(norm_wav, ffprobe_bin)
    return turn_idx, norm_wav, dur_ms


def _synthesize_turn_say(
    turn_idx: int,
    turn: dict[str, Any],
    say_voice: str,
    tmp_dir: Path,
    say_bin: str,
    ffmpeg_bin: str,
    ffprobe_bin: str,
) -> tuple[int, Path, int]:
    raw_aiff = tmp_dir / f"turn_{turn_idx:03d}.aiff"
    norm_wav = tmp_dir / f"turn_{turn_idx:03d}.wav"
    tts_text = _clean_text_for_tts(turn["text"])

    _run_cmd([say_bin, "-v", say_voice, "-r", "210", "-o", str(raw_aiff), tts_text])
    _run_cmd(
        [
            ffmpeg_bin,
            "-y",
            "-v",
            "error",
            "-i",
            str(raw_aiff),
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            str(CHANNELS),
            "-c:a",
            "pcm_s16le",
            str(norm_wav),
        ]
    )
    dur_ms = probe_duration_ms(norm_wav, ffprobe_bin)
    return turn_idx, norm_wav, dur_ms


def _build_manifest_structure(
    audio_brief: dict[str, Any],
    turn_durations_ms: list[int],
    provider: str,
    actual_total_ms: int | None = None,
    director_walkthrough: dict[str, Any] | None = None,
    schema_version: str = "0.2",
) -> dict[str, Any]:
    turns = audio_brief["turns"]
    chapters = audio_brief["chapters"]

    manifest_turns: list[dict[str, Any]] = []
    turn_time_map: dict[str, tuple[int, int]] = {}
    chapter_bounds: dict[str, list[int]] = {}
    cursor_ms = 0
    prev_turn: dict[str, Any] | None = None

    for turn, dur_ms in zip(turns, turn_durations_ms):
        pause_ms = _compute_pause_ms(prev_turn, turn)
        cursor_ms += pause_ms
        start_ms = cursor_ms
        end_ms = start_ms + dur_ms
        cursor_ms = end_ms
        turn_time_map[turn["id"]] = (start_ms, end_ms)

        entry: dict[str, Any] = {
            "id": turn["id"],
            "speaker": turn["speaker"],
            "chapter_id": turn["chapter_id"],
            "text": turn["text"],
            "start_ms": start_ms,
            "end_ms": end_ms,
        }
        if turn.get("anchor_id"):
            entry["anchor_id"] = turn["anchor_id"]
        manifest_turns.append(entry)

        cid = turn["chapter_id"]
        if cid not in chapter_bounds:
            chapter_bounds[cid] = [start_ms, end_ms]
        else:
            chapter_bounds[cid][1] = end_ms
        prev_turn = turn

    manifest_chapters: list[dict[str, Any]] = []
    for ch in chapters:
        bounds = chapter_bounds.get(ch["id"], [0, 0])
        manifest_chapters.append(
            {
                "id": ch["id"],
                "title": ch["title"],
                "linked_layer": ch["linked_layer"],
                "start_ms": bounds[0],
                "end_ms": bounds[1],
            }
        )

    beats_timeline: list[dict[str, Any]] = []
    if isinstance(director_walkthrough, dict):
        for beat in director_walkthrough.get("beats", []):
            t_ids = beat.get("turn_ids", [])
            matched = [turn_time_map[tid] for tid in t_ids if tid in turn_time_map]
            if matched:
                b_start = min(s for s, _ in matched)
                b_end = max(e for _, e in matched)
            else:
                b_start, b_end = 0, 0
            b_entry: dict[str, Any] = {
                "beat_id": beat["id"],
                "order": beat["order"],
                "beat_type": beat["beat_type"],
                "label": beat["label"],
                "target_view": beat["target_view"],
                "start_ms": b_start,
                "end_ms": b_end,
                "turn_ids": t_ids,
            }
            if beat.get("spotlight_target") or beat.get("spotlight_selector"):
                b_entry["spotlight_selector"] = beat.get("spotlight_target") or beat.get("spotlight_selector")
            if beat.get("demo_overrides") or beat.get("sandbox_demo"):
                b_entry["sandbox_demo"] = beat.get("demo_overrides") or beat.get("sandbox_demo")
                b_entry["demo_overrides"] = b_entry["sandbox_demo"]
            if beat.get("turn_spotlights"):
                b_entry["turn_spotlights"] = beat["turn_spotlights"]
            beats_timeline.append(b_entry)

    total_ms = actual_total_ms if actual_total_ms is not None else cursor_ms
    result: dict[str, Any] = {
        "schema_version": schema_version,
        "provider": provider,
        "title": audio_brief["title"],
        "target_duration_sec": audio_brief["target_duration_sec"],
        "duration_ms": total_ms,
        "audio_bitrate_kbps": BITRATE_KBPS,
        "sample_rate_hz": SAMPLE_RATE,
        "channels": CHANNELS,
        "speakers": audio_brief["speakers"],
        "chapters": manifest_chapters,
        "turns": manifest_turns,
    }
    if beats_timeline:
        result["beats_timeline"] = beats_timeline
    return result


def compile_audio(
    input_path: Path,
    output_mp3: Path,
    output_manifest: Path,
    provider: str = "edge",
    rate: str = "+6%",
    max_workers: int = 3,
) -> dict[str, Any]:
    ir = json.loads(input_path.read_text(encoding="utf-8"))
    report = cb.validate_and_lint(ir, strict=True)
    if not report.ok:
        msgs = "; ".join(f"{e.code}@{e.path}: {e.message}" for e in report.errors)
        raise ValueError(f"Brief IR 严格门禁未通过，拒绝合成音频：{msgs}")

    audio_brief = ir.get("audio_brief")
    if not isinstance(audio_brief, dict):
        raise ValueError("输入 Brief IR 未包含 audio_brief 区块，无法编译通勤音频")

    speakers = audio_brief["speakers"]
    turns = audio_brief["turns"]

    voice_map: dict[str, str] = {}
    say_voice_map: dict[str, str] = {}
    for idx, sp in enumerate(speakers):
        sid = sp["id"]
        voice_map[sid] = sp.get("voice") or DEFAULT_VOICE_BY_INDEX[idx % len(DEFAULT_VOICE_BY_INDEX)]
        say_voice_map[sid] = DEFAULT_SAY_VOICE_BY_INDEX[idx % len(DEFAULT_SAY_VOICE_BY_INDEX)]

    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    output_manifest.parent.mkdir(parents=True, exist_ok=True)

    # Dry-run 确定性快速路径（用于单测）
    if provider == "dry-run":
        turn_durations = [
            max(800, cb.count_non_ws(t["text"]) * 195 + 260)
            for t in turns
        ]
        manifest = _build_manifest_structure(
            audio_brief,
            turn_durations,
            provider="dry-run",
            director_walkthrough=ir.get("director_walkthrough"),
            schema_version=str(ir.get("schema_version", "0.2")),
        )
        output_mp3.write_bytes(DRY_RUN_MP3_STUB)
        output_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        return manifest

    ffmpeg_bin = _find_binary("ffmpeg", ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"])
    ffprobe_bin = _find_binary("ffprobe", ["/opt/homebrew/bin/ffprobe", "/usr/local/bin/ffprobe"])
    if not ffmpeg_bin or not ffprobe_bin:
        raise RuntimeError("未找到 ffmpeg 或 ffprobe，无法合成音频")

    with tempfile.TemporaryDirectory(prefix="brief_audio_") as tmp_str:
        tmp_dir = Path(tmp_str)
        wav_paths: list[Path] = [Path()] * len(turns)
        turn_durations_ms: list[int] = [0] * len(turns)

        if provider == "edge":
            uvx_bin = _find_binary("uvx", [os.path.expanduser("~/.local/bin/uvx")])
            if not uvx_bin:
                raise RuntimeError("未找到 uvx，无法调用 edge-tts")

            workers = max(1, min(max_workers, len(turns)))
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                futs = [
                    pool.submit(
                        _synthesize_turn_edge,
                        idx,
                        turn,
                        voice_map[turn["speaker"]],
                        rate,
                        tmp_dir,
                        uvx_bin,
                        ffmpeg_bin,
                        ffprobe_bin,
                    )
                    for idx, turn in enumerate(turns)
                ]
                for fut in concurrent.futures.as_completed(futs):
                    idx, wpath, dms = fut.result()
                    wav_paths[idx] = wpath
                    turn_durations_ms[idx] = dms

        elif provider == "say":
            say_bin = _find_binary("say", ["/usr/bin/say"])
            if not say_bin:
                raise RuntimeError("未找到 macOS /usr/bin/say")
            for idx, turn in enumerate(turns):
                _, wpath, dms = _synthesize_turn_say(
                    idx,
                    turn,
                    say_voice_map[turn["speaker"]],
                    tmp_dir,
                    say_bin,
                    ffmpeg_bin,
                    ffprobe_bin,
                )
                wav_paths[idx] = wpath
                turn_durations_ms[idx] = dms
        else:
            raise ValueError(f"不支持的 provider: {provider}")

        # 纯标准库 wave 精确拼接 PCM 帧，保证时间戳 1:1 对应
        combined_wav = tmp_dir / "combined.wav"
        with wave.open(str(combined_wav), "wb") as out_wav:
            out_wav.setnchannels(CHANNELS)
            out_wav.setsampwidth(SAMPLE_WIDTH)
            out_wav.setframerate(SAMPLE_RATE)

            prev_turn: dict[str, Any] | None = None
            for idx, turn in enumerate(turns):
                pause_ms = _compute_pause_ms(prev_turn, turn)
                if pause_ms > 0:
                    out_wav.writeframes(_make_silence_frames(pause_ms))
                with wave.open(str(wav_paths[idx]), "rb") as seg:
                    out_wav.writeframes(seg.readframes(seg.getnframes()))
                prev_turn = turn

        # 整轨响度标准化 (-16 LUFS) 并编码为 48kbps / 24kHz mono MP3
        _run_cmd(
            [
                ffmpeg_bin,
                "-y",
                "-v",
                "error",
                "-i",
                str(combined_wav),
                "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                str(CHANNELS),
                "-c:a",
                "libmp3lame",
                "-b:a",
                f"{BITRATE_KBPS}k",
                str(output_mp3),
            ]
        )
        final_dur_ms = probe_duration_ms(output_mp3, ffprobe_bin)

    manifest = _build_manifest_structure(
        audio_brief,
        turn_durations_ms,
        provider=provider,
        actual_total_ms=final_dur_ms,
        director_walkthrough=ir.get("director_walkthrough"),
        schema_version=str(ir.get("schema_version", "0.2")),
    )
    output_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Brief IR v0.2 双人对抗通勤音频编译器（edge-tts / say / dry-run）"
    )
    parser.add_argument("--input", required=True, help="输入的 Brief IR JSON 文件路径")
    parser.add_argument("--output-mp3", required=True, help="输出 MP3 文件路径")
    parser.add_argument("--output-manifest", required=True, help="输出精确时间戳清单 JSON 路径")
    parser.add_argument(
        "--provider",
        choices=["edge", "say", "dry-run"],
        default="edge",
        help="TTS 语音后端（默认 edge）",
    )
    parser.add_argument("--rate", default="+6%", help="edge-tts 语速微调（默认 +6%%）")
    args = parser.parse_args(argv)

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[ERROR] 输入文件不存在: {input_path}", file=sys.stderr)
        return 2

    try:
        manifest = compile_audio(
            input_path=input_path,
            output_mp3=Path(args.output_mp3),
            output_manifest=Path(args.output_manifest),
            provider=args.provider,
            rate=args.rate,
        )
    except Exception as exc:
        print(f"[ERROR] 音频编译失败: {exc}", file=sys.stderr)
        return 1

    dur_sec = manifest["duration_ms"] / 1000.0
    mp3_kb = Path(args.output_mp3).stat().st_size / 1024.0
    print(
        f"[OK] AUDIO COMPILED ({args.provider}) -> {args.output_mp3} ({mp3_kb:.1f} KB, "
        f"{dur_sec:.1f}s) | {len(manifest['chapters'])} 章节 / {len(manifest['turns'])} 句台词 | "
        f"Manifest -> {args.output_manifest}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
