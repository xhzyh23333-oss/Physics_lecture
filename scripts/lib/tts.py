"""edge-tts TTS 引擎：将 script.md 转为 voice.mp3 + voice.srt。"""
import asyncio
import re
from pathlib import Path

import edge_tts

# 正则：TTS 标记
_FRONTMATTER = re.compile(r"^---\n.*?---\n", re.DOTALL)
_PAUSE = re.compile(r"\[停顿\d+\.?\d*s\]")
_EMPH_OPEN = re.compile(r"\[强调\]")
_EMPH_CLOSE = re.compile(r"\[/强调\]")
_MD_HEADER = re.compile(r"^#{1,4} .+$", re.MULTILINE)


def extract_tts_text(script_content: str) -> str:
    """从 script.md 中提取纯 TTS 文本（去掉 frontmatter、标题、标记）。"""
    text = _FRONTMATTER.sub("", script_content)
    text = _MD_HEADER.sub("", text)
    text = _PAUSE.sub("", text)
    text = _EMPH_OPEN.sub("", text)
    text = _EMPH_CLOSE.sub("", text)
    # 规范化空白
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


async def _generate_async(
    text: str,
    mp3_path: str,
    srt_path: str,
    voice: str,
    rate: str,
) -> None:
    """异步核心：edge-tts 流式生成 MP3 + SRT。"""
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    submaker = edge_tts.SubMaker()

    audio_bytes = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            submaker.feed(chunk)

    Path(mp3_path).write_bytes(bytes(audio_bytes))
    Path(srt_path).write_text(submaker.get_srt(), encoding="utf-8")


def generate_voice_files(
    script_path: str,
    output_dir: str,
    voice: str = "zh-CN-XiaoxiaoNeural",
    rate: str = "+0%",
) -> tuple[str, str]:
    """
    从 script.md 生成 voice.mp3 和 voice.srt。

    Returns:
        (mp3_path, srt_path) 绝对路径元组
    """
    content = Path(script_path).read_text(encoding="utf-8")
    tts_text = extract_tts_text(content)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    mp3_path = str(out / "voice.mp3")
    srt_path = str(out / "voice.srt")

    asyncio.run(_generate_async(tts_text, mp3_path, srt_path, voice, rate))
    return mp3_path, srt_path
