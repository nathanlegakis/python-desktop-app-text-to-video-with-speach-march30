from __future__ import annotations

from pathlib import Path
import subprocess
import tempfile
import wave

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1280
HEIGHT = 720
FPS = 30
DURATION_SECONDS = 6
BACKGROUND = "#000000"
TEXT = "#ffffff"


def export_text_video(text: str, destination: Path) -> Path:
    content = text.strip() or "No text was entered."
    destination.parent.mkdir(parents=True, exist_ok=True)

    title_font = _load_font(42, bold=True)
    body_font = _load_font(30)
    footer_font = _load_font(22)

    with tempfile.TemporaryDirectory() as temp_dir_name:
        temp_dir = Path(temp_dir_name)
        text_path = temp_dir / "speech.txt"
        audio_path = temp_dir / "speech.wav"
        silent_video_path = temp_dir / "video.mp4"

        text_path.write_text(content, encoding="utf-8")
        _generate_tts_audio(text_path, audio_path)
        duration_seconds = max(DURATION_SECONDS, _get_wav_duration(audio_path) + 0.5)
        total_frames = max(int(FPS * duration_seconds), 1)

        with imageio.get_writer(silent_video_path, fps=FPS, codec="libx264", quality=8) as writer:
            for index in range(total_frames):
                frame = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
                draw = ImageDraw.Draw(frame)
                _draw_frame(
                    draw,
                    content,
                    index,
                    total_frames,
                    title_font,
                    body_font,
                    footer_font,
                )
                writer.append_data(np.asarray(frame))

        _mux_audio_video(silent_video_path, audio_path, destination)

    return destination


def _draw_frame(
    draw: ImageDraw.ImageDraw,
    text: str,
    frame_index: int,
    total_frames: int,
    title_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    body_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    footer_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> None:
    progress = frame_index / max(total_frames - 1, 1)
    wrapped = _wrap_text(draw, text, body_font, max_width=WIDTH - 240)
    body = "\n".join(wrapped)

    body_box = draw.multiline_textbbox((0, 0), body, font=body_font, spacing=12)
    body_width = body_box[2] - body_box[0]
    body_height = body_box[3] - body_box[1]
    body_x = (WIDTH - body_width) / 2
    top_margin = 120
    bottom_margin = 120
    visible_height = HEIGHT - top_margin - bottom_margin
    scroll_distance = max(body_height - visible_height, 0)
    body_y = top_margin - int(scroll_distance * progress)
    draw.multiline_text(
        (body_x, body_y),
        body,
        fill=TEXT,
        font=body_font,
        align="center",
        spacing=12,
    )
    footer = f"{int(progress * 100):02d}%"
    footer_box = draw.textbbox((0, 0), footer, font=footer_font)
    footer_x = (WIDTH - (footer_box[2] - footer_box[0])) / 2
    draw.text((footer_x, HEIGHT - 90), footer, fill=TEXT, font=footer_font)


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        words = paragraph.split() or [""]
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}".strip()
            if draw.textlength(candidate, font=font) <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(path.as_posix(), size=size)
    return ImageFont.load_default()


def _generate_tts_audio(text_path: Path, audio_path: Path) -> None:
    script = (
        "Add-Type -AssemblyName System.Speech; "
        "$text = Get-Content -LiteralPath '{text_path}' -Raw; "
        "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$synth.SetOutputToWaveFile('{audio_path}'); "
        "$synth.Speak($text); "
        "$synth.Dispose()"
    ).format(
        text_path=text_path.as_posix().replace("'", "''"),
        audio_path=audio_path.as_posix().replace("'", "''"),
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        check=True,
        capture_output=True,
        text=True,
    )


def _get_wav_duration(audio_path: Path) -> float:
    with wave.open(str(audio_path), "rb") as wav_file:
        frame_rate = wav_file.getframerate()
        frame_count = wav_file.getnframes()
    if frame_rate <= 0:
        return float(DURATION_SECONDS)
    return frame_count / frame_rate


def _mux_audio_video(video_path: Path, audio_path: Path, destination: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-i",
            str(audio_path),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            str(destination),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
