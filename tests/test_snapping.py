from types import SimpleNamespace

from emqos.ui.snapping import (
    compute_snap,
    find_intersecting_components,
    group_bounds,
    normalize_rect,
    rects_intersect,
)


def _comp(x, y, w=100, h=80):
    return SimpleNamespace(x=x, y=y, width=w, height=h)


def test_normalize_and_rects_intersect():
    assert normalize_rect(50, 40, 10, 20) == (10, 20, 50, 40)
    assert rects_intersect((0, 0, 10, 10), (10, 10, 20, 20))
    assert not rects_intersect((0, 0, 10, 10), (11, 0, 20, 10))


def test_find_intersecting_components_supports_reverse_drag():
    comps = {
        "a": _comp(0, 0, 100, 80),
        "b": _comp(150, 150, 100, 80),
        "c": _comp(400, 400, 100, 80),
    }
    # Dragging bottom-right -> top-left touching both "a" and "b"
    hit = find_intersecting_components(comps, (180, 170, 50, 40))
    assert set(hit) == {"a", "b"}


def test_compute_snap_edge_collision_left_to_right():
    target = (100, 100, 200, 180)
    moving = (206, 102, 306, 182)  # left edge 6px from target right edge
    dx, dy, guides = compute_snap(moving, [target], threshold=10)
    assert dx == -6
    assert dy == -2
    assert any(g[0] == "v" and g[1] == 200 and g[4] == "edge" for g in guides)


def test_compute_snap_center_alignment_vertical_and_horizontal():
    target = (100, 100, 200, 180)  # center (150, 140)
    moving = (104, 300, 204, 380)  # center x = 154 (4px off)
    dx, dy, guides = compute_snap(moving, [target], threshold=10)
    assert dx == -4
    assert dy == 0
    assert guides and guides[0][0] == "v" and guides[0][1] == 150 and guides[0][4] == "center"

    moving_h = (350, 95, 450, 175)  # center y = 135 (5px off)
    dx2, dy2, guides2 = compute_snap(moving_h, [target], threshold=10)
    assert dx2 == 0
    assert dy2 == 5
    assert guides2 and guides2[0][0] == "h" and guides2[0][1] == 140 and guides2[0][4] == "center"


def test_compute_snap_ignores_targets_outside_threshold():
    target = (0, 0, 100, 80)
    moving = (300, 300, 400, 380)
    dx, dy, guides = compute_snap(moving, [target], threshold=10)
    assert (dx, dy, guides) == (0.0, 0.0, [])


def test_group_bounds():
    assert group_bounds([]) is None
    bounds = group_bounds([_comp(10, 20, 100, 80), _comp(150, 0, 50, 60)])
    assert bounds == (10, 0, 200, 100)
