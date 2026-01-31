# Cardgen

![Cardgen UI](image.png)

A card generator for tabletop games. Card templates are built with HTML + CSS + Jinja2, data comes from Excel spreadsheets, and decks are rendered via Playwright.

## How it works

1. Create a card template using HTML/CSS with Jinja2 placeholders
2. Fill in card data in an Excel spreadsheet
3. Cardgen injects data into the template and renders each card via Playwright
4. Export the deck as PDF, sprite atlas, or Tabletop Simulator format

## Project structure

```
cardgen/
  config.py        # template config loader
  reader.py        # Excel -> list[dict]
  renderer.py      # Jinja2 + Playwright -> PNG
  exporter.py      # atlas / PDF assembly
  ui.py            # Web UI (Flask)
templates/
  example/
    card.html      # Jinja2 card template
    card.css
    config.yaml    # card dimensions, dpi
data/
  example.xlsx     # sample data
```

## Usage

```bash
flask --app cardgen.ui run
```

## Stack

- **Python 3.12+**
- **Jinja2** — HTML templating
- **Playwright** — HTML/CSS to PNG rendering
- **pandas + openpyxl** — Excel data reading
- **Pillow** — image processing, sprite atlas assembly
- **pypdf** — PDF export
- **Flask** — web interface
- **PyYAML** — template config

## Installation

```bash
pip install -e .
playwright install chromium
```
