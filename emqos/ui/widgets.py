"""Современные скруглённые кнопки и векторные иконки (4x supersampling через Pillow)."""

import logging
import os
import tkinter as tk
from functools import lru_cache
from typing import Callable, Optional

from PIL import Image, ImageDraw, ImageFont, ImageTk

logger = logging.getLogger(__name__)

SCALE = 4  # коэффициент суперсэмплинга для идеально гладких углов и иконок

_FONT_DIRS = (
    os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
    "/usr/share/fonts/truetype/dejavu",
    "/System/Library/Fonts",
    "/System/Library/Fonts/Supplemental",
)


def _find_font_path(bold: bool = False) -> Optional[str]:
    candidates = ("seguisb.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf") if bold else (
        "segoeui.ttf", "DejaVuSans.ttf", "arial.ttf", "Arial.ttf"
    )
    for directory in _FONT_DIRS:
        for name in candidates:
            path = os.path.join(directory, name)
            if os.path.isfile(path):
                return path
    return None


@lru_cache(maxsize=32)
def _load_font(px_size: int, bold: bool = False):
    path = _find_font_path(bold=bold)
    if path:
        try:
            return ImageFont.truetype(path, px_size)
        except OSError:
            pass
    return ImageFont.load_default(size=px_size)


def _hex_to_rgba(color: str, alpha: int = 255):
    c = color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


def draw_vector_icon(draw: ImageDraw.ImageDraw, name: str, x0: int, y0: int, size: int, color: str):
    """Рисует минималистичную векторную иконку в стиле Lucide внутри квадрата (x0, y0, size)."""
    s = size
    w = max(2, int(s * 0.085))
    rgba = _hex_to_rgba(color)

    def px(fx, fy):
        return (x0 + fx * s, y0 + fy * s)

    if name == "new":
        draw.line([px(0.24, 0.14), px(0.58, 0.14), px(0.76, 0.32), px(0.76, 0.86),
                   px(0.24, 0.86), px(0.24, 0.14)], fill=rgba, width=w, joint="curve")
        draw.line([px(0.58, 0.14), px(0.58, 0.32), px(0.76, 0.32)], fill=rgba, width=w, joint="curve")
        draw.line([px(0.50, 0.46), px(0.50, 0.70)], fill=rgba, width=w)
        draw.line([px(0.38, 0.58), px(0.62, 0.58)], fill=rgba, width=w)
    elif name == "open":
        draw.line([px(0.14, 0.28), px(0.14, 0.80), px(0.86, 0.80), px(0.86, 0.36),
                   px(0.46, 0.36), px(0.38, 0.24), px(0.14, 0.24), px(0.14, 0.28)],
                  fill=rgba, width=w, joint="curve")
    elif name == "save":
        draw.rounded_rectangle([x0 + s * 0.18, y0 + s * 0.16, x0 + s * 0.82, y0 + s * 0.84],
                               radius=s * 0.08, outline=rgba, width=w)
        draw.rectangle([x0 + s * 0.30, y0 + s * 0.16, x0 + s * 0.66, y0 + s * 0.38], outline=rgba, width=w)
        draw.rectangle([x0 + s * 0.28, y0 + s * 0.56, x0 + s * 0.72, y0 + s * 0.84], outline=rgba, width=w)
    elif name == "play":
        draw.polygon([px(0.30, 0.20), px(0.80, 0.50), px(0.30, 0.80)], fill=rgba)
    elif name == "pause":
        r = s * 0.05
        draw.rounded_rectangle([x0 + s * 0.26, y0 + s * 0.20, x0 + s * 0.43, y0 + s * 0.80],
                               radius=r, fill=rgba)
        draw.rounded_rectangle([x0 + s * 0.57, y0 + s * 0.20, x0 + s * 0.74, y0 + s * 0.80],
                               radius=r, fill=rgba)
    elif name == "stop":
        draw.rounded_rectangle([x0 + s * 0.24, y0 + s * 0.24, x0 + s * 0.76, y0 + s * 0.76],
                               radius=s * 0.10, fill=rgba)
    elif name == "reset":
        bbox = [x0 + s * 0.18, y0 + s * 0.18, x0 + s * 0.82, y0 + s * 0.82]
        draw.arc(bbox, start=140, end=65, fill=rgba, width=w)
        draw.polygon([px(0.20, 0.18), px(0.20, 0.42), px(0.42, 0.38)], fill=rgba)
    elif name == "settings":
        cx, cy = x0 + s * 0.5, y0 + s * 0.5
        r_outer, r_mid, r_in = s * 0.36, s * 0.27, s * 0.12
        import math
        for i in range(8):
            ang = i * math.pi / 4
            tx = cx + math.cos(ang) * r_outer
            ty = cy + math.sin(ang) * r_outer
            draw.line([(cx + math.cos(ang) * (r_mid - w * 0.2), cy + math.sin(ang) * (r_mid - w * 0.2)),
                       (tx, ty)], fill=rgba, width=int(w * 1.6))
        draw.ellipse([cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid], fill=_hex_to_rgba("#1C212C"),
                     outline=rgba, width=w)
        draw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=rgba, width=w)
    elif name in ("zoom_in", "zoom_out", "search"):
        r = s * 0.26
        cx, cy = x0 + s * 0.44, y0 + s * 0.44
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rgba, width=w)
        draw.line([(cx + r * 0.72, cy + r * 0.72), px(0.82, 0.82)], fill=rgba, width=w)
        if name in ("zoom_in", "zoom_out"):
            draw.line([(cx - r * 0.45, cy), (cx + r * 0.45, cy)], fill=rgba, width=w)
        if name == "zoom_in":
            draw.line([(cx, cy - r * 0.45), (cx, cy + r * 0.45)], fill=rgba, width=w)
    elif name == "center":
        r = s * 0.26
        cx, cy = x0 + s * 0.5, y0 + s * 0.5
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rgba, width=w)
        draw.line([px(0.5, 0.12), px(0.5, 0.30)], fill=rgba, width=w)
        draw.line([px(0.5, 0.70), px(0.5, 0.88)], fill=rgba, width=w)
        draw.line([px(0.12, 0.5), px(0.30, 0.5)], fill=rgba, width=w)
        draw.line([px(0.70, 0.5), px(0.88, 0.5)], fill=rgba, width=w)
        d = s * 0.06
        draw.ellipse([cx - d, cy - d, cx + d, cy + d], fill=rgba)
    elif name == "lab":
        draw.line([px(0.38, 0.16), px(0.62, 0.16)], fill=rgba, width=w)
        draw.line([px(0.42, 0.16), px(0.42, 0.42), px(0.20, 0.82), px(0.80, 0.82),
                   px(0.58, 0.42), px(0.58, 0.16)], fill=rgba, width=w, joint="curve")
        draw.line([px(0.29, 0.64), px(0.71, 0.64)], fill=rgba, width=w)


