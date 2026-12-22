"""Редактирование схемы и управление холстом."""

import math
import logging
import sys
from tkinter import font as tkfont

from emqos.components.fiber import FiberComponent
from emqos.ui.snapping import (
    SNAP_THRESHOLD,
    component_rect,
    compute_snap,
    find_intersecting_components,
    normalize_rect,
)

logger = logging.getLogger(__name__)


class SchemeWorkspace:
    """Редактирование схемы и управление холстом."""

    def setup_bindings(self):
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        self.canvas.bind("<Motion>", self.on_canvas_motion)
        self.canvas.bind("<Delete>", self.delete_selected)
        self.canvas.bind("<KeyPress>", self.on_key_press)
        self.canvas.bind("<Control-MouseWheel>", self.on_mouse_wheel)
        self.canvas.bind("<Control-Button-4>", self.on_mouse_wheel)
        self.canvas.bind("<Control-Button-5>", self.on_mouse_wheel)
        self.canvas.bind("<MouseWheel>", self.on_pan_wheel)
        self.canvas.bind("<Shift-MouseWheel>", self.on_pan_horizontal_wheel)
        self.canvas.bind("<Button-4>", self.on_pan_wheel)
        self.canvas.bind("<Button-5>", self.on_pan_wheel)
        self.canvas.bind("<Shift-Button-4>", self.on_pan_horizontal_wheel)
        self.canvas.bind("<Shift-Button-5>", self.on_pan_horizontal_wheel)
        self.canvas.focus_set()
        self._setup_trackpad_zoom()

    def _setup_trackpad_zoom(self):
        """Получает macOS pinch-события, которые Tk не преобразует в MouseWheel."""
        self._magnify_monitor = None
        self._scroll_monitor = None
        if sys.platform != 'darwin':
            return
        try:
            from AppKit import NSEvent, NSEventMaskMagnify, NSEventMaskScrollWheel, NSEventModifierFlagControl
        except ImportError:
            logger.warning("Жест масштабирования трекпадом недоступен: не установлен PyObjC")
            return

        def handle_magnify(event):
            try:
                x, y = self.canvas.winfo_pointerxy()
                if self.canvas.winfo_containing(x, y) != self.canvas:
                    return event
                delta = event.magnification()
                if delta:
                    self._apply_zoom(max(0.1, 1.0 + delta),
                                     x - self.canvas.winfo_rootx(), y - self.canvas.winfo_rooty())
                return None
            except Exception:
                logger.exception("Ошибка обработки жеста масштабирования")
                return event

        self._magnify_monitor = NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            NSEventMaskMagnify, handle_magnify)

        def handle_scroll(event):
            try:
                x, y = self.canvas.winfo_pointerxy()
                if (self.canvas.winfo_containing(x, y) != self.canvas or
                        event.modifierFlags() & NSEventModifierFlagControl):
                    return event
                self._pan_view(-event.scrollingDeltaX(), -event.scrollingDeltaY())
                return None
            except Exception:
                logger.exception("Ошибка обработки прокрутки трекпада")
                return event

        self._scroll_monitor = NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            NSEventMaskScrollWheel, handle_scroll)

    def _remove_trackpad_zoom(self):
        for name in ('_magnify_monitor', '_scroll_monitor'):
            monitor = getattr(self, name, None)
            if monitor is not None:
                from AppKit import NSEvent
                NSEvent.removeMonitor_(monitor)
                setattr(self, name, None)

    def _pan_view(self, dx, dy):
        self._move_view_to(self.canvas.canvasx(0) + dx, self.canvas.canvasy(0) + dy)

    @staticmethod
    def _wheel_delta(event):
        number = getattr(event, 'num', None)
        if number in (4, 5):
            return 40 if number == 4 else -40
        delta = getattr(event, 'delta', 0)
        return delta / 3 if sys.platform == 'win32' else delta * 4

    def on_pan_wheel(self, event):
        self._pan_view(0, -self._wheel_delta(event))
        return 'break'

    def on_pan_horizontal_wheel(self, event):
        self._pan_view(-self._wheel_delta(event), 0)
        return 'break'

    def on_mouse_wheel(self, event):
        if event.num == 4 or (hasattr(event, 'delta') and event.delta > 0):
            self._apply_zoom(1.1, event.x, event.y)
        elif event.num == 5 or (hasattr(event, 'delta') and event.delta < 0):
            self._apply_zoom(1 / 1.1, event.x, event.y)
        return "break"

    def zoom_in(self):
        self._apply_zoom(1.25)

    def zoom_out(self):
        self._apply_zoom(0.8)

    def _apply_zoom(self, factor, anchor_x=None, anchor_y=None):
        new_zoom = min(self.MAX_ZOOM, max(self.MIN_ZOOM, self.zoom_factor * factor))
        if new_zoom == self.zoom_factor:
            return
        anchor_x = self.canvas.winfo_width() / 2 if anchor_x is None else anchor_x
        anchor_y = self.canvas.winfo_height() / 2 if anchor_y is None else anchor_y
        world_x = self.canvas.canvasx(anchor_x) / self.zoom_factor
        world_y = self.canvas.canvasy(anchor_y) / self.zoom_factor
        self.zoom_factor = new_zoom
        self.zoom_label.config(text=f"{round(self.zoom_factor*100)}%")
        self.redraw_all()
        self._move_view_to(world_x * new_zoom - anchor_x, world_y * new_zoom - anchor_y)

    def _move_view_to(self, x, y):
        region = self.canvas.tk.splitlist(self.canvas.cget('scrollregion'))
        left, top, right, bottom = map(float, region)
        self.canvas.xview_moveto((x - left) / max(1, right - left))
        self.canvas.yview_moveto((y - top) / max(1, bottom - top))

    def _draw_component_scaled(self, component):
        component.draw(self.canvas)
        tag = f"comp_{component.id}"
        self.canvas.scale(tag, 0, 0, self.zoom_factor, self.zoom_factor)
        for item in self.canvas.find_withtag(tag):
            if self.canvas.type(item) == 'text':
                font = tkfont.Font(root=self.canvas, font=self.canvas.itemcget(item, 'font'))
                size = int(font.cget('size'))
                scaled_size = max(1, round(abs(size) * self.zoom_factor))
                font.configure(size=scaled_size if size >= 0 else -scaled_size)
                actual = font.actual()
                self.canvas.itemconfigure(item, font=(actual['family'], actual['size'],
                                                     actual['weight'], actual['slant']))

    def redraw_all(self):
        self.visualization_engine.clear()
        selected_ids = self._get_selected_ids()
        for comp in self.simulation_engine.components.values():
            comp.selected = comp.id in selected_ids
            self._draw_component_scaled(comp)
        for conn in self.simulation_engine.connections:
            self._draw_connection_scaled(conn)
        self._update_scroll_region()

    def _get_selected_ids(self):
        ids = getattr(self, "selected_components", None)
        if ids is None:
            ids = set()
            self.selected_components = ids
        if self.selected_component and self.selected_component in self.simulation_engine.components:
            ids.add(self.selected_component)
        # Удаляем несуществующие ID
        ids.intersection_update(self.simulation_engine.components.keys())
        return ids

    def _set_selection(self, comp_ids, primary=None):
        old_ids = set(self._get_selected_ids())
        new_ids = {cid for cid in comp_ids if cid in self.simulation_engine.components}
        self.selected_components = new_ids
        if primary in new_ids:
            self.selected_component = primary
        elif new_ids:
            self.selected_component = next(iter(new_ids))
        else:
            self.selected_component = None
        for cid in old_ids | new_ids:
            comp = self.simulation_engine.components.get(cid)
            if comp is not None:
                wanted = cid in new_ids
                if comp.selected != wanted:
                    comp.selected = wanted
                    self.redraw_component(comp)

    def _clear_snap_guides(self):
        self.canvas.delete("snap_guide")

    def _draw_snap_guides(self, guides):
        self._clear_snap_guides()
        z = self.zoom_factor
        for orient, pos, start, end, kind in guides:
            color = "#F472B6" if kind == "center" else "#38BDF8"
            dash = (6, 4) if kind == "center" else (4, 3)
            if orient == "v":
                self.canvas.create_line(
                    pos * z, start * z, pos * z, end * z,
                    fill=color, width=1.5, dash=dash, tags=("snap_guide",),
                )
            else:
                self.canvas.create_line(
                    start * z, pos * z, end * z, pos * z,
                    fill=color, width=1.5, dash=dash, tags=("snap_guide",),
                )
        self.canvas.tag_raise("snap_guide")

    def _draw_connection_scaled(self, conn):
        comp1_id, port1, comp2_id, port2 = conn
        comp1 = self.simulation_engine.components.get(comp1_id)
        comp2 = self.simulation_engine.components.get(comp2_id)
        if not comp1 or not comp2:
            return
        wx1, wy1 = comp1.get_port_position(port1)
        wx2, wy2 = comp2.get_port_position(port2)
        x1, y1 = int(wx1 * self.zoom_factor), int(wy1 * self.zoom_factor)
        x2, y2 = int(wx2 * self.zoom_factor), int(wy2 * self.zoom_factor)
        points = self.visualization_engine._calculate_connection_path(x1, y1, x2, y2)
        line_id = self.canvas.create_line(points, fill="#5B8CFF", width=2, smooth=True,
                                          tags=("connection", "conn_line", f"from_{comp1_id}", f"to_{comp2_id}",
                                                f"conn_{comp1_id}_{port1}_{comp2_id}_{port2}"))
        self._draw_arrow_head_scaled(points, "#5B8CFF", line_id, comp1_id, comp2_id)

    def _draw_arrow_head_scaled(self, points, color, line_id, from_id, to_id):
        if len(points) >= 4:
            x1, y1 = points[-4], points[-3]
            x2, y2 = points[-2], points[-1]
            angle = math.atan2(y2 - y1, x2 - x1)
            arrow_length = 12
            arrow_width = 8
            left_x = x2 - arrow_length * math.cos(angle - math.pi/6)
            left_y = y2 - arrow_length * math.sin(angle - math.pi/6)
            right_x = x2 - arrow_length * math.cos(angle + math.pi/6)
            right_y = y2 - arrow_length * math.sin(angle + math.pi/6)
            self.canvas.create_polygon(x2, y2, left_x, left_y, right_x, right_y,
                                       fill=color, outline="#FFFFFF", width=1,
                                       tags=("connection", "conn_line", f"from_{from_id}", f"to_{to_id}",
                                             f"conn_{from_id}_arrow_{line_id}"))

    def on_canvas_click(self, event):
        self.canvas.focus_set()
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        world_x = canvas_x / self.zoom_factor
        world_y = canvas_y / self.zoom_factor
        clicked = None
        for comp in self.simulation_engine.components.values():
            if comp.contains_point(world_x, world_y):
                clicked = comp
                break
        if clicked:
            selected_ids = self._get_selected_ids()
            shift_held = bool(getattr(event, "state", 0) & 0x0001)
            port = clicked.get_port_at_point(world_x, world_y)
            if port and clicked.ports[port]['type'] == 'output':
                self._set_selection({clicked.id}, primary=clicked.id)
                self.select_component(clicked.id)
                self.connecting = True
                self.dragging = True
                self.connection_start = (clicked.id, port, canvas_x, canvas_y)
                self.temp_line = self.canvas.create_line(
                    canvas_x, canvas_y, canvas_x, canvas_y,
                    fill="#FBBF24", width=2, dash=(4, 2),
                )
            elif shift_held:
                new_ids = set(selected_ids)
                if clicked.id in new_ids:
                    new_ids.remove(clicked.id)
                else:
                    new_ids.add(clicked.id)
                self._set_selection(new_ids, primary=clicked.id if clicked.id in new_ids else None)
                if self.selected_component:
                    self.update_properties_panel(self.simulation_engine.components[self.selected_component])
                    self.dirty_metrics = True
                    self.update_metrics_display()
                self.status_message.config(text=f"Выбрано объектов: {len(self.selected_components)}")
            elif clicked.id in selected_ids and len(selected_ids) > 1:
                # Сохраняем групповое выделение и начинаем тащить всю группу
                self.selected_component = clicked.id
                self.dragging = True
            else:
                self._set_selection({clicked.id}, primary=clicked.id)
                self.select_component(clicked.id)
                self.dragging = True

            if self.dragging and not self.connecting:
                self.drag_start = (canvas_x, canvas_y)
                self.drag_start_world = (world_x, world_y)
                self._drag_origin_world = (world_x, world_y)
                self._drag_start_positions = {
                    cid: (self.simulation_engine.components[cid].x, self.simulation_engine.components[cid].y)
                    for cid in self._get_selected_ids()
                }
        else:
            self._set_selection(set())
            self._clear_props_frame()
            self.no_selection_label.pack(pady=50)
            self.dirty_metrics = True
            self.update_metrics_display()
            # Начинаем выделение областью (marquee)
            self._selecting_box = True
            self._box_start = (canvas_x, canvas_y)
            self._selection_box_id = self.canvas.create_rectangle(
                canvas_x, canvas_y, canvas_x, canvas_y,
                outline="#5B8CFF", fill="", width=2, dash=(5, 3),
                tags=("selection_box",),
            )
        self.canvas.focus_set()   # гарантируем фокус для клавиши Delete

    def on_canvas_drag(self, event):
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        world_x = canvas_x / self.zoom_factor
        world_y = canvas_y / self.zoom_factor

        if getattr(self, "_selecting_box", False) and self._box_start and self._selection_box_id:
            sx, sy = self._box_start
            self.canvas.coords(self._selection_box_id, sx, sy, canvas_x, canvas_y)
            wx1, wy1 = sx / self.zoom_factor, sy / self.zoom_factor
            hit_ids = find_intersecting_components(
                self.simulation_engine.components,
                normalize_rect(wx1, wy1, world_x, world_y),
            )
            self._set_selection(hit_ids)
            self.canvas.tag_raise(self._selection_box_id)
            return

        if self.dragging and self._get_selected_ids():
            if self.connecting and self.temp_line:
                sx, sy = self.connection_start[2], self.connection_start[3]
                self.canvas.coords(self.temp_line, sx, sy, canvas_x, canvas_y)
                return
            origin = getattr(self, "_drag_origin_world", None)
            start_positions = getattr(self, "_drag_start_positions", None) or {}
            if origin is None or not start_positions:
                return

            total_dx = world_x - origin[0]
            total_dy = world_y - origin[1]
            moving_ids = set(start_positions.keys()) & set(self.simulation_engine.components.keys())
            if not moving_ids:
                return

            # Предварительная рамка группы в мировых координатах (без снапа)
            raw_rects = []
            for cid in moving_ids:
                comp = self.simulation_engine.components[cid]
                ox, oy = start_positions[cid]
                raw_rects.append((ox + total_dx, oy + total_dy, ox + total_dx + comp.width, oy + total_dy + comp.height))
            moving_bounds = (
                min(r[0] for r in raw_rects),
                min(r[1] for r in raw_rects),
                max(r[2] for r in raw_rects),
                max(r[3] for r in raw_rects),
            )
            targets = [
                component_rect(c) for cid, c in self.simulation_engine.components.items()
                if cid not in moving_ids
            ]
            snap_dx, snap_dy, guides = compute_snap(moving_bounds, targets, threshold=SNAP_THRESHOLD)

            for cid in moving_ids:
                comp = self.simulation_engine.components[cid]
                ox, oy = start_positions[cid]
                target_x = ox + total_dx + snap_dx
                target_y = oy + total_dy + snap_dy
                move_x = target_x - comp.x
                move_y = target_y - comp.y
                if move_x or move_y:
                    self.canvas.move(f"comp_{cid}", move_x * self.zoom_factor, move_y * self.zoom_factor)
                    comp.x = target_x
                    comp.y = target_y
                self._fast_redraw_connections_for_component(cid)

            if self.selected_component and self.selected_component in self.simulation_engine.components:
                self._quick_update_props_position(self.simulation_engine.components[self.selected_component])
            self._draw_snap_guides(guides)
            self.drag_start_world = (world_x, world_y)
            self.drag_start = (canvas_x, canvas_y)

    def on_canvas_release(self, event):
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        world_x = canvas_x / self.zoom_factor
        world_y = canvas_y / self.zoom_factor

        if getattr(self, "_selecting_box", False):
            if self._selection_box_id:
                self.canvas.delete(self._selection_box_id)
                self._selection_box_id = None
            self._selecting_box = False
            self._box_start = None
            selected_ids = self._get_selected_ids()
            if len(selected_ids) == 1:
                cid = next(iter(selected_ids))
                self.select_component(cid)
            elif len(selected_ids) > 1:
                self.status_message.config(text=f"Выбрано объектов: {len(selected_ids)}")
            return

        if self.connecting and self.temp_line and self.connection_start:
            target_comp = None
            target_port = None
            for comp in self.simulation_engine.components.values():
                if comp.id != self.connection_start[0]:
                    port = comp.get_port_at_point(world_x, world_y)
                    if port and comp.ports[port]['type'] == 'input':
                        target_comp = comp
                        target_port = port
                        break
            if target_comp:
                success = self.simulation_engine.connect_components(
                    self.connection_start[0], self.connection_start[1], target_comp.id, target_port)
                if success:
                    self._draw_connection_scaled((self.connection_start[0], self.connection_start[1],
                                                  target_comp.id, target_port))
                    self.status_message.config(text="Соединение создано")
                else:
                    self.status_message.config(text="Ошибка создания соединения", fg="#F87171")
            if self.temp_line:
                self.canvas.delete(self.temp_line)
                self.temp_line = None

        if self.dragging and not self.connecting:
            self._clear_snap_guides()
            moved_ids = list(getattr(self, "_drag_start_positions", {}) or self._get_selected_ids())
            for cid in moved_ids:
                if cid in self.simulation_engine.components:
                    self._full_redraw_connections_for_component(cid)
            self._update_scroll_region()

        self.dragging = False
        self.connecting = False
        self.connection_start = None
        self.drag_start = None
        self.drag_start_world = None
        self._drag_origin_world = None
        self._drag_start_positions = {}
        if hasattr(self, '_history_record'):
            self._history_record()

    def _full_redraw_connections_for_component(self, comp_id):
        self.canvas.delete(f"from_{comp_id}")
        self.canvas.delete(f"to_{comp_id}")
        for conn in self.simulation_engine.connections:
            if conn[0] == comp_id or conn[2] == comp_id:
                self._draw_connection_scaled(conn)

    def _fast_redraw_connections_for_component(self, comp_id):
        self._full_redraw_connections_for_component(comp_id)

    def redraw_component(self, component):
        self.canvas.delete(f"comp_{component.id}")
        self._draw_component_scaled(component)
        self._full_redraw_connections_for_component(component.id)

    def add_component(self, component_class):
        cid = self.simulation_engine.next_component_id(component_class.__name__.removesuffix("Component").lower())
        x = int(self.canvas.canvasx(self.canvas.winfo_width() / 2) / self.zoom_factor)
        y = int(self.canvas.canvasy(self.canvas.winfo_height() / 2) / self.zoom_factor)
        if component_class.__name__ == 'FiberComponent':
            comp = component_class(cid, x, y, 10.0)
        else:
            comp = component_class(cid, x, y)
        self.simulation_engine.add_component(comp)
        self._draw_component_scaled(comp)
        self.select_component(cid)
        self.update_component_list()
        self._update_scroll_region()
        self.status_message.config(text=f"Добавлен компонент: {comp.type}")
        if hasattr(self, '_history_record'):
            self._history_record()

    def delete_selected(self, event=None):
        selected_ids = list(self._get_selected_ids())
        if not selected_ids:
            return
        for cid in selected_ids:
            self.simulation_engine.remove_component(cid)
        self.selected_component = None
        self.selected_components = set()
        self._clear_snap_guides()
        # полная перерисовка холста
        self.redraw_all()
        self._clear_props_frame()
        self.no_selection_label.pack(pady=50)
        self._clear_metrics_frame()
        self.no_metrics_label.pack(pady=50)
        self.update_component_list()
        if hasattr(self, '_history_record'):
            self._history_record()
        if len(selected_ids) == 1:
            self.status_message.config(text=f"Компонент {selected_ids[0]} удалён")
        else:
            self.status_message.config(text=f"Удалено объектов: {len(selected_ids)}")

    def delete_selected_component(self):
            self.delete_selected()

    def duplicate_component(self):
        if self.selected_component and self.selected_component in self.simulation_engine.components:
            orig = self.simulation_engine.components[self.selected_component]
            comp_class = type(orig)
            new_id = self.simulation_engine.next_component_id(comp_class.__name__.removesuffix("Component").lower())
            new_comp = comp_class(new_id, orig.x + 20, orig.y + 20)
            if isinstance(orig, FiberComponent):
                new_comp.update_parameter('length', orig.parameters.get('length', 10.0))
            for k, v in orig.parameters.items():
                if k != 'length':
                    new_comp.update_parameter(k, v)
            self.simulation_engine.add_component(new_comp)
            self._draw_component_scaled(new_comp)
            self.select_component(new_id)
            self._update_scroll_region()
            self.status_message.config(text=f"Компонент {orig.id} дублирован как {new_id}")
            if hasattr(self, '_history_record'):
                self._history_record()

    def rotate_component(self):
        if self.selected_component and self.selected_component in self.simulation_engine.components:
            self.simulation_engine.components[self.selected_component].rotate(90)
            self.redraw_component(self.simulation_engine.components[self.selected_component])
            if hasattr(self, '_history_record'):
                self._history_record()

    def mirror_component(self):
        if self.selected_component and self.selected_component in self.simulation_engine.components:
            self.simulation_engine.components[self.selected_component].mirror()
            self.redraw_component(self.simulation_engine.components[self.selected_component])
            if hasattr(self, '_history_record'):
                self._history_record()

    def center_scheme(self):
        """Центрирует схему по компонентам с учётом масштаба."""
        if not self.simulation_engine.components:
            return
        # границы в мировых координатах
        min_x = min(c.x for c in self.simulation_engine.components.values())
        max_x = max(c.x + c.width for c in self.simulation_engine.components.values())
        min_y = min(c.y for c in self.simulation_engine.components.values())
        max_y = max(c.y + c.height for c in self.simulation_engine.components.values())
        world_cx = (min_x + max_x) / 2
        world_cy = (min_y + max_y) / 2

        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        new_canvas_cx = world_cx * self.zoom_factor
        new_canvas_cy = world_cy * self.zoom_factor
        self._move_view_to(new_canvas_cx - w/2, new_canvas_cy - h/2)

    def toggle_grid(self):
        self.visualization_engine.grid_enabled = not self.visualization_engine.grid_enabled
        self.canvas.delete('grid')
        if self.visualization_engine.grid_enabled:
            self.visualization_engine.draw_grid(self.canvas.winfo_width(), self.canvas.winfo_height())

    def toggle_animation(self):
        self.visualization_engine.animation_enabled = not self.visualization_engine.animation_enabled
        if self.visualization_engine.animation_enabled:
            self.visualization_engine.start_animation()
        else:
            self.visualization_engine.stop_animation()

    def toggle_power_gradient(self):
        self.visualization_engine.show_power_gradient = not self.visualization_engine.show_power_gradient

    def on_canvas_motion(self, event):
        self.mouse_coords.config(text=f"x:{int(self.canvas.canvasx(event.x)/self.zoom_factor)}, y:{int(self.canvas.canvasy(event.y)/self.zoom_factor)}")

    def on_key_press(self, event):
        if event.keysym == 'Delete':
            self.delete_selected()
        elif event.keysym.lower() == 'r':
            self.rotate_component()
        elif event.keysym.lower() == 'm':
            self.mirror_component()
        elif event.keysym == 'plus' or event.keysym == 'equal':
            self.zoom_in()
        elif event.keysym == 'minus':
            self.zoom_out()

    def _update_scroll_region(self):
        bbox = [0, 0, 0, 0]
        for comp in self.simulation_engine.components.values():
            x1, y1 = comp.x * self.zoom_factor, comp.y * self.zoom_factor
            x2, y2 = (comp.x + comp.width) * self.zoom_factor, (comp.y + comp.height) * self.zoom_factor
            if bbox[2] == 0:
                bbox = [x1 - 20, y1 - 20, x2 + 20, y2 + 20]
            else:
                bbox[0] = min(bbox[0], x1 - 20)
                bbox[1] = min(bbox[1], y1 - 20)
                bbox[2] = max(bbox[2], x2 + 20)
                bbox[3] = max(bbox[3], y2 + 20)
        if bbox[2] > 0:
            margin_x = max(100, self.canvas.winfo_width() / 2)
            margin_y = max(100, self.canvas.winfo_height() / 2)
            self.canvas.configure(scrollregion=(bbox[0] - margin_x, bbox[1] - margin_y,
                                                bbox[2] + margin_x, bbox[3] + margin_y))
        else:
            self.canvas.configure(scrollregion=(0, 0, 1000 * self.zoom_factor, 800 * self.zoom_factor))

