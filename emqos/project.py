"""Portable JSON project serialization helpers."""

import json
import logging
import math
import os
import tempfile
from copy import deepcopy
from datetime import datetime
from pathlib import Path

from emqos.components.active import OpticalAmplifierComponent, PhaseModulatorComponent
from emqos.components.detector import SPDComponent
from emqos.components.fiber import FiberComponent
from emqos.components.instruments import PowerMeterComponent, SpectrumAnalyzerComponent
from emqos.components.laser import LaserComponent
from emqos.components.passive import AttenuatorComponent, BeamSplitterComponent, CirculatorComponent, FaradayMirrorComponent
from emqos.simulation.engine import SimulationEngine

logger = logging.getLogger(__name__)

COMPONENT_TYPES = {
    cls.__name__: cls for cls in (
        OpticalAmplifierComponent, PhaseModulatorComponent, SPDComponent, FiberComponent,
        PowerMeterComponent, SpectrumAnalyzerComponent, LaserComponent, AttenuatorComponent,
        BeamSplitterComponent, CirculatorComponent, FaradayMirrorComponent,
    )
}


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def load_project(path: str | Path) -> SimulationEngine:
    logger.info("Загрузка проекта %s", path)
    try:
        engine = _load_project(path)
    except Exception:
        logger.exception("Не удалось загрузить проект %s", path)
        raise
    logger.info("Проект загружен: %d компонентов, %d соединений",
                len(engine.components), len(engine.connections))
    return engine


def _load_project(path: str | Path) -> SimulationEngine:
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    return scheme_from_data(data)


def scheme_from_data(data) -> SimulationEngine:
    if not isinstance(data, dict) or not isinstance(data.get("components"), list) or not isinstance(data.get("connections"), list):
        raise ValueError("Project must contain components and connections arrays")
    engine = SimulationEngine()
    for cdata in data["components"]:
        if not isinstance(cdata, dict):
            raise ValueError("Invalid component data")
        try:
            ctype = COMPONENT_TYPES[cdata["type"]]
        except (KeyError, TypeError) as exc:
            raise ValueError("Unknown component type") from exc
        if not isinstance(cdata.get("id"), str) or not cdata["id"].strip():
            raise ValueError("Invalid component ID")
        if not all(_number(cdata.get(axis)) for axis in ("x", "y")):
            raise ValueError("Invalid component ID or coordinates")
        parameters = cdata.get("parameters", {})
        if not isinstance(parameters, dict):
            raise ValueError("Invalid component parameters")
        kwargs = {}
        if ctype is FiberComponent:
            length = parameters.get("length", cdata.get("length_km", 10.0))
            if not _number(length) or length < 0:
                raise ValueError("Invalid fiber length")
            kwargs["length_km"] = length
        elif ctype is BeamSplitterComponent:
            polarizing = cdata.get("polarizing", False)
            if not isinstance(polarizing, bool):
                raise ValueError("Invalid polarizing setting")
            kwargs["polarizing"] = polarizing
        comp = ctype(cdata["id"], cdata["x"], cdata["y"], **kwargs)
        label = cdata.get("label", comp.id)
        rotation = cdata.get("rotation", 0)
        mirrored = cdata.get("mirrored", False)
        if not isinstance(label, str) or not _number(rotation) or not isinstance(mirrored, bool):
            raise ValueError("Invalid component appearance")
        comp.label, comp.rotation, comp.mirrored = label, rotation, mirrored
        for name, value in parameters.items():
            default = comp.parameters.get(name)
            if _number(default) and not _number(value):
                raise ValueError(f"Invalid parameter {name}")
            try:
                comp.update_parameter(name, value)
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid parameter {name}") from exc
        engine.add_component(comp)
    for connection in data["connections"]:
        if not isinstance(connection, (list, tuple)) or len(connection) != 4 or not all(isinstance(part, str) for part in connection):
            raise ValueError(f"Invalid connection: {connection}")
        if not engine.connect_components(*connection):
            raise ValueError(f"Invalid connection: {connection}")
    return engine


def save_project(path: str | Path, engine: SimulationEngine) -> None:
    logger.info("Сохранение проекта %s (%d компонентов)", path, len(engine.components))
    try:
        _save_project(path, engine)
    except Exception:
        logger.exception("Не удалось сохранить проект %s", path)
        raise


def _save_project(path: str | Path, engine: SimulationEngine) -> None:
    path = Path(path)
    data = scheme_to_data(engine)
    data["metadata"] = {"version": "4.0", "save_time": datetime.now().isoformat()}
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False, dir=path.parent) as file:
            temporary = file.name
            json.dump(data, file, indent=2, ensure_ascii=False, default=str)
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def scheme_to_data(engine: SimulationEngine):
    """Independent snapshot of editable scheme configuration, without simulation data."""
    return deepcopy({
        "components": [
            {"id": cid, "type": type(comp).__name__, "x": comp.x, "y": comp.y,
             "parameters": comp.parameters, "label": comp.label,
             "rotation": comp.rotation, "mirrored": comp.mirrored,
             **({"polarizing": comp.polarizing} if isinstance(comp, BeamSplitterComponent) else {})}
            for cid, comp in engine.components.items()
        ],
        "connections": engine.connections,
    })
