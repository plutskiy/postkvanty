from itertools import combinations
from unittest.mock import Mock
import tkinter as tk

import pytest

from emqos.labs.manager import LabWorkManager
from emqos.simulation.engine import SimulationEngine
from emqos.ui.workspace import SchemeWorkspace


@pytest.mark.parametrize('lab', [1, 2, 3, 4])
@pytest.mark.parametrize('zoom', [0.5, 1.0, 2.0])
def test_lab_text_and_components_do_not_overlap(lab, zoom):
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip('Tk requires a graphical display')
    try:
        canvas = tk.Canvas(root, width=800, height=600)
        canvas.pack()
        engine = SimulationEngine()
        manager = LabWorkManager(engine, Mock())
        getattr(manager, f'_setup_lab{lab}_scheme')()
        workspace = SchemeWorkspace()
        workspace.canvas = canvas
        workspace.zoom_factor = zoom
        components = list(engine.components.values())
        for component in components:
            workspace._draw_component_scaled(component)
        root.update_idletasks()
        for a, b in combinations(components, 2):
            assert (a.x + a.width <= b.x or b.x + b.width <= a.x or
                    a.y + a.height <= b.y or b.y + b.height <= a.y)
        texts = [item for item in canvas.find_all() if canvas.type(item) == 'text']
        for a, b in combinations(texts, 2):
            x1, y1, x2, y2 = canvas.bbox(a)
            u1, v1, u2, v2 = canvas.bbox(b)
            assert x2 <= u1 or u2 <= x1 or y2 <= v1 or v2 <= y1, (
                canvas.itemcget(a, 'text'), canvas.itemcget(b, 'text'))
    finally:
        root.destroy()
