# Cardgen

Генератор карт для настольных игр. Шаблон карты создаётся на HTML + CSS + Jinja2, данные берутся из Excel-таблицы, рендерится колода.

## Как это работает

1. Создайте шаблон карты на HTML/CSS с Jinja2-подстановками
2. Заполните данные карт в Excel-таблице
3. Cardgen подставляет данные в шаблон и рендерит каждую карту через Playwright
4. Экспортируйте колоду в PDF, спрайт-атлас или формат Tabletop Simulator

## Структура проекта

```
cardgen/
  config.py        # загрузка конфига шаблона
  reader.py        # Excel -> list[dict]
  renderer.py      # Jinja2 + Playwright -> PNG
  exporter.py      # сборка атласа / PDF
  cli.py           # CLI (typer)
  ui.py            # Web UI (Flask)
templates/
  example/
    card.html      # Jinja2-шаблон карты
    card.css
    config.yaml    # размеры карты, dpi
data/
  example.xlsx     # пример данных
```

## Использование

### CLI

```bash
python -m cardgen.cli render --template templates/example --data data/example.xlsx --output output/
```

### Web UI

```bash
flask --app cardgen.ui run
```

## Стек

- **Python 3.12+**
- **Jinja2** — шаблонизация HTML
- **Playwright** — рендер HTML/CSS в PNG
- **pandas + openpyxl** — чтение данных из Excel
- **Pillow** — обработка изображений, сборка спрайт-атласа
- **pypdf** — экспорт в PDF
- **Typer** — CLI-интерфейс
- **Flask** — веб-интерфейс
- **PyYAML** — конфиг шаблонов

## Установка

```bash
pip install -e .
playwright install chromium
```
