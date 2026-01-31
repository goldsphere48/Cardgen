from pathlib import Path

from flask import Flask, render_template, jsonify, session, Response, request
from jinja2 import Environment, FileSystemLoader, Undefined
from openpyxl import load_workbook

from playwright.sync_api import sync_playwright

from cardgen.config import load_template_config


class EmptyUndefined(Undefined):
    def __str__(self):
        return ""
    def __iter__(self):
        return iter([])
    def __bool__(self):
        return False


def _shared_dir(template_dir: Path) -> Path:
    return template_dir.parent.parent / "shared"


def _collect_css(template_dir: Path) -> str:
    parts = []
    sd = _shared_dir(template_dir)
    if sd.is_dir():
        for f in sorted(sd.glob("*.css")):
            parts.append(f.read_text(encoding="utf-8"))
    card_css = template_dir / "card.css"
    if card_css.exists():
        parts.append(card_css.read_text(encoding="utf-8"))
    return "\n".join(parts)


def _jinja_env(template_dir: Path) -> Environment:
    search_paths = [str(template_dir)]
    sd = _shared_dir(template_dir)
    if sd.is_dir():
        search_paths.append(str(sd))
    return Environment(loader=FileSystemLoader(search_paths), undefined=EmptyUndefined)


def _render_card_html(template_dir: Path, context: dict | None = None) -> str:
    config = load_template_config(template_dir)
    css_text = _collect_css(template_dir)
    env = _jinja_env(template_dir)
    tmpl = env.get_template("card.html")
    body = tmpl.render(**(context or {}))
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
html, body {{ margin: 0; padding: 0; background: transparent; overflow: hidden; }}
.card-slot {{ width: {config.width}mm; height: {config.height}mm; overflow: hidden; }}
{css_text}
</style>
</head>
<body>
<div class="card-slot">{body}</div>
</body>
</html>"""


app = Flask(__name__)
app.secret_key = "cardgen-dev-key"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/set-directory", methods=["POST"])
def set_directory():
    data = request.get_json()
    path = data.get("path", "")
    if not path or not Path(path).is_dir():
        return jsonify(error="Invalid directory"), 400
    session["project"] = path
    return jsonify(path=path)


@app.route("/api/pick-directory", methods=["POST"])
def pick_directory():
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    directory = filedialog.askdirectory(title="Select workspace directory")
    root.destroy()

    if not directory:
        return jsonify(path=None)

    p = Path(directory)
    session["project"] = str(p)
    return jsonify(path=str(p))


@app.route("/api/templates")
def list_templates():
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    templates_dir = Path(project) / "templates"
    if not templates_dir.is_dir():
        return jsonify(templates=[])
    names = sorted(
        d.name for d in templates_dir.iterdir()
        if d.is_dir() and (d / "card.html").exists()
    )
    return jsonify(templates=names)


@app.route("/api/template-config/<name>")
def template_config(name: str):
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    template_dir = Path(project) / "templates" / name
    if not template_dir.is_dir():
        return jsonify(error="Template not found"), 404
    config = load_template_config(template_dir)
    # mm → px at 96 dpi (browser standard: 1mm = 3.7795px)
    px_per_mm = 96 / 25.4
    return jsonify(
        width_mm=config.width,
        height_mm=config.height,
        width_px=round(config.width * px_per_mm),
        height_px=round(config.height * px_per_mm),
    )


@app.route("/api/template-preview/<name>")
def template_preview(name: str):
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    template_dir = Path(project) / "templates" / name
    if not (template_dir / "card.html").exists():
        return jsonify(error="Template not found"), 404
    html = _render_card_html(template_dir)
    return Response(html, content_type="text/html; charset=utf-8")


@app.route("/api/template-mtime/<name>")
def template_mtime(name: str):
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    template_dir = Path(project) / "templates" / name
    if not template_dir.is_dir():
        return jsonify(error="Template not found"), 404
    mtime = max(
        (f.stat().st_mtime for f in template_dir.iterdir() if f.is_file()),
        default=0,
    )
    return jsonify(mtime=mtime)


@app.route("/api/data-files")
def data_files():
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    data_dir = Path(project) / "data"
    if not data_dir.is_dir():
        return jsonify(files=[])
    files = sorted(
        f.name for f in data_dir.iterdir()
        if f.is_file() and f.suffix == ".xlsx"
    )
    return jsonify(files=files)


def _read_excel(path: Path) -> list[dict]:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    if len(rows) < 2:
        return []
    headers = [str(h) if h is not None else f"col{i}" for i, h in enumerate(rows[0])]
    return [
        {h: (cell if cell is not None else "") for h, cell in zip(headers, row)}
        for row in rows[1:]
    ]


@app.route("/api/generate-deck", methods=["POST"])
def generate_deck():
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    data = request.get_json()
    template_name = data.get("template", "")
    data_file = data.get("data_file", "")
    if not template_name or not data_file:
        return jsonify(error="Template and data file required"), 400

    template_dir = Path(project) / "templates" / template_name
    if not (template_dir / "card.html").exists():
        return jsonify(error="Template not found"), 404

    xlsx_path = Path(project) / "data" / data_file
    if not xlsx_path.is_file():
        return jsonify(error="Data file not found"), 404

    rows = _read_excel(xlsx_path)
    session["deck"] = rows
    session["deck_template"] = template_name

    first_key = list(rows[0].keys())[0] if rows else None
    cards = [
        {
            "index": i,
            "label": f"Card {i + 1} — {row.get(first_key, '')}",
            "back": str(row.get("back", "")),
        }
        for i, row in enumerate(rows)
    ]
    return jsonify(cards=cards)


@app.route("/api/card-preview/<template_name>/<int:index>")
def card_preview(template_name: str, index: int):
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    deck = session.get("deck")
    if not deck or index < 0 or index >= len(deck):
        return jsonify(error="Card not found"), 404
    template_dir = Path(project) / "templates" / template_name
    if not (template_dir / "card.html").exists():
        return jsonify(error="Template not found"), 404
    html = _render_card_html(template_dir, deck[index])
    return Response(html, content_type="text/html; charset=utf-8")


@app.route("/api/export-card-png/<template_name>")
def export_card_png(template_name: str):
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    template_dir = Path(project) / "templates" / template_name
    if not (template_dir / "card.html").exists():
        return jsonify(error="Template not found"), 404
    config = load_template_config(template_dir)
    css_text = _collect_css(template_dir)
    env = _jinja_env(template_dir)
    tmpl = env.get_template("card.html")
    body = tmpl.render()
    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
html, body {{ margin: 0; padding: 0; background: transparent; }}
.card-slot {{ width: {config.width}mm; height: {config.height}mm; overflow: hidden; }}
{css_text}
</style>
</head>
<body>
<div class="card-slot" id="card">{body}</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
<script>
window.onload = async function() {{
    const el = document.getElementById('card');
    const canvas = await html2canvas(el, {{ scale: 2, useCORS: true, backgroundColor: null }});
    const a = document.createElement('a');
    a.download = '{template_name}_back.png';
    a.href = canvas.toDataURL('image/png');
    a.click();
}};
</script>
</body>
</html>"""
    return Response(html, content_type="text/html; charset=utf-8")


