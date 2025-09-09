#!/bin/bash
# Скрипт запуска PDF-чекмейкера

echo "🚀 Запуск PDF-чекмейкера..."

# Проверяем наличие виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv
fi

# Активируем виртуальное окружение
echo "🔧 Активация виртуального окружения..."
source venv/bin/activate

# Проверяем установку WeasyPrint в виртуальном окружении
if ! python3 -c "import weasyprint" 2>/dev/null; then
    echo "📥 Установка WeasyPrint в виртуальное окружение..."
    pip install weasyprint
fi

# Запускаем скрипт
echo "▶️ Запуск генератора..."
python3 pdf_generator.py
