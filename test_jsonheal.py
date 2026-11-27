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
