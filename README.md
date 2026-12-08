# jsonheal

Repair the broken JSON that language models return. Pure Python, no dependencies.

Fixes: markdown code fences and chatter around the JSON, trailing commas, single quotes, unquoted keys, `None`/`True`/`False`, comments, smart quotes, and output that was cut off mid-way (open strings, arrays and objects get closed).

```python
from jsonheal import heal

heal("Sure! ```json\n{'name': 'Ali', tags: ['a', 'b',],}\n```")
# {'name': 'Ali', 'tags': ['a', 'b']}

heal('{"items": [{"id": 1}, {"id": 2')
# {'items': [{'id': 1}, {'id': 2}]}
```

CLI:

```
cat llm_output.txt | python -m jsonheal
```

Valid JSON is returned untouched. If nothing sensible can be recovered it raises `ValueError`. Truncated output is repaired structurally, so check that the data you get back is complete enough for your use. The CLI reads files and stdin as UTF-8, strips a BOM if present, and exits 2 with one line on stderr for a missing file, a directory or non-UTF-8 input, never a traceback; input it cannot repair exits 1 with a `jsonheal:` message.

## Install

```
pip install jsonheal
```

Or copy `jsonheal.py` into your project, it has no dependencies.

## Test

```
python -m pytest
```

MIT licensed.
