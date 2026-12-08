import pytest
from jsonheal import heal
def test_valid(): assert heal('{"a": 1}') == {"a": 1}
def test_fence(): assert heal('Sure!\n```json\n{"a": 1}\n```\nDone') == {"a": 1}
def test_trailing_comma(): assert heal('{"a": [1, 2,], }') == {"a": [1, 2]}
def test_single_quotes(): assert heal("{'a': 'x', 'b': 2}") == {"a": "x", "b": 2}
def test_unquoted_keys(): assert heal('{a: 1, b_c: "z"}') == {"a": 1, "b_c": "z"}
def test_python_literals(): assert heal('{"a": None, "b": True}') == {"a": None, "b": True}
def test_truncated(): assert heal('{"items": [{"id": 1}, {"id": 2') == {"items": [{"id": 1}, {"id": 2}]}
def test_cut_string(): assert heal('{"name": "Al') == {"name": "Al"}
def test_comment(): assert heal('{"a": 1 // note\n}') == {"a": 1}
def test_hopeless():
    with pytest.raises(ValueError): heal("no json here at all")

# regression tests: review findings
def test_trailing_prose_no_fence(): assert heal('{"a": 1} hope this helps!') == {"a": 1}
def test_prose_both_sides(): assert heal('Here you go: {"a": 1} Let me know.') == {"a": 1}
def test_none_inside_string_preserved(): assert heal('{note: "None of your business"}') == {"note": "None of your business"}
def test_true_inside_string_preserved(): assert heal('{status: "True love"}') == {"status": "True love"}
def test_url_value_plus_comment(): assert heal('{"url": "http://x.com", "a": 1 // note\n}') == {"url": "http://x.com", "a": 1}
def test_windows_path_preserved(): assert heal('{path: "C://temp/file"}') == {"path": "C://temp/file"}
def test_apostrophe_in_single_quoted(): assert heal("{'a': 'it\u2019s fine'}") == {"a": "it's fine"}
def test_block_comment(): assert heal('{"a": /* note */ 1}') == {"a": 1}
def test_unterminated_single_quote(): assert heal("{'name': 'Ali") == {"name": "Ali"}

# --- adversarial / string-edge regression tests (0.2.0) ---
import json as _json
from jsonheal import main

@pytest.mark.parametrize("text", ["", " ", "\n\n\t", "\x00\x01", "{}", "[]", "null", "0",
                                  "{" * 500, "\u202e{}", "\U0001F600", "x" * 100000])
def test_hostile_input_never_crashes_uncaught(text):
    try:
        heal(text)
    except ValueError:
        pass          # a clear refusal is fine; a crash is not

def test_deep_nesting_never_propagates_a_recursion_error():
    # Depending on the interpreter, json.loads may refuse or may parse it;
    # either way heal must return data or raise ValueError, never RecursionError.
    try:
        heal("[" * 2000 + "]" * 2000)
    except ValueError:
        pass

def test_main_deep_nesting_is_clean(tmp_path, capsys):
    p = tmp_path / "deep.json"
    p.write_text("[" * 2000 + "]" * 2000, encoding="utf-8")
    rc = main([str(p)])
    err = capsys.readouterr().err
    assert rc in (0, 1) and "Traceback" not in err and "RecursionError" not in err

def test_non_string_rejected():
    with pytest.raises(TypeError):
        heal(None)
    with pytest.raises(TypeError):
        heal(b'{"a": 1}')

def test_bom_file_is_healed(tmp_path, capsys):
    p = tmp_path / "bom.json"
    p.write_bytes(b'\xef\xbb\xbf{"a": 1}')
    assert main([str(p)]) == 0
    assert _json.loads(capsys.readouterr().out) == {"a": 1}

def test_main_missing_file_is_clean(tmp_path, capsys):
    rc = main([str(tmp_path / "nope.json")])
    err = capsys.readouterr().err
    assert rc == 2 and "no such file" in err and "Traceback" not in err

def test_main_directory_is_clean(tmp_path, capsys):
    rc = main([str(tmp_path)])
    err = capsys.readouterr().err
    assert rc == 2 and "is a directory" in err and "Traceback" not in err

def test_main_invalid_utf8_file_is_clean(tmp_path, capsys):
    p = tmp_path / "bad.json"
    p.write_bytes(b'\xff\xfe{"a": 1}')
    rc = main([str(p)])
    err = capsys.readouterr().err
    assert rc == 2 and "UTF-8" in err and "Traceback" not in err

def test_main_hopeless_input_is_prefixed_and_exits_1(tmp_path, capsys):
    p = tmp_path / "x.txt"; p.write_text("no json here at all", encoding="utf-8")
    assert main([str(p)]) == 1
    err = capsys.readouterr().err
    assert err.startswith("jsonheal: could not repair") and "Traceback" not in err

class _FakeStdin:
    def __init__(self, data): self.buffer = __import__("io").BytesIO(data)

def test_main_stdin_bytes(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", _FakeStdin(b"{'a': 1,}"))
    assert main([]) == 0
    assert _json.loads(capsys.readouterr().out) == {"a": 1}

def test_main_stdin_invalid_utf8(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", _FakeStdin(b"\xff\xfe{"))
    assert main([]) == 2
    assert "UTF-8" in capsys.readouterr().err

def test_main_stdin_text_stream(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO('{"a": 1}'))
    assert main([]) == 0
    assert _json.loads(capsys.readouterr().out) == {"a": 1}

def test_heal_roundtrip_unicode(tmp_path, capsys):
    p = tmp_path / "u.json"; p.write_text('{"name": "أحمد", "emoji": "🚀"}', encoding="utf-8")
    assert main([str(p)]) == 0
    out = capsys.readouterr().out
    assert "أحمد" in out and "🚀" in out     # ensure_ascii=False keeps it readable
