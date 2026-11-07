"""Caption styles: how the burned-in captions look and wher they sit.

A style is plain data (a dataclass), so the web editor can send it as JSON later.
Pick a ready-made template with get_style("bold-pop"), then change anything withh customize()."""

import re
from dataclasses import asdict, dataclass, field, fields, replace

from .models import GUEST, HOST, VOICEOVER

POSITIONS = ("top", "middle", "bottom")
ANIMATIONS = ("none", "fade", "pop")
HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _default_colors():
    return {HOST: "#FFFF00", GUEST: "#FFFFFF", VOICEOVER: "#FFA500"}


@dataclass(frozen=True)
class CaptionStyle:
    name: str = "classic"
    font: str | None = None            # None = use the language profile's font
    size_percent: float = 5.0          # font size as % of the video height
    bold: bool = True
    italic: bool = False
    colors: dict = field(default_factory=_default_colors)   # speaker -> "#RRGGBB"
    outline_color: str = "#000000"
    outline: float = 3.0               # outline thickness in pixels on a 960-pixel-high video (scales with the height)
    shadow: float = 0.0                # same scaling
    box: bool = False                  # draw a box behind the text instead of an outline
    box_color: str = "#000000"
    box_opacity: float = 0.6           # 0 = invisible, 1 = solid
    box_padding: float = 12.0          # space between text and box edge (960-pixel scale)
    position: str = "bottom"           # top / middle / bottom
    margin_percent: float = 20.0       # distance from the top/bottom edge, % of the height (ignored for "middle")
    side_margin_percent: float = 7.4   # left/right margin, % of the width
    animation: str = "none"            # none / fade / pop

    def __post_init__(self):
        if self.position not in POSITIONS:
            raise ValueError(f"position must be one of {POSITIONS}, not '{self.position}'")
        if self.animation not in ANIMATIONS:
            raise ValueError(f"animation must be one of {ANIMATIONS}, not '{self.animation}'")
        if not 0 <= self.box_opacity <= 1:
            raise ValueError("box_opacity must be between 0 and 1")
        if self.size_percent <= 0:
            raise ValueError("size_percent must be positive")
        if not 0 <= self.margin_percent <= 90 or not 0 <= self.side_margin_percent <= 40:
            raise ValueError("margins are out of range")
        for color in [self.outline_color, self.box_color, *self.colors.values()]:
            if not HEX_COLOR.match(color):
                raise ValueError(f"colours must look like #RRGGBB, not '{color}'")


TEMPLATES = {
    "classic": CaptionStyle(),
    "bold-pop": CaptionStyle(name="bold-pop", size_percent=6.5, outline=4.5, margin_percent=24, animation="pop"),
    "boxed": CaptionStyle(name="boxed", size_percent=4.8, colors={HOST: "#FFE066", GUEST: "#FFFFFF", VOICEOVER: "#FFB347"},
                          box=True, box_opacity=0.65, margin_percent=18),
    "minimal": CaptionStyle(name="minimal", size_percent=4.0, bold=False, outline=2, shadow=1.5,
                            margin_percent=12, animation="fade"),
    "center-big": CaptionStyle(name="center-big", size_percent=7.5, outline=5, position="middle", animation="pop"),
    "top-news": CaptionStyle(name="top-news", size_percent=4.5, box=True, box_color="#0B3D91", box_opacity=0.85,
                             position="top", margin_percent=8),
}


def list_styles():
    return list(TEMPLATES)


def get_style(name):
    try:
        return TEMPLATES[name]
    except KeyError:
        raise ValueError(f"unknown style '{name}'; choose from {list_styles()}")


def customize(base, **overrides):
    """A changed copy of `base`. `colors` is merged: customize(s, colors={"H": "#00FF00"}) changes only the host."""
    if "colors" in overrides:
        overrides["colors"] = {**base.colors, **overrides["colors"]}
    return replace(base, **overrides)


def style_to_dict(style):
    return asdict(style)


def style_from_dict(data):
    """Build a style from JSON data. Unknown keys are rejected; missing keys use the defaults."""
    known = {f.name for f in fields(CaptionStyle)}
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"unknown style settings: {sorted(unknown)}")
    return customize(CaptionStyle(), **data)