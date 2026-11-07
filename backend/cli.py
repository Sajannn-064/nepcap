"""main file
Command line for the whole pipeline.

    python cli.py video.mp4 --lang ne --device cpu --tags tagged.txt
    GEMINI_API_KEY=... python cli.py video.mp4 --device cuda
note: gemini key needed
"""

import argparse
import os
import sys

from app.core.errors import PipelineError
from app.core.languages import LANGUAGES, get_language
from app.core.pipeline import STAGES, run_pipeline
from app.core.stages.correct import DEFAULT_MODEL
from app.core.styles import POSITIONS, customize, get_style, list_styles

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Automatic captions for short videos")
    p.add_argument("video", nargs="?", help="path to the input video (or audio) file")
    p.add_argument("--lang", default="ne", choices=sorted(LANGUAGES), help="language profile (default: ne)")
    p.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="where the Whisper model runs")
    p.add_argument("--beam-size", type=int, default=None, help="Whisper beam size (default 1 on cpu, 5 on cuda)")
    p.add_argument("--tags", help="text file with Gemini's tagged lines (manual mode, no API key needed)")
    p.add_argument("--out", help="job folder (default: data/jobs/<video name>)")
    p.add_argument("--stop-after", default="render", choices=STAGES, help="stop after this stage")
    p.add_argument("--no-burn", action="store_true", help="write .ass/.srt but do not run ffmpeg")
    look = p.add_argument_group("caption look")
    look.add_argument("--style", default="classic", help=f"template: {', '.join(list_styles())} (default: classic)")
    look.add_argument("--position", choices=POSITIONS, help="top, middle or bottom")
    look.add_argument("--margin", type=float, help="distance from the top/bottom edge, in %% of the video height")
    look.add_argument("--font-size", type=float, help="font size, in %% of the video height (template default is about 4-7)")
    look.add_argument("--font", help="font family name (must be installed on this computer)")
    look.add_argument("--preview", type=float, metavar="SECONDS", help="also save one frame at this time as preview.png")
    look.add_argument("--list-styles", action="store_true", help="show the templates and exit")
    args = p.parse_args(argv)
    if not args.list_styles and not args.video:
        p.error("the video argument is required")
    return args


def build_style(args):
    overrides = {}
    if args.position:
        overrides["position"] = args.position
    if args.margin is not None:
        overrides["margin_percent"] = args.margin
    if args.font_size is not None:
        overrides["size_percent"] = args.font_size
    if args.font:
        overrides["font"] = args.font
    return customize(get_style(args.style), **overrides)


def main(argv=None):
    args = parse_args(argv)
    if args.list_styles:
        for name in list_styles():
            st = get_style(name)
            print(f"{name:12} position={st.position:6} size={st.size_percent}% box={st.box} animation={st.animation}")
        return 0
    stem = os.path.splitext(os.path.basename(args.video))[0]
    job_dir = args.out or os.path.join(BACKEND_DIR, "data", "jobs", stem)
    beam = args.beam_size or (1 if args.device == "cpu" else 5)
    fonts_dir = os.path.join(BACKEND_DIR, "fonts")
    try:
        paths = run_pipeline(
            args.video, job_dir, get_language(args.lang),
            device=args.device, beam_size=beam, tags_file=args.tags,
            api_key=os.environ.get("GEMINI_API_KEY"),
            gemini_model=os.environ.get("GEMINI_MODEL", DEFAULT_MODEL),
            stop_after=args.stop_after, burn=not args.no_burn,
            fonts_dir=fonts_dir if os.path.isdir(fonts_dir) else None,
            style=build_style(args), preview_at=args.preview)
    except (PipelineError, FileNotFoundError, ValueError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    print(f"done. files are in {job_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())