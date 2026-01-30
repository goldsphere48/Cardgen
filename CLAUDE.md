# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Обзор

Cardgen — генератор карт для настольных игр. Шаблон карты на HTML/CSS/Jinja2, данные из Excel, рендер через Playwright в PNG, экспорт в PDF / спрайт-атлас / Tabletop Simulator.

## Команды

При установки зависимостей, устанавливаться они должны в локальный .venv. 
То есть сначала надо создать .venv и активировать его.

```bash
# Установка
pip install -e .
playwright install chromium

# Запуск тестового скрипта
python main.py

# CLI
cardgen render --template templates/example --data data/example.xlsx --output output/

# Web UI
flask --app cardgen.ui run
```

## Архитектура

**Пайплайн данных:**
```
Excel → reader.py → list[dict] → renderer.py (Jinja2 + Playwright) → PNG → exporter.py → PDF / атлас
```

**Рабочая директория** находится вне этого проекта, на стороне пользователя. В UI пользователь выбирает рабочую директорию, и приложение работает с файлами из неё. Структура рабочей директории:
```
workspace/
  templates/         # шаблоны карт
    <name>/
      card.html      # Jinja2-шаблон карты (только содержимое, без обёртки)
      card.css       # стили карты
      config.yaml    # размеры карты (width, height, dpi)
  shared/            # общие HTML/CSS фрагменты
  data/              # Excel-файлы с данными
  output/            # результаты рендера
```

Конфиг загружается через `load_template_config(template_path)` из `cardgen/config.py` в датакласс `CardConfig`.

**Интерфейсы:** CLI на Typer (`cardgen/cli.py`), Web UI на Flask (`cardgen/ui.py`).

## Стек

Python 3.11+, Jinja2, Playwright, pandas + openpyxl, Pillow, pypdf, Typer, Flask, PyYAML.

