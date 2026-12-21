import pytest
from emqos.simulation.engine import SimulationEngine
from emqos.components.laser import LaserComponent


def test_allocator_uses_first_free_index_after_deletion():
    engine = SimulationEngine()
    for i in range(1, 4):
        engine.add_component(LaserComponent(f"laser_{i}", 0, 0))
    engine.remove_component("laser_2")
    assert engine.next_component_id("laser") == "laser_2"


def test_duplicate_id_raises_without_replacing_existing_component():
    engine = SimulationEngine()
    original = LaserComponent("laser_1", 0, 0)
    engine.add_component(original)
    with pytest.raises(ValueError, match="laser_1"):
        engine.add_component(LaserComponent("laser_1", 1, 1))
    assert engine.components["laser_1"] is original


def test_workspace_reuses_deleted_id_after_add_delete_add():
    from emqos.ui.application import MainApplication
    from emqos.components.laser import LaserComponent
    from emqos.components.instruments import PowerMeterComponent

    app = MainApplication()
    app.root.withdraw()
    try:
        for _ in range(3):
            app.add_component(LaserComponent)
        laser_ids = [component_id for component_id in app.simulation_engine.components
                     if component_id.startswith("laser_")]
        assert laser_ids == ["laser_1", "laser_2", "laser_3"]

        app.add_component(PowerMeterComponent)
        meter_id = app.selected_component
        app.simulation_engine.connect_components("laser_3", "output", meter_id, "input")
        laser_3 = app.simulation_engine.components["laser_3"]
        meter = app.simulation_engine.components[meter_id]

        app.select_component("laser_2")
        app.delete_selected()
        assert "laser_2" not in app.simulation_engine.components

        app.add_component(LaserComponent)
        assert app.selected_component == "laser_2"
        assert app.simulation_engine.components["laser_3"] is laser_3
        assert app.simulation_engine.components[meter_id] is meter
        assert ("laser_3", "output", meter_id, "input") in app.simulation_engine.connections

        app.select_component("laser_3")
        app.duplicate_component()
        duplicate_id = app.selected_component
        assert duplicate_id.startswith("laser_")
        assert duplicate_id != "laser_3"
        assert app.simulation_engine.components[duplicate_id] is not laser_3
    finally:
        app.on_closing()
