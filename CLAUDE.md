# Cardgen — генератор карт для настольных игр

## Роль Claude

Claude только проверяет код и говорит что исправить. Код пишет пользователь.

## Структура проекта

```
d:\Code\Cardgen\
├── cardgen/
│   ├── __init__.py
│   ├── config.py          # CardConfig + load_template_config()
│   ├── reader.py           # чтение Excel → list[dict]
│   ├── renderer.py         # Jinja2 + Playwright → PNG
│   ├── exporter.py         # сборка атласа и PDF
│   ├── cli.py              # CLI (typer)
│   └── ui.py               # Streamlit UI
├── templates/
│   └── example/
│       ├── card.html        # Jinja2 шаблон карты
│       └── config.py        # конфиг шаблона (width, height, dpi, cols, filters)
├── data/
│   └── example.xlsx
├── output/
├── main.py                  # точка входа для тестирования
└── pyproject.toml
```

## Архитектура

### Конфиг шаблона

Каждый шаблон хранит рядом с собой `config.py` с параметрами:
- `width`, `height` — размеры карты в пикселях
- `cols` — колонок в атласе
- `dpi` — разрешение
- `filters` — dict с Jinja2 фильтрами (имя → функция)

`cardgen/config.py` загружает этот конфиг через `load_template_config(template_path)`.

## Шаги реализации

1. [x] config.py — CardConfig + load_template_config (в процессе правки)
2. [ ] reader.py — read_excel(path) → list[dict]
3. [ ] templates/example/card.html — Jinja2 шаблон
4. [ ] templates/example/config.py — пример конфига шаблона
5. [ ] renderer.py — render_html + render_cards (Playwright)
6. [ ] exporter.py — make_atlas + make_pdf
7. [ ] main.py — точка входа для тестирования
8. [ ] cli.py — typer CLI
9. [ ] ui.py — Streamlit
10. [ ] pyproject.toml
