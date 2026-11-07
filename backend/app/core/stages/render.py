"""Stage 6: write .srt / .ass subtitle files and burn them into the video with FFmpeg."""

import json
import os
import re
import shutil
import subprocess

from ..errors import FfmpegError
from ..models import GUEST, HOST, VOICEOVER
from ..styles import CaptionStyle, get_style

# ASS colours are BGR, not RGB: yellow, white, orange
SPEAKER_COLORS = {HOST: "&H00FFFF&", GUEST: "&HFFFFFF&", VOICEOVER: "&H00A5FF&"}


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def ass_time(t):
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


def clean_word(text):
    """Captions are shown without punctuation."""
    return re.sub(r"[,?!।.…]+", "", text)


def plain_text(caption):
    words = [clean_word(w.text) for w in caption.words]
    return " ".join(w for w in words if w)


def ass_color(hex_color):
    """'#FFFF00' -> '&H00FFFF&' (ASS wants blue-green-red, not red-green-blue)."""
    r, g, b = hex_color[1:3], hex_color[3:5], hex_color[5:7]
    return f"&H{b}{g}{r}&".upper()


def style_color(hex_color, alpha=0):
    """The same colour for a Style line, with an alpha byte in front (00 = solid, FF = invisible)."""
    return f"&H{alpha:02X}" + ass_color(hex_color)[2:-1]


def animation_tags(style):
    """Override tags placed at the start of every caption."""
    if style.animation == "fade":
        return "{\\fad(120,80)}"
    if style.animation == "pop":
        return "{\\fscx85\\fscy85\\t(0,150,\\fscx100\\fscy100)}"
    return ""


def ass_text(caption, palette=None, prefix=""):
    """Words with an inline colour tag, added only when the speaker changes
    (an ASS colour stays until the next colour tag)."""
    palette = palette or SPEAKER_COLORS
    parts, last = [], None
    for w in caption.words:
        text = clean_word(w.text)
        if not text:
            continue
        if w.speaker != last:
            parts.append("{\\c" + palette.get(w.speaker, palette[GUEST]) + "}")
            last = w.speaker
        parts.append(text + " ")
    body = "".join(parts).strip()
    return prefix + body if body else ""


def build_srt(captions):
    blocks, n = [], 0
    for c in captions:
        text = plain_text(c)
        if not text:
            continue
        n += 1
        blocks.append(f"{n}\n{srt_time(c.start)} --> {srt_time(c.end)}\n{text}\n")
    return "\n".join(blocks)


def num(x):
    """3.0 -> '3', 4.5 -> '4.5' (tidy numbers for the Style line)."""
    return str(int(x)) if float(x).is_integer() else str(round(x, 1))


def build_ass(captions, width, height, font, style=None):
    style = style or get_style("classic")
    font = style.font or font                       # a style can override the language's font
    scale = height / 960                            # outline / shadow / padding are defined for a 960-high video
    font_size = round(height * style.size_percent / 100)          # 5% -> 48 on a 960-high video
    side = round(width * style.side_margin_percent / 100)
    alignment = {"bottom": 2, "middle": 5, "top": 8}[style.position]
    margin_v = 0 if style.position == "middle" else round(height * style.margin_percent / 100)

    if style.box:      # BorderStyle 3: libass draws the OUTLINE colour as a box (with the alpha we give it)
        border_style = 3
        outline = style.box_padding * scale
        outline_colour = style_color(style.box_color, round((1 - style.box_opacity) * 255))
        back_colour = style_color(style.box_color, 0x64)
        shadow = 0
    else:
        border_style = 1
        outline = style.outline * scale
        outline_colour = style_color(style.outline_color)
        back_colour = style_color("#000000", 0x64)
        shadow = style.shadow * scale

    palette = {**SPEAKER_COLORS, **{who: ass_color(c) for who, c in style.colors.items()}}
    prefix = animation_tags(style)
    bold = -1 if style.bold else 0
    italic = -1 if style.italic else 0
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{font},{font_size},&H00FFFFFF,&H000000FF,{outline_colour},{back_colour},"
        f"{bold},{italic},0,0,100,100,0,0,{border_style},{num(outline)},{num(shadow)},{alignment},{side},{side},{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for c in captions:
        text = ass_text(c, palette, prefix)
        if text:
            lines.append(f"Dialogue: 0,{ass_time(c.start)},{ass_time(c.end)},Default,,0,0,0,,{text}")
    return "\n".join(lines) + "\n"


def video_size(path, run=subprocess.run):
    """(width, height) of the first video stream, read with ffprobe."""
    result = run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "json", path],
        capture_output=True, text=True)
    if result.returncode != 0:
        raise FfmpegError(result.stderr.strip() or "ffprobe failed")
    stream = json.loads(result.stdout)["streams"][0]
    return stream["width"], stream["height"]


def ffmpeg_has_filter(name, run=subprocess.run):
    result = run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True)
    return re.search(rf"^\s*\S+\s+{re.escape(name)}\s", result.stdout, re.M) is not None


def burn_in(video, ass_path, out_path, fonts_dir=None, run=subprocess.run):
    if shutil.which("ffmpeg") is None:
        raise FfmpegError("ffmpeg was not found: install it first (for example `brew install ffmpeg`)")
    if not ffmpeg_has_filter("ass", run):
        raise FfmpegError("this ffmpeg has no 'ass' filter (it was built without libass). "
                          "Use a build that includes libass, or run the render step on another machine")
    # run inside the .ass file's folder so the filter argument needs no path escaping
    folder, name = os.path.split(os.path.abspath(ass_path))
    filter_arg = f"ass={name}"
    if fonts_dir:
        filter_arg += f":fontsdir={os.path.abspath(fonts_dir)}"
    result = run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", os.path.abspath(video), "-vf", filter_arg, "-c:a", "copy", os.path.abspath(out_path)],
        cwd=folder, capture_output=True, text=True)
    if result.returncode != 0:
        raise FfmpegError(result.stderr.strip() or "ffmpeg failed")


def preview_frame(video, ass_path, at_seconds, out_png, fonts_dir=None, run=subprocess.run):
    """One video frame with the captions drawn on it (what you see is what the final render gives).
    -ss comes AFTER -i on purpose: the subtitle times stay in step with the frames."""
    if shutil.which("ffmpeg") is None:
        raise FfmpegError("ffmpeg was not found: install it first (for example `brew install ffmpeg`)")
    if not ffmpeg_has_filter("ass", run):
        raise FfmpegError("this ffmpeg has no 'ass' filter (it was built without libass)")
    folder, name = os.path.split(os.path.abspath(ass_path))
    filter_arg = f"ass={name}"
    if fonts_dir:
        filter_arg += f":fontsdir={os.path.abspath(fonts_dir)}"
    result = run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", os.path.abspath(video),
         "-vf", filter_arg, "-ss", str(at_seconds), "-frames:v", "1", os.path.abspath(out_png)],
        cwd=folder, capture_output=True, text=True)
    if result.returncode != 0:
        raise FfmpegError(result.stderr.strip() or "ffmpeg failed")