"""Редактирование схемы и управление холстом."""

import math

from emqos.components.fiber import FiberComponent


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
        self.canvas.focus_set()

    def on_mouse_wheel(self, event):
        if event.num == 4 or (hasattr(event, 'delta') and event.delta > 0):
            self._apply_zoom(1.1)
        elif event.num == 5 or (hasattr(event, 'delta') and event.delta < 0):
            self._apply_zoom(0.9)

    def zoom_in(self):
        self._apply_zoom(1.25)

    def zoom_out(self):
        self._apply_zoom(0.8)

    def _apply_zoom(self, factor):
        new_zoom = self.zoom_factor * factor
        if new_zoom < self.MIN_ZOOM or new_zoom > self.MAX_ZOOM:
            return
        self.zoom_factor = new_zoom
        self.zoom_label.config(text=f"{int(self.zoom_factor*100)}%")
        self.redraw_all()
        self.center_scheme()   # автоматически центрирует вид на схеме

    def redraw_all(self):
        self.visualization_engine.clear()
        for comp in self.simulation_engine.components.values():
            orig_x, orig_y = comp.x, comp.y
            comp.x, comp.y = int(orig_x * self.zoom_factor), int(orig_y * self.zoom_factor)
            comp.draw(self.canvas)
            comp.x, comp.y = orig_x, orig_y
        for conn in self.simulation_engine.connections:
            self._draw_connection_scaled(conn)
        self._update_scroll_region()
        if self.selected_component and self.selected_component in self.simulation_engine.components:
            self.simulation_engine.components[self.selected_component].selected = True
            orig = self.simulation_engine.components[self.selected_component]
            orig_x, orig_y = orig.x, orig.y
            orig.x, orig.y = int(orig_x * self.zoom_factor), int(orig_y * self.zoom_factor)
            orig.draw(self.canvas)
            orig.x, orig.y = orig_x, orig_y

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
        line_id = self.canvas.create_line(points, fill="#4299E1", width=2, smooth=True,
                                          tags=("connection", "conn_line", f"from_{comp1_id}", f"to_{comp2_id}",
                                                f"conn_{comp1_id}_{port1}_{comp2_id}_{port2}"))
        self._draw_arrow_head_scaled(points, "#4299E1", line_id, comp1_id, comp2_id)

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
            self.select_component(clicked.id)
            self.dragging = True
            self.drag_start = (canvas_x, canvas_y)
            self.drag_start_world = (world_x, world_y)
            port = clicked.get_port_at_point(world_x, world_y)
            if port and clicked.ports[port]['type'] == 'output':
                self.connecting = True
                self.connection_start = (clicked.id, port, canvas_x, canvas_y)
                self.temp_line = self.canvas.create_line(canvas_x, canvas_y, canvas_x, canvas_y,
                                                        fill="#F6E05E", width=2, dash=(4, 2))
        else:
            if self.selected_component and self.selected_component in self.simulation_engine.components:
                comp = self.simulation_engine.components[self.selected_component]
                comp.selected = False
                self.redraw_component(comp)
            self.selected_component = None
            self._clear_props_frame()
            self.no_selection_label.pack(pady=50)
            self.dirty_metrics = True
            self.update_metrics_display()
        self.canvas.focus_set()   # гарантируем фокус для клавиши Delete

    def on_canvas_drag(self, event):
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        world_x = canvas_x / self.zoom_factor
        world_y = canvas_y / self.zoom_factor
        if self.dragging and self.selected_component:
            if self.connecting and self.temp_line:
                sx, sy = self.connection_start[2], self.connection_start[3]
                self.canvas.coords(self.temp_line, sx, sy, canvas_x, canvas_y)
            else:
                comp = self.simulation_engine.components[self.selected_component]
                if self.drag_start_world is not None:
                    dwx = world_x - self.drag_start_world[0]
                    dwy = world_y - self.drag_start_world[1]
                    self.canvas.move(f"comp_{comp.id}", dwx * self.zoom_factor, dwy * self.zoom_factor)
                    comp.x += dwx
                    comp.y += dwy
                    self._fast_redraw_connections_for_component(comp.id)
                    if self.selected_component == comp.id:
                        self._quick_update_props_position(comp)
                self.drag_start_world = (world_x, world_y)
                self.drag_start = (canvas_x, canvas_y)

    def on_canvas_release(self, event):
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        world_x = canvas_x / self.zoom_factor
        world_y = canvas_y / self.zoom_factor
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
                    self.status_message.config(text="Ошибка создания соединения", fg="#F56565")
            if self.temp_line:
                self.canvas.delete(self.temp_line)
                self.temp_line = None
        if self.dragging and not self.connecting and self.selected_component:
            comp = self.simulation_engine.components[self.selected_component]
            self._full_redraw_connections_for_component(comp.id)
            self._update_scroll_region()
        self.dragging = False
        self.connecting = False
        self.connection_start = None
        self.drag_start = None
        self.drag_start_world = None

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
        orig_x, orig_y = component.x, component.y
        component.x, component.y = int(orig_x * self.zoom_factor), int(orig_y * self.zoom_factor)
        component.draw(self.canvas)
        component.x, component.y = orig_x, orig_y
        self._full_redraw_connections_for_component(component.id)

    def add_component(self, component_class):
        cid = self.simulation_engine.next_component_id(component_class.__name__.removesuffix("Component").lower())
        x = self.canvas.winfo_width() // 2 if self.canvas.winfo_width() > 0 else 200
        y = self.canvas.winfo_height() // 2 if self.canvas.winfo_height() > 0 else 200
        if component_class.__name__ == 'FiberComponent':
            comp = component_class(cid, x, y, 10.0)
        else:
            comp = component_class(cid, x, y)
        self.simulation_engine.add_component(comp)
        orig_x, orig_y = comp.x, comp.y
        comp.x, comp.y = int(orig_x * self.zoom_factor), int(orig_y * self.zoom_factor)
        comp.draw(self.canvas)
        comp.x, comp.y = orig_x, orig_y
        self.select_component(cid)
        self.update_component_list()
        self._update_scroll_region()
        self.status_message.config(text=f"Добавлен компонент: {comp.type}")

    def delete_selected(self, event=None):
        if not self.selected_component or self.selected_component not in self.simulation_engine.components:
            return
        cid = self.selected_component
        self.simulation_engine.remove_component(cid)          # удаляет компонент и все его соединения
        self.selected_component = None
        # полная перерисовка холста
        self.redraw_all()
        self._clear_props_frame()
        self.no_selection_label.pack(pady=50)
        self._clear_metrics_frame()
        self.no_metrics_label.pack(pady=50)
        self.update_component_list()
        self.status_message.config(text=f"Компонент {cid} удалён")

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
            orig_x, orig_y = new_comp.x, new_comp.y
            new_comp.x, new_comp.y = int(orig_x * self.zoom_factor), int(orig_y * self.zoom_factor)
            new_comp.draw(self.canvas)
            new_comp.x, new_comp.y = orig_x, orig_y
            self.select_component(new_id)
            self._update_scroll_region()
            self.status_message.config(text=f"Компонент {orig.id} дублирован как {new_id}")

    def rotate_component(self):
        if self.selected_component and self.selected_component in self.simulation_engine.components:
            self.simulation_engine.components[self.selected_component].rotate(90)
            self.redraw_component(self.simulation_engine.components[self.selected_component])

    def mirror_component(self):
        if self.selected_component and self.selected_component in self.simulation_engine.components:
            self.simulation_engine.components[self.selected_component].mirror()
            self.redraw_component(self.simulation_engine.components[self.selected_component])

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
        self.canvas.xview_moveto((new_canvas_cx - w/2) / max(1, self.canvas.winfo_reqwidth()))
        self.canvas.yview_moveto((new_canvas_cy - h/2) / max(1, self.canvas.winfo_reqheight()))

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
            self.canvas.configure(scrollregion=tuple(bbox))
        else:
            self.canvas.configure(scrollregion=(0, 0, 1000 * self.zoom_factor, 800 * self.zoom_factor))

