import json

import pytest

from emqos.project import load_project, save_project


def project_data():
    return {
        "components": [
            {"id": "fiber", "type": "FiberComponent", "x": 0, "y": 0, "parameters": {"length": 2}},
            {"id": "splitter", "type": "BeamSplitterComponent", "x": 100, "y": 0, "polarizing": True},
        ],
        "connections": [["fiber", "output", "splitter", "input_H"]],
    }


def test_round_trip_preserves_physical_configuration(tmp_path):
    source = tmp_path / "source.emqos"
    source.write_text(json.dumps(project_data()), encoding="utf-8")
    destination = tmp_path / "dest.emqos"
    save_project(destination, load_project(source))

    decoded = load_project(destination)
    assert decoded.components["fiber"].length_km == 2
    assert decoded.components["splitter"].polarizing
    assert decoded.connections == [("fiber", "output", "splitter", "input_H")]
    assert json.loads(destination.read_text(encoding="utf-8"))["metadata"]["save_time"]


@pytest.mark.parametrize("data", [[], {"components": [1], "connections": []}])
def test_invalid_project_gives_value_error(tmp_path, data):
    file = tmp_path / "invalid.emqos"
    file.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        load_project(file)


def test_invalid_connection_rejected(tmp_path):
    file = tmp_path / "invalid.emqos"
    data = project_data()
    data["connections"][0][3] = "unknown"
    file.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="connection"):
        load_project(file)


def test_failed_atomic_save_preserves_previous_project(tmp_path, monkeypatch):
    file = tmp_path / "original.emqos"
    previous = json.dumps(project_data())
    file.write_text(previous, encoding="utf-8")
    engine = load_project(file)

    def fail_replace(source, target):
        raise OSError("replacement blocked")

    monkeypatch.setattr("emqos.project.os.replace", fail_replace)
    with pytest.raises(OSError, match="replacement blocked"):
        save_project(file, engine)
    assert file.read_text(encoding="utf-8") == previous
    assert list(tmp_path.iterdir()) == [file]
