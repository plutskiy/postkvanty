from types import SimpleNamespace
from unittest.mock import Mock, patch

from emqos.ui.inspector import ComponentInspector


def test_plot_list_tracks_current_lab_and_opens_saved_figure():
    app = ComponentInspector()
    first = SimpleNamespace(axes=[SimpleNamespace(get_title=lambda: 'График шага')])
    second = SimpleNamespace(axes=[SimpleNamespace(get_title=lambda: 'Другой график')])
    app.lab_manager = SimpleNamespace(current_lab_work=1, lab_data={
        1: {'plots': {'step_0': first}}, 2: {'plots': {'step_1': second}},
    }, _save_plot=Mock())
    app.lab_plots_frame = Mock()
    app.lab_plots_frame.winfo_children.return_value = []
    app._lab_plots_signature = None
    app._show_plot = Mock()
    with patch('emqos.ui.inspector.tk.Label'), patch('emqos.ui.inspector.ModernButton') as button:
        app._refresh_lab_plots()
        command = button.call_args.kwargs['command']
        command()
        assert app._show_plot.call_args.args[:2] == (first, 'График шага')
        app._show_plot.call_args.args[2]()
        app.lab_manager._save_plot.assert_called_once_with(first, 'График шага')
        app.lab_manager.current_lab_work = 2
        app._refresh_lab_plots()
        assert button.call_args.kwargs['text'] == 'Другой график'
        app.lab_manager.current_lab_work = 1
        app._refresh_lab_plots()
        assert button.call_args.kwargs['text'] == 'График шага'


def test_new_metric_names_cause_metrics_view_rebuild():
    app = ComponentInspector()
    component = SimpleNamespace(id='laser', type='Лазер', get_performance_metrics=lambda: {
        'power': [1], 'frequency': [2],
    })
    app.simulation_engine = SimpleNamespace(components={'laser': component})
    app.selected_component = app.current_metrics_comp = 'laser'
    app.metric_labels = {'power': {'value': Mock()}}
    app.metrics_frame = Mock()
    app._refresh_lab_plots = Mock()
    app._clear_metrics_frame = Mock()
    with patch('emqos.ui.inspector.tk.Frame'), patch('emqos.ui.inspector.tk.Label'):
        app.update_metrics_display()
    assert set(app.metric_labels) == {'power', 'frequency'}
    app._clear_metrics_frame.assert_called_once()