def _atlas_script(auto_print: bool, auto_save: bool, name: str) -> str:
    if auto_print:
        return "<script>window.onload = function() { window.print(); }</script>"
    if auto_save:
        return f"""<script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
<script>
window.onload = async function() {{
    const pages = document.querySelectorAll('.atlas-page');
    for (let i = 0; i < pages.length; i++) {{
        const canvas = await html2canvas(pages[i], {{ scale: 1, useCORS: true }});
        const a = document.createElement('a');
        a.download = '{name}' + (pages.length > 1 ? '_' + (i + 1) : '') + '.png';
        a.href = canvas.toDataURL('image/png');
        a.click();
    }}
}};
</script>"""
    return ""


@app.route("/api/atlas")
def atlas():
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    deck = session.get("deck")
    template_name = session.get("deck_template")
    if not deck or not template_name:
        return jsonify(error="No deck generated"), 400

    template_dir = Path(project) / "templates" / template_name
    if not (template_dir / "card.html").exists():
        return jsonify(error="Template not found"), 404

    cols = request.args.get("cols", 10, type=int)
    rows = request.args.get("rows", 7, type=int)
    gap = request.args.get("gap", 0, type=float)
    auto_print = request.args.get("print", 0, type=int)
    auto_save = request.args.get("save", 0, type=int)
    render_backs = request.args.get("backs", 0, type=int)
    back_tpl_name = request.args.get("back_tpl", "", type=str)

    config = load_template_config(template_dir)
    css_text = _collect_css(template_dir)
    env = _jinja_env(template_dir)
    tmpl = env.get_template("card.html")

    per_page = cols * rows
    page_w = config.width * cols + gap * (cols - 1)
    page_h = config.height * rows + gap * (rows - 1)

    # Cache for back templates
    _back_cache: dict[str, object] = {}

    def _get_back_tmpl(name: str):
        if name not in _back_cache:
            d = Path(project) / "templates" / name
            html_f = d / "card.html"
            if html_f.exists():
                back_env = _jinja_env(d)
                _back_cache[name] = back_env.get_template("card.html")
            else:
                _back_cache[name] = None
        return _back_cache[name]

    pages_html = ""
    for i in range(0, len(deck), per_page):
        chunk = deck[i:i + per_page]
        cards_html = ""
        for row in chunk:
            if render_backs:
                # Per-card back from Excel "back" column, fallback to selector
                back_name = str(row.get("back", "")) or back_tpl_name
                if back_name:
                    btmpl = _get_back_tmpl(back_name)
                    if btmpl:
                        cards_html += f'<div class="card-slot">{btmpl.render(**row)}</div>'
                        continue
            cards_html += f'<div class="card-slot">{tmpl.render(**row)}</div>'
        pages_html += f'<div class="atlas-page">{cards_html}</div>\n'

    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>Atlas — {template_name}</title>
