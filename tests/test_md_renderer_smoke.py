# tests/test_md_renderer_smoke.py
def test_md_renderer_exports():
    from ui.md_renderer import render
    assert callable(render)
