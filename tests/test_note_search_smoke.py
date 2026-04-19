# tests/test_note_search_smoke.py
def test_note_search_exports():
    from ui.note_search import NoteSearch
    assert NoteSearch is not None