def _render_icon_image(icon_name: str, icon_size: int, color: str, bg: str = "#0F1218") -> ImageTk.PhotoImage:
    big = icon_size * SCALE
    img = Image.new("RGBA", (big, big), _hex_to_rgba(bg, 255))
    draw = ImageDraw.Draw(img)
    draw_vector_icon(draw, icon_name, 0, 0, big, color)
    img = img.resize((icon_size, icon_size), Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(img)


def make_icon_photo(icon_name: str, size: int = 16, color: str = "#7D869B",
                    bg: str = "#0F1218") -> ImageTk.PhotoImage:
    """Создаёт одиночную сглаженную иконку PhotoImage (например, для строки поиска)."""
    return _render_icon_image(icon_name, size, color, bg=bg)


def _render_icon_button_image(
    width: int, height: int, radius: int, bg: str, fill: str,
    border: Optional[str], icon_name: str, icon_color: str, icon_size: int
) -> ImageTk.PhotoImage:
    bw, bh, br = width * SCALE, height * SCALE, radius * SCALE
    img = Image.new("RGBA", (bw, bh), _hex_to_rgba(bg, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [0, 0, bw - 1, bh - 1], radius=br,
        fill=_hex_to_rgba(fill, 255),
        outline=_hex_to_rgba(border, 255) if border else None,
        width=SCALE if border else 0,
    )
    bs = icon_size * SCALE
    ox, oy = (bw - bs) // 2, (bh - bs) // 2
    draw_vector_icon(draw, icon_name, ox, oy, bs, icon_color)
    img = img.resize((width, height), Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(img)


def _render_text_button_image(
    width: int, height: int, radius: int, bg: str, fill: str, border: Optional[str],
    text: str, fg: str, font_size: int, bold: bool, anchor: str,
    accent_dot: Optional[str], badge: Optional[str], badge_color: str
) -> ImageTk.PhotoImage:
    bw, bh, br = width * SCALE, height * SCALE, radius * SCALE
    img = Image.new("RGBA", (bw, bh), _hex_to_rgba(bg, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [0, 0, bw - 1, bh - 1], radius=br,
        fill=_hex_to_rgba(fill, 255),
        outline=_hex_to_rgba(border, 255) if border else None,
        width=SCALE if border else 0,
    )
    font = _load_font(font_size * SCALE, bold=bold)
    x = 12 * SCALE

    if badge:
        bfont = _load_font(max(8, font_size - 1) * SCALE, bold=True)
        bbox = draw.textbbox((0, 0), badge, font=bfont)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pad_x = 6 * SCALE
        pill_w = tw + pad_x * 2
        pill_h = 18 * SCALE
        px0 = 8 * SCALE
        py0 = (bh - pill_h) // 2
        draw.rounded_rectangle(
            [px0, py0, px0 + pill_w, py0 + pill_h],
            radius=5 * SCALE,
            fill=_hex_to_rgba(badge_color, 55),
            outline=_hex_to_rgba(badge_color, 150),
            width=SCALE,
        )
        draw.text((px0 + pill_w // 2, py0 + pill_h // 2), badge,
                  font=bfont, fill=_hex_to_rgba(badge_color, 255), anchor="mm")
        x = px0 + pill_w + 8 * SCALE
    elif accent_dot:
        r = 3.5 * SCALE
        cy = bh / 2
        cx = 13 * SCALE
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=_hex_to_rgba(accent_dot, 255))
        x = 24 * SCALE

    if anchor == "center":
        draw.text((bw / 2, bh / 2), text, font=font, fill=_hex_to_rgba(fg, 255), anchor="mm")
    else:
        draw.text((x, bh / 2), text, font=font, fill=_hex_to_rgba(fg, 255), anchor="lm")

    img = img.resize((width, height), Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(img)


class _InteractiveImageLabel(tk.Label):
    """Общая логика hover / press / click для скруглённых кнопок-изображений."""

    def __init__(self, parent, command: Optional[Callable], bg: str, **kwargs):
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0, cursor="hand2", **kwargs)
        self._command = command
        self._state = "normal"
        self._images = {}
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _set_state(self, state: str):
        self._state = state
        img = self._images.get(state) or self._images.get("normal")
        if img is not None:
            self.configure(image=img)

    def _on_enter(self, _event=None):
        self._set_state("hover")

    def _on_leave(self, _event=None):
        self._set_state("normal")

    def _on_press(self, _event=None):
        self._set_state("press")

    def _on_release(self, event):
        inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        self._set_state("hover" if inside else "normal")
        if inside and self._command:
            self._command()


class ModernIconButton(_InteractiveImageLabel):
    """Скруглённая кнопка-пиктограмма для панели инструментов."""

    def __init__(
        self, parent, icon_name: str, command: Optional[Callable] = None,
        size: int = 34, icon_size: int = 18, radius: int = 7,
        bg: str = "#0F1218", fill: str = "#1C212C",
        hover_fill: str = "#2A3346", press_fill: str = "#354059",
        border: Optional[str] = "#2A3140", hover_border: Optional[str] = "#475569",
        icon_color: str = "#C9D1E0", hover_icon_color: Optional[str] = None,
    ):
        super().__init__(parent, command=command, bg=bg)
        h_icon = hover_icon_color or icon_color
        self._images = {
            "normal": _render_icon_button_image(size, size, radius, bg, fill, border,
                                                icon_name, icon_color, icon_size),
            "hover": _render_icon_button_image(size, size, radius, bg, hover_fill, hover_border,
                                               icon_name, h_icon, icon_size),
            "press": _render_icon_button_image(size, size, radius, bg, press_fill, hover_border,
                                               icon_name, h_icon, icon_size),
        }
        self._set_state("normal")


class ModernButton(_InteractiveImageLabel):
    """Скруглённая кнопка с текстом, опциональным цветовым индикатором или бейджем."""

    def __init__(
        self, parent, text: str, command: Optional[Callable] = None,
        width: int = 190, height: int = 32, radius: int = 7,
        bg: str = "#0F1218", fill: str = "#1C212C",
        hover_fill: str = "#252D3D", press_fill: str = "#2E3950",
        border: Optional[str] = "#2A3140", hover_border: Optional[str] = "#475569",
        fg: str = "#D4DCE8", hover_fg: str = "#FFFFFF",
        font_size: int = 9, bold: bool = False, anchor: str = "w",
        accent_dot: Optional[str] = None, badge: Optional[str] = None,
        badge_color: str = "#5B8CFF",
    ):
        super().__init__(parent, command=command, bg=bg)
        self._cfg = dict(
            height=height, radius=radius, bg=bg, fill=fill, hover_fill=hover_fill,
            press_fill=press_fill, border=border, hover_border=hover_border,
            text=text, fg=fg, hover_fg=hover_fg, font_size=font_size, bold=bold,
            anchor=anchor, accent_dot=accent_dot, badge=badge, badge_color=badge_color,
        )
        self._current_width = 0
        self._rebuild(width)

    def _rebuild(self, width: int):
        if width < 20 or width == self._current_width:
            return
        self._current_width = width
        c = self._cfg
        self._images = {
            "normal": _render_text_button_image(
                width, c["height"], c["radius"], c["bg"], c["fill"], c["border"],
                c["text"], c["fg"], c["font_size"], c["bold"], c["anchor"],
                c["accent_dot"], c["badge"], c["badge_color"],
            ),
            "hover": _render_text_button_image(
                width, c["height"], c["radius"], c["bg"], c["hover_fill"], c["hover_border"],
                c["text"], c["hover_fg"], c["font_size"], c["bold"], c["anchor"],
                c["accent_dot"], c["badge"], c["badge_color"],
            ),
            "press": _render_text_button_image(
                width, c["height"], c["radius"], c["bg"], c["press_fill"], c["hover_border"],
                c["text"], c["hover_fg"], c["font_size"], c["bold"], c["anchor"],
                c["accent_dot"], c["badge"], c["badge_color"],
            ),
        }
        self._set_state(self._state)
