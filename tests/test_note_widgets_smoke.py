# tests/test_note_widgets_smoke.py
def test_note_widgets_module_exports():
    import ui.note_widgets as m
    assert hasattr(m, "SlideWidget")
    assert hasattr(m, "CalloutWidget")
    assert hasattr(m, "TableWidget")
    assert hasattr(m, "CodeWidget")
    assert hasattr(m, "ImageWidget")
    assert hasattr(m, "ParagraphWidget")
    assert hasattr(m, "WIDGET_MAP")
