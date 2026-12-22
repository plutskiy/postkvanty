"""Геометрия привязки (collision/edge snap), выравнивания по центру и выделения областью."""

from typing import Dict, Iterable, List, Optional, Tuple

Rect = Tuple[float, float, float, float]  # (x1, y1, x2, y2)
Guide = Tuple[str, float, float, float, str]  # (orient 'v'|'h', pos, start, end, kind 'center'|'edge')

SNAP_THRESHOLD = 10.0
GUIDE_MARGIN = 18.0


def normalize_rect(x1: float, y1: float, x2: float, y2: float) -> Rect:
    return (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))


def rects_intersect(a: Rect, b: Rect) -> bool:
    return not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])


def component_rect(comp) -> Rect:
    return (float(comp.x), float(comp.y), float(comp.x + comp.width), float(comp.y + comp.height))


def group_bounds(components: Iterable) -> Optional[Rect]:
    comps = list(components)
    if not comps:
        return None
    rects = [component_rect(c) for c in comps]
    return (
        min(r[0] for r in rects),
        min(r[1] for r in rects),
        max(r[2] for r in rects),
        max(r[3] for r in rects),
    )


def find_intersecting_components(components: Dict[str, object], rect: Rect) -> List[str]:
    norm = normalize_rect(*rect)
    return [
        cid for cid, comp in components.items()
        if rects_intersect(component_rect(comp), norm)
    ]


def _pick_best_candidate(candidates):
    """Выбирает ближайший кандидат; при равенстве приоритет у меньшего priority."""
    if not candidates:
        return None
    return min(candidates, key=lambda item: (item[0], item[1]))


def compute_snap(
    moving: Rect,
    targets: Iterable[Rect],
    threshold: float = SNAP_THRESHOLD,
) -> Tuple[float, float, List[Guide]]:
    """Вычисляет смещение (snap_dx, snap_dy) и направляющие линии.

    Поддерживает:
    - прилипание гранями при касании / приближении (коллизия границ);
    - выравнивание по центру (X и Y).
    """
    mx1, my1, mx2, my2 = moving
    mcx = (mx1 + mx2) / 2.0
    mcy = (my1 + my2) / 2.0

    x_candidates = []  # (abs_dist, priority, delta, guide_x, target_rect, kind)
    y_candidates = []  # (abs_dist, priority, delta, guide_y, target_rect, kind)

    for target in targets:
        tx1, ty1, tx2, ty2 = target
        tcx = (tx1 + tx2) / 2.0
        tcy = (ty1 + ty2) / 2.0

        # --- Выравнивание центров ---
        dx_c = tcx - mcx
        if abs(dx_c) <= threshold:
            x_candidates.append((abs(dx_c), 1, dx_c, tcx, target, "center"))

        dy_c = tcy - mcy
        if abs(dy_c) <= threshold:
            y_candidates.append((abs(dy_c), 1, dy_c, tcy, target, "center"))

        # --- Прилипание при касании / коллизии граней ---
        # priority=0 для стыковки вплотную (left<->right, top<->bottom)
        vert_overlap = not (my2 < ty1 - threshold or my1 > ty2 + threshold)
        horiz_overlap = not (mx2 < tx1 - threshold or mx1 > tx2 + threshold)

        if vert_overlap:
            for delta, gx, prio in (
                (tx2 - mx1, tx2, 0),  # левый край к правому краю цели
                (tx1 - mx2, tx1, 0),  # правый край к левому краю цели
                (tx1 - mx1, tx1, 2),  # левые края
                (tx2 - mx2, tx2, 2),  # правые края
            ):
                if abs(delta) <= threshold:
                    x_candidates.append((abs(delta), prio, delta, gx, target, "edge"))

        if horiz_overlap:
            for delta, gy, prio in (
                (ty2 - my1, ty2, 0),  # верхний край к нижнему краю цели
                (ty1 - my2, ty1, 0),  # нижний край к верхнему краю цели
                (ty1 - my1, ty1, 2),  # верхние края
                (ty2 - my2, ty2, 2),  # нижние края
            ):
                if abs(delta) <= threshold:
                    y_candidates.append((abs(delta), prio, delta, gy, target, "edge"))

    snap_dx = 0.0
    snap_dy = 0.0
    guides: List[Guide] = []

    best_x = _pick_best_candidate(x_candidates)
    if best_x is not None:
        _, _, snap_dx, gx, target, kind = best_x
        y_start = min(my1, target[1]) - GUIDE_MARGIN
        y_end = max(my2, target[3]) + GUIDE_MARGIN
        guides.append(("v", gx, y_start, y_end, kind))

    best_y = _pick_best_candidate(y_candidates)
    if best_y is not None:
        _, _, snap_dy, gy, target, kind = best_y
        x_start = min(mx1, target[0]) - GUIDE_MARGIN
        x_end = max(mx2, target[2]) + GUIDE_MARGIN
        guides.append(("h", gy, x_start, x_end, kind))

    return snap_dx, snap_dy, guides
