#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF-чекмейкер - Генератор PDF-документов из HTML-шаблонов и CSV-данных
Поддерживает интерактивный выбор шаблонов и данных
"""

import os
import sys
import csv
import glob
import webbrowser
import subprocess
import platform
from pathlib import Path
from typing import List, Dict, Any, Optional

try:
    from weasyprint import HTML, CSS
    from weasyprint.text.fonts import FontConfiguration
except ImportError:
    print("❌ Ошибка: Не установлена библиотека WeasyPrint")
    print("Установите её командой: pip install weasyprint")
    sys.exit(1)


class PDFGenerator:
    """Класс для генерации PDF-документов из HTML-шаблонов и CSV-данных"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.output_dir = self.project_root / "output"
        self.output_dir.mkdir(exist_ok=True)
        
        # Настройка шрифтов для кириллицы
        self.font_config = FontConfiguration()
        
    def find_files(self, extension: str) -> List[Path]:
        """Находит все файлы с указанным расширением в проекте"""
        pattern = f"**/*.{extension}"
        files = list(self.project_root.glob(pattern))
        return sorted(files)
    
    def get_file_display_name(self, file_path: Path) -> str:
        """Возвращает читаемое название файла"""
        name = file_path.stem
        # Заменяем подчеркивания на пробелы и делаем заглавными первые буквы
        name = name.replace("_", " ").replace("-", " ")
        return name.title()
    
    def display_menu(self, items: List[Path], title: str) -> Optional[Path]:
        """Отображает интерактивное меню выбора файлов"""
        if not items:
            print(f"❌ {title} не найдены!")
            return None
            
        print(f"\n📋 {title}:")
        print("=" * 50)
        
        for i, item in enumerate(items, 1):
            display_name = self.get_file_display_name(item)
            print(f"{i:2d}. {display_name}")
            print(f"    📁 {item.relative_to(self.project_root)}")
        
        print("=" * 50)
        
        while True:
            try:
                choice = input(f"Выберите номер (1-{len(items)}) или 0 для выхода: ").strip()
                
                if choice == "0":
                    return None
                    
                choice_num = int(choice)
                if 1 <= choice_num <= len(items):
                    return items[choice_num - 1]
                else:
                    print(f"❌ Введите число от 1 до {len(items)}")
                    
            except ValueError:
                print("❌ Введите корректный номер")
            except KeyboardInterrupt:
                print("\n👋 Выход из программы")
                sys.exit(0)
    
    def preview_csv_data(self, csv_file: Path, max_rows: int = 5) -> List[Dict[str, str]]:
        """Показывает предварительный просмотр данных из CSV"""
        try:
            with open(csv_file, 'r', encoding='utf-8') as file:
                # Читаем все строки и очищаем их
                lines = [line.strip() for line in file.readlines() if line.strip()]
                
                if not lines:
                    print("❌ CSV-файл пуст!")
                    return []
                
                # Создаем временный файл в памяти
                import io
                csv_content = '\n'.join(lines)
                csv_io = io.StringIO(csv_content)
                
                reader = csv.DictReader(csv_io)
                rows = []
                for row in reader:
                    # Очищаем значения от None и пустых строк
                    cleaned_row = {}
                    for key, value in row.items():
                        if value is None:
                            cleaned_row[key] = ""
                        else:
                            cleaned_row[key] = str(value).strip()
                    rows.append(cleaned_row)
                
            print(f"\n📊 Предварительный просмотр данных из {csv_file.name}:")
            print("=" * 60)
            
            if not rows:
                print("❌ CSV-файл пуст!")
                return []
            
            # Показываем заголовки
            headers = list(rows[0].keys())
            print("Колонки:", " | ".join(headers))
            print("-" * 60)
            
            # Показываем первые несколько строк
            for i, row in enumerate(rows[:max_rows], 1):
                print(f"Строка {i}:")
                for key, value in row.items():
                    print(f"  {key}: {value}")
                print("-" * 40)
            
            if len(rows) > max_rows:
                print(f"... и ещё {len(rows) - max_rows} строк")
            
            return rows
            
        except Exception as e:
            print(f"❌ Ошибка при чтении CSV: {e}")
            return []
    
    def select_csv_row(self, rows: List[Dict[str, str]]) -> Optional[Dict[str, str]]:
        """Позволяет выбрать конкретную строку из CSV или все строки"""
        if not rows:
            return None
            
        print(f"\n📝 Выберите действие:")
        print("1. Обработать все строки")
        print("2. Выбрать конкретную строку")
        print("0. Отмена")
        
        while True:
            choice = input("Ваш выбор: ").strip()
            
            if choice == "0":
                return None
            elif choice == "1":
                return "all"  # Специальное значение для всех строк
            elif choice == "2":
                return self.select_single_row(rows)
            else:
                print("❌ Введите 1, 2 или 0")
    
    def select_single_row(self, rows: List[Dict[str, str]]) -> Optional[Dict[str, str]]:
        """Выбор конкретной строки из CSV"""
        print(f"\n📋 Выберите строку (1-{len(rows)}):")
        
        for i, row in enumerate(rows, 1):
            # Показываем первые несколько значений для идентификации
            preview = " | ".join(list(row.values())[:3])
            if len(preview) > 50:
                preview = preview[:47] + "..."
            print(f"{i:2d}. {preview}")
        
        while True:
            try:
                choice = int(input("Номер строки: ").strip())
                if 1 <= choice <= len(rows):
                    return rows[choice - 1]
                else:
                    print(f"❌ Введите число от 1 до {len(rows)}")
            except ValueError:
                print("❌ Введите корректный номер")
    
    def load_template(self, template_path: Path) -> str:
        """Загружает HTML-шаблон"""
        try:
            with open(template_path, 'r', encoding='utf-8') as file:
                return file.read()
        except Exception as e:
            print(f"❌ Ошибка при загрузке шаблона: {e}")
            return ""
    
    def substitute_data(self, template: str, data: Dict[str, str]) -> str:
        """Подставляет данные в шаблон"""
        result = template
        for key, value in data.items():
            placeholder = f"{{{{ {key} }}}}"
            result = result.replace(placeholder, str(value))
        return result
    
    def generate_pdf(self, html_content: str, output_path: Path) -> bool:
        """Генерирует PDF из HTML с поддержкой кириллицы"""
        try:
            # CSS для улучшения отображения кириллицы и таблиц
            css_content = """
            @page {
                size: A4;
                margin: 2cm;
            }
            
            body {
                font-family: 'Liberation Sans', 'DejaVu Sans', Arial, sans-serif;
                font-size: 12pt;
                line-height: 1.4;
            }
            
            table {
                border-collapse: collapse;
                width: 100%;
                margin: 10px 0;
            }
            
            table th, table td {
                border: 1px solid #333;
                padding: 8px;
                text-align: center;
                word-wrap: break-word;
                hyphens: auto;
            }
            
            table th {
                background-color: #f0f0f0;
                font-weight: bold;
            }
            
            .items-table td {
                text-align: left;
            }
            
            .items-table td:first-child,
            .items-table td:nth-child(3),
            .items-table td:nth-child(4),
            .items-table td:last-child {
                text-align: center;
            }
            """
            
            css = CSS(string=css_content, font_config=self.font_config)
            
            HTML(string=html_content).write_pdf(
                str(output_path),
                stylesheets=[css],
                font_config=self.font_config
            )
            
            return True
            
        except Exception as e:
            print(f"❌ Ошибка при генерации PDF: {e}")
            return False
    
    def open_file(self, file_path: Path):
        """Открывает файл в системной программе просмотра"""
        try:
            if platform.system() == "Darwin":  # macOS
                subprocess.run(["open", str(file_path)])
            elif platform.system() == "Windows":
                os.startfile(str(file_path))
            else:  # Linux
                subprocess.run(["xdg-open", str(file_path)])
        except Exception as e:
            print(f"⚠️ Не удалось открыть файл автоматически: {e}")
            print(f"Файл сохранён: {file_path}")
    
    def run(self):
        """Основной метод запуска программы"""
        print("🚀 PDF-чекмейкер запущен!")
        print("=" * 50)
        
        # Поиск HTML-шаблонов
        html_templates = self.find_files("html")
        if not html_templates:
            print("❌ HTML-шаблоны не найдены!")
            return
        
        # Выбор шаблона
        selected_template = self.display_menu(html_templates, "Доступные шаблоны")
        if not selected_template:
            return
        
        print(f"✅ Выбран шаблон: {self.get_file_display_name(selected_template)}")
        
        # Поиск CSV-файлов
        csv_files = self.find_files("csv")
        if not csv_files:
            print("❌ CSV-файлы не найдены!")
            return
        
        # Выбор CSV-файла
        selected_csv = self.display_menu(csv_files, "Доступные CSV-файлы")
        if not selected_csv:
            return
        
        print(f"✅ Выбран файл данных: {self.get_file_display_name(selected_csv)}")
        
        # Предварительный просмотр данных
        csv_data = self.preview_csv_data(selected_csv)
        if not csv_data:
            return
        
        # Выбор строк для обработки
        selected_rows = self.select_csv_row(csv_data)
        if not selected_rows:
            return
        
        # Загрузка шаблона
        template_content = self.load_template(selected_template)
        if not template_content:
            return
        
        # Обработка данных
        if selected_rows == "all":
            rows_to_process = csv_data
            print(f"\n🔄 Обработка всех {len(rows_to_process)} строк...")
        else:
            rows_to_process = [selected_rows]
            print(f"\n🔄 Обработка выбранной строки...")
        
        # Генерация PDF-файлов
        generated_files = []
        
        for i, row_data in enumerate(rows_to_process, 1):
            print(f"📄 Генерация документа {i}/{len(rows_to_process)}...")
            
            # Подстановка данных в шаблон
            html_content = self.substitute_data(template_content, row_data)
            
            # Создание имени файла
            template_name = selected_template.stem
            if selected_rows == "all":
                filename = f"{template_name}_{i:03d}.pdf"
            else:
                # Используем данные из строки для имени файла
                first_value = list(row_data.values())[0] if row_data else "document"
                safe_name = "".join(c for c in str(first_value) if c.isalnum() or c in (' ', '-', '_')).rstrip()
                filename = f"{template_name}_{safe_name}.pdf"
            
            output_path = self.output_dir / filename
            
            # Генерация PDF
            if self.generate_pdf(html_content, output_path):
                generated_files.append(output_path)
                print(f"✅ Создан: {filename}")
            else:
                print(f"❌ Ошибка при создании: {filename}")
        
        # Результаты
        if generated_files:
            print(f"\n🎉 Успешно создано {len(generated_files)} PDF-файлов!")
            print(f"📁 Папка: {self.output_dir}")
            
            # Открытие первого файла
            if generated_files:
                print(f"🔍 Открываю первый файл...")
                self.open_file(generated_files[0])
        else:
            print("\n❌ Не удалось создать ни одного PDF-файла")


def main():
    """Точка входа в программу"""
    try:
        generator = PDFGenerator()
        generator.run()
    except KeyboardInterrupt:
        print("\n👋 Программа прервана пользователем")
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
