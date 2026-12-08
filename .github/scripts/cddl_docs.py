"""Publish the PLT schema and enable CDDL links in protoc-gen-doc HTML."""

import html
import re
import sys
from pathlib import Path

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name


schema_path, docs = map(Path, sys.argv[1:])
url = 'protocol-level-tokens/index.html'
output = docs / url
source = schema_path.read_text(encoding='utf-8')
formatter = HtmlFormatter(nowrap=True)
rendered = highlight(source, get_lexer_by_name('cddl'), formatter).splitlines()
anchors = set()
# Match declarations in this schema's source, not highlighted tokens or references.
rule = re.compile(r'^([A-Za-z_$@][\w.$@-]*)(?:\s*<[^>]+>)?\s*/{0,2}=(?!=)')
for index, (line, highlighted) in enumerate(zip(source.splitlines(), rendered, strict=True)):
    match = rule.match(line)
    if match and (name := match[1]) not in anchors:
        rendered[index] = f'<span id="{html.escape(name)}">{highlighted}</span>'
        anchors.add(name)

proto = docs / 'index.html'
page = proto.read_text(encoding='utf-8')


def link_schema(match):
    """Link a schema reference, failing if it names a nonexistent rule."""
    line_break, name = match.groups()
    if name and name not in anchors:
        raise SystemExit(f'Unknown CDDL rule in protobuf docs: {name}')
    prefix = '<br>' if line_break else ''
    fragment = f'#{html.escape(name)}' if name else ''
    label = html.escape(name or schema_path.name)
    return f'{prefix}CBOR schema: <a href="{url}{fragment}">{label}</a>'


# The default template leaves paragraph breaks as plain newlines in field descriptions.
page = re.sub(
    rf'(\n\n)?CBOR schema: {re.escape(schema_path.name)}(?:/([\w.$@-]+))?(?=\s|<)',
    link_schema,
    page,
)

output.parent.mkdir(parents=True, exist_ok=True)
(output.parent / schema_path.name).write_bytes(schema_path.read_bytes())
body = '\n'.join(rendered)
output.write_text(f'''<!doctype html>
<meta charset="utf-8">
<title>Protocol-level token CDDL reference</title>
<style>{formatter.get_style_defs('.highlight')}</style>
<h1>Protocol-level token CDDL reference</h1>
<p><a href="{html.escape(schema_path.name)}">Download the CDDL schema</a></p>
<pre class="highlight">{body}</pre>
''', encoding='utf-8')
proto.write_text(page, encoding='utf-8')
