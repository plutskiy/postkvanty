"""Форматирование учебного Markdown в виджете Tk Text."""

import re
import tkinter as tk
from tkinter import font as tkfont


_INLINE = re.compile(r'(\*\*[^*]+\*\*|__[^_]+__|`[^`]+`|(?<!\*)\*[^*]+\*(?!\*))')
_SEPARATOR = re.compile(r'^:?-{3,}:?$')


def render_markdown(widget, source: str) -> None:
    """Отображает заголовки, выделения, списки и таблицы в текстовом виджете."""
    widget.configure(state=tk.NORMAL)
    widget.delete('1.0', tk.END)
    base = tkfont.Font(root=widget, font=widget.cget('font'))
    bold = base.copy()
    bold.configure(weight='bold')
    italic = base.copy()
    italic.configure(slant='italic')
    heading = bold.copy()
    heading.configure(size=base.cget('size') + 2)
    mono = tkfont.nametofont('TkFixedFont', root=widget).copy()
    # Tk fonts must remain alive as long as their tags are displayed.
    widget._markdown_fonts = (base, bold, italic, heading, mono)
    widget.tag_configure('md_heading', font=heading, foreground='#F1F5F9', spacing1=10, spacing3=5)
    widget.tag_configure('md_bold', font=bold)
    widget.tag_configure('md_italic', font=italic)
    widget.tag_configure('md_code', font=mono, background='#252D3D')
    widget.tag_configure('md_list', lmargin1=12, lmargin2=28)

    def inline(text, tags=()):
        pos = 0
        for match in _INLINE.finditer(text):
            widget.insert(tk.END, text[pos:match.start()], tags)
            token = match.group()
            marker = 2 if token.startswith(('**', '__')) else 1
            style = 'md_code' if token.startswith('`') else 'md_bold' if marker == 2 else 'md_italic'
            widget.insert(tk.END, token[marker:-marker], (*tags, style))
            pos = match.end()
        widget.insert(tk.END, text[pos:], tags)

    lines = source.splitlines()
    i = 0
    table_no = 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith('|') and line.strip().endswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|') and lines[i].strip().endswith('|'):
                cells = [cell.strip() for cell in lines[i].strip()[1:-1].split('|')]
                if not all(_SEPARATOR.fullmatch(cell) for cell in cells):
                    rows.append(cells)
                i += 1
            if rows:
                count = max(map(len, rows))
                widths = [max(base.measure(row[col]) if col < len(row) else 0 for row in rows) + 22 for col in range(count)]
                stops, offset = [], 0
                for width in widths[:-1]:
                    offset += width
                    stops.append(offset)
                tag = f'md_table_{table_no}'
                table_no += 1
                widget.tag_configure(tag, tabs=tuple(stops), wrap=tk.NONE, spacing1=3, spacing3=3)
                for row_index, row in enumerate(rows):
                    inline('\t'.join(row), (tag, 'md_bold') if row_index == 0 else (tag,))
                    widget.insert(tk.END, '\n', (tag,))
            continue
        heading_match = re.match(r'^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$', line)
        list_match = re.match(r'^\s*([-+*])\s+(.+)$', line)
        if heading_match:
            inline(heading_match.group(1), ('md_heading',))
        elif list_match:
            inline('• ' + list_match.group(2), ('md_list',))
        else:
            inline(line)
        widget.insert(tk.END, '\n')
        i += 1
    widget.configure(state=tk.DISABLED)
    widget.yview_moveto(0)
    widget.xview_moveto(0)
