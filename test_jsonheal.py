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