<style>
@page {{
    size: {page_w}mm {page_h}mm;
    margin: 0;
}}
html, body {{ margin: 0; padding: 0; }}
* {{ print-color-adjust: exact; -webkit-print-color-adjust: exact; }}
.atlas-page {{
    width: {page_w}mm;
    height: {page_h}mm;
    display: grid;
    grid-template-columns: repeat({cols}, {config.width}mm);
    grid-template-rows: repeat({rows}, {config.height}mm);
    gap: {gap}mm;
    align-content: start;
    justify-content: start;
    page-break-after: always;
}}
.atlas-page:last-child {{
    page-break-after: avoid;
}}
.card-slot {{
    width: {config.width}mm;
    height: {config.height}mm;
    overflow: hidden;
}}
{css_text}
</style>
</head>
<body>
{pages_html}
{_atlas_script(auto_print, auto_save, template_name)}
</body>
</html>"""
    return Response(html, content_type="text/html; charset=utf-8")


@app.route("/api/export-pdf")
def export_pdf():
    project = session.get("project")
    if not project:
        return jsonify(error="No project open"), 400
    deck = session.get("deck")
    template_name = session.get("deck_template")
    if not deck or not template_name:
        return jsonify(error="No deck generated"), 400

    template_dir = Path(project) / "templates" / template_name
    if not (template_dir / "card.html").exists():
        return jsonify(error="Template not found"), 404

    cols = request.args.get("cols", 10, type=int)
    rows = request.args.get("rows", 7, type=int)
    gap = request.args.get("gap", 0, type=float)
    render_backs = request.args.get("backs", 0, type=int)
    back_tpl_name = request.args.get("back_tpl", "", type=str)

    config = load_template_config(template_dir)
    css_text = _collect_css(template_dir)
    env = _jinja_env(template_dir)
    tmpl = env.get_template("card.html")

    per_page = cols * rows
    page_w = config.width * cols + gap * (cols - 1)
    page_h = config.height * rows + gap * (rows - 1)

    _back_cache: dict[str, object] = {}

    def _get_back_tmpl(name: str):
        if name not in _back_cache:
            d = Path(project) / "templates" / name
            html_f = d / "card.html"
            if html_f.exists():
                back_env = _jinja_env(d)
                _back_cache[name] = back_env.get_template("card.html")
            else:
                _back_cache[name] = None
        return _back_cache[name]

    pages_html = ""
    for i in range(0, len(deck), per_page):
        chunk = deck[i:i + per_page]
        cards_html = ""
        for row in chunk:
            if render_backs:
                back_name = str(row.get("back", "")) or back_tpl_name
                if back_name:
                    btmpl = _get_back_tmpl(back_name)
                    if btmpl:
                        cards_html += f'<div class="card-slot">{btmpl.render(**row)}</div>'
                        continue
            cards_html += f'<div class="card-slot">{tmpl.render(**row)}</div>'
        pages_html += f'<div class="atlas-page">{cards_html}</div>\n'

    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
html, body {{ margin: 0; padding: 0; }}
* {{ print-color-adjust: exact; -webkit-print-color-adjust: exact; }}
.atlas-page {{
    width: {page_w}mm;
    height: {page_h}mm;
    display: grid;
    grid-template-columns: repeat({cols}, {config.width}mm);
    grid-template-rows: repeat({rows}, {config.height}mm);
    gap: {gap}mm;
    align-content: start;
    justify-content: start;
    page-break-after: always;
}}
.atlas-page:last-child {{
    page-break-after: avoid;
}}
.card-slot {{
    width: {config.width}mm;
    height: {config.height}mm;
    overflow: hidden;
}}
{css_text}
</style>
</head>
<body>
{pages_html}
</body>
</html>"""

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_content(html, wait_until="networkidle")
        pdf_bytes = page.pdf(
            width=f"{page_w}mm",
            height=f"{page_h}mm",
            margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
            print_background=True,
        )
        page.close()
        browser.close()

    suffix = "_backs" if render_backs else ""
    return Response(
        pdf_bytes,
        content_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{template_name}{suffix}.pdf"'},
    )


if __name__ == "__main__":
    app.run(debug=True)