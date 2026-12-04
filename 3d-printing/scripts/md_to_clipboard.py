"""Copy a Markdown file to the Windows clipboard as rendered HTML, for pasting into rich-text editors.

MakerWorld's description editor shows pasted Markdown raw but keeps HTML formatting. This converts the
subset our listings use (## / ### headings, paragraphs, - and 1. lists, **bold**, *italic*, [text](url))
and sets it with PowerShell's Set-Clipboard -AsHtml. Non-ASCII characters become numeric entities,
because Windows PowerShell 5.1 can miscount byte offsets in the CF_HTML header for them.

Standard library only:  bash scripts/run.sh md_to_clipboard.py description.md
"""
import argparse
import html
import re
import subprocess
import tempfile
from pathlib import Path


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'<a href="{html.escape(m[2])}">{m[1]}</a>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    return re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', text)


def convert(md):
    out, para, items, kind = [], [], [], None

    def flush():
        nonlocal para, items, kind
        if para:
            out.append(f'<p>{inline(" ".join(para))}</p>')
        if items:
            out.append(f'<{kind}>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + f'</{kind}>')
        para, items, kind = [], [], None

    for line in md.splitlines():
        s = line.strip()
        if not s:
            flush()
        elif m := re.match(r'(#{1,6})\s+(.*)', s):
            flush()
            n = len(m[1])
            out.append(f'<h{n}>{inline(m[2])}</h{n}>')
        elif m := re.match(r'(?:[-*]|(\d+)\.)\s+(.*)', s):
            new_kind = 'ol' if m[1] else 'ul'
            if para or (kind and kind != new_kind):
                flush()
            kind = new_kind
            items.append(m[2])
        elif items:
            items[-1] += ' ' + s
        else:
            para.append(s)
    flush()
    body = '\n'.join(out)
    return re.sub(r'[^\x00-\x7f]', lambda m: f'&#{ord(m[0])};', body)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('markdown', type=Path)
    ap.add_argument('--print', action='store_true', help='print the HTML instead of copying it')
    args = ap.parse_args()
    body = convert(args.markdown.read_text(encoding='utf-8'))
    if args.print:
        print(body)
        return
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='ascii') as f:
        f.write(body)
    ps = (f"$h = Get-Content -Raw '{f.name}'; Set-Clipboard -AsHtml -Value $h; "
          "$c = Get-Clipboard -TextFormatType Html -Raw; 'html chars ' + $c.Length")
    print(subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True, check=True).stdout.strip())
    Path(f.name).unlink()


if __name__ == '__main__':
    main()
