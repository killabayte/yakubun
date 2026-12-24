"""Render only escaped text. A reader needs no script, CDN, account or network."""
from html import escape
from pathlib import Path
from .review import INLINE


def prose(text):
    return INLINE.sub(r"<code>\1</code>", escape(text))


def render(rows, notes, language):
    ru = language.lower().split("-")[0] == "ru"
    def label(english, russian):
        return russian if ru else english

    rows = list(rows)
    style = Path(__file__).with_name("reader.css").read_text(encoding="utf-8")
    headings = [(key, a, b) for key, kind, a, b, _ in rows if key.endswith(".1")]
    count = sum(bool(row[-1]) for row in rows)
    first = next((b or a for _, kind, a, b, _ in rows if kind == "heading"), "Yakubun")
    out = [f"""<!doctype html>
<html lang="{'ru' if ru else 'en'}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{escape(first)} · Yakubun</title><style>{style}</style></head>
<body id="top"><header><b><span lang="ja">訳文</span> Yakubun</b>
<small>{label('READER EDITION', 'ИЗДАНИЕ ДЛЯ ЧТЕНИЯ')} · 01</small></header>
<main><input type="radio" name="mode" id="pair" checked><label for="pair">{label('Parallel', 'Рядом')}</label>
<input type="radio" name="mode" id="target"><label for="target">{label('Translation', 'Перевод')}</label>
<input type="radio" name="mode" id="source"><label for="source">{label('Original', 'Оригинал')}</label>
<details class="contents"><summary>{label('Contents','Оглавление')}</summary><nav>"""]
    for i, (key, a, b) in enumerate(headings, 1):
        out.append(f'<a href="#b{key}">{i:02} · {escape((b or a)[:100])}</a>')
    out.append('</nav></details>')
    if count:
        out.append(f'<aside>{label("Blocks to review", "Проверить блоки")} · {count} ')
        for key, _, _, _, flags in rows:
            if flags:
                out.append(f'<a href="#b{key}">{key}</a> ')
        out.append('</aside>')
    out.append(f"""<article><div class="row cap"><div>{label('Original', 'Оригинал')} · 原文</div>
<div>{label('Translation', 'Перевод')} · 訳文</div></div>""")
    for key, kind, a, b, flags in rows:
        first_block = key.endswith(".1")
        out.append(f'<section id="b{key}" class="{kind}{" start" if first_block else ""}">')
        if flags:
            out.append(f'<aside>{key} · {escape(", ".join(flags))}</aside>')
        if kind == "code" and a == b:
            out.append(f'<pre dir="ltr">{escape(a)}</pre>')
        else:
            tag = {"heading":"h2", "text":"p", "code":"pre"}[kind]
            if key == "1.1" and kind == "heading":
                tag = "h1"
            out.append('<div class="row">')
            for val, lang in [(a, ""), (b, language)]:
                attr = f' lang="{escape(lang)}"' if lang else ''
                content = escape(val) if kind == "code" else prose(val)
                out.append(f'<{tag}{attr} dir="auto">{content or "—"}</{tag}>')
            out.append('</div>')
        if key in notes:
            out.append(f'<details><summary>{label("Editor’s note","Заметка редактора")}</summary><p dir="auto">{prose(notes[key])}</p></details>')
        out.append('</section>')
    out.append(f'</article><footer>Yakubun · {len(rows)} {label("blocks","бл.")} <a href="#top">{label("Back to top","Наверх")} ↑</a></footer></main></body></html>')
    return '\n'.join(out)
