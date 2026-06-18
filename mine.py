# main.py
import flet as ft
import threading
from file_loader import load_urls
from checker import check_urls_batch


class SiteCheckerApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Проверка доступности сайтов"
        self.page.window.width = 900
        self.page.window.height = 700
        self.page.padding = 20
        self.page.theme_mode = ft.ThemeMode.LIGHT
        
        self.file_path = None
        self.is_running = False
        
        self._build_ui()
    
    def _build_ui(self):
        """Создаёт интерфейс приложения"""
        
        # Таблица результатов
        self.results_table = ft.DataTable(
            width=850,
            columns=[
                ft.DataColumn(ft.Text("URL", weight=ft.FontWeight.BOLD, size=14)),
                ft.DataColumn(ft.Text("Статус", weight=ft.FontWeight.BOLD, size=14)),
                ft.DataColumn(ft.Text("Код ответа", weight=ft.FontWeight.BOLD, size=14)),
            ],
            rows=[]
        )
        
        # Прогресс-бар
        self.progress_bar = ft.ProgressBar(width=850, value=0, color=ft.Colors.BLUE)
        self.progress_text = ft.Text("Готов к работе", size=12, color=ft.Colors.GREY_700)
        
        # Статистика
        self.stats_text = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
        
        # Имя выбранного файла
        self.file_name_text = ft.Text("Файл не выбран", size=12, italic=True, color=ft.Colors.GREY)
        
        # Кнопка выбора файла (async обработчик)
        self.btn_pick_file = ft.Button(
            content="📁 Выбрать файл с URL",
            icon=ft.Icons.FOLDER_OPEN,
            on_click=self._pick_file
        )
        
        # Кнопка запуска проверки
        self.btn_start = ft.Button(
            content="▶ Начать проверку",
            icon=ft.Icons.PLAY_ARROW,
            bgcolor=ft.Colors.GREEN_100,
            on_click=self._start_check,
            disabled=True
        )
        
        # Кнопка очистки
        self.btn_clear = ft.Button(
            content="🗑 Очистить",
            icon=ft.Icons.DELETE,
            on_click=self._clear_results
        )
        
        # Собираем интерфейс
        self.page.add(
            ft.Text("Проверка доступности сайтов", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(),
            
            ft.Row([
                self.btn_pick_file,
                self.btn_start,
                self.btn_clear,
            ], spacing=10, alignment=ft.MainAxisAlignment.START),
            
            self.file_name_text,
            ft.Container(height=10),
            
            self.progress_text,
            self.progress_bar,
            ft.Container(height=5),
            self.stats_text,
            ft.Container(height=15),
            
            # Используем ft.Column для прокрутки
            ft.Column(
                controls=[self.results_table],
                scroll=ft.ScrollMode.AUTO,
                height=450,
                expand=True
            )
        )
    
    # === НОВЫЙ API: async обработчик для выбора файла ===
    async def _pick_file(self, e):
        """Асинхронный обработчик выбора файла"""
        # Создаём FilePicker и сразу вызываем pick_files
        file_picker = ft.FilePicker()
        files = await file_picker.pick_files(
            allowed_extensions=["txt"],
            dialog_title="Выберите текстовый файл со списком URL",
            allow_multiple=False
        )
        
        # Если файл выбран
        if files and len(files) > 0:
            self.file_path = files[0].path
            self.file_name_text.value = f"✓ Выбран файл: {files[0].name}"
            self.file_name_text.color = ft.Colors.GREEN_700
            self.btn_start.disabled = False
            self.page.update()
    
    def _clear_results(self, e):
        """Очистка результатов"""
        self.results_table.rows.clear()
        self.progress_bar.value = 0
        self.progress_text.value = "Готов к работе"
        self.stats_text.value = ""
        self.page.update()
    
    def _start_check(self, e):
        """Запуск проверки в отдельном потоке"""
        if not self.file_path or self.is_running:
            return
        
        self.is_running = True
        self.btn_start.disabled = True
        self.btn_pick_file.disabled = True
        self.results_table.rows.clear()
        self.progress_bar.value = 0
        self.stats_text.value = ""
        self.page.update()
        
        # Запускаем в отдельном потоке, чтобы GUI не зависал
        thread = threading.Thread(target=self._check_worker, daemon=True)
        thread.start()
    
    def _check_worker(self):
        """Рабочий поток для проверки URL"""
        try:
            # Загружаем URL из файла
            urls = load_urls(self.file_path)
            total = len(urls)
            
            self._update_progress_text(f"Загружено {total} URL. Начинаю проверку...")
            
            available_count = 0
            unavailable_count = 0
            
            # Функция обратного вызова для прогресса
            def on_progress(current, total_count):
                progress = current / total_count
                self._update_progress_bar(progress, current, total_count)
            
            # Запускаем многопоточную проверку
            results = check_urls_batch(urls, progress_callback=on_progress)
            
            # Добавляем результаты в таблицу
            for url, is_available, status in results:
                self._add_result_row(url, is_available, status)
                if is_available:
                    available_count += 1
                else:
                    unavailable_count += 1
            
            # Финальное обновление
            self._update_stats(available_count, unavailable_count)
            self._update_progress_text(f"✓ Проверка завершена! Обработано {total} URL")
            self.progress_bar.color = ft.Colors.GREEN
        
        except Exception as e:
            self._update_progress_text(f"✗ Ошибка: {str(e)}")
            self.progress_bar.color = ft.Colors.RED
        
        finally:
            self.is_running = False
            self._set_buttons_enabled(True)
    
    def _add_result_row(self, url: str, is_available: bool, status):
        """Добавляет строку в таблицу результатов"""
        if is_available:
            status_text = ft.Text("✓ ДОСТУПЕН", color=ft.Colors.GREEN_800, weight=ft.FontWeight.BOLD)
            row_color = ft.Colors.GREEN_50
        else:
            status_text = ft.Text("✗ НЕДОСТУПЕН", color=ft.Colors.RED_800, weight=ft.FontWeight.BOLD)
            row_color = ft.Colors.RED_50
        
        status_info = str(status) if not isinstance(status, str) else status
        
        row = ft.DataRow(
            cells=[
                ft.DataCell(ft.Text(url, size=13)),
                ft.DataCell(status_text),
                ft.DataCell(ft.Text(status_info, size=13, weight=ft.FontWeight.BOLD)),
            ]
        )
        row.color = row_color
        
        self.results_table.rows.append(row)
        # Обновляем UI через page.run_task для безопасности
        self.page.run_task(self._safe_update)
    
    def _update_progress_bar(self, value: float, current: int, total: int):
        """Обновляет прогресс-бар"""
        self.page.run_task(self._safe_update_progress, value, current, total)
    
    def _update_progress_text(self, text: str):
        """Обновляет текст прогресса"""
        self.page.run_task(self._safe_update_text, text)
    
    def _update_stats(self, available: int, unavailable: int):
        """Обновляет статистику"""
        self.page.run_task(self._safe_update_stats, available, unavailable)
    
    def _set_buttons_enabled(self, enabled: bool):
        """Включает/выключает кнопки"""
        self.page.run_task(self._safe_set_buttons, enabled)
    
    # === Безопасные обновления UI (вызываются из потока через run_task) ===
    
    async def _safe_update(self):
        self.page.update()
    
    async def _safe_update_progress(self, value, current, total):
        self.progress_bar.value = value
        self.progress_text.value = f"Проверка... {current} из {total}"
        self.page.update()
    
    async def _safe_update_text(self, text):
        self.progress_text.value = text
        self.page.update()
    
    async def _safe_update_stats(self, available, unavailable):
        self.stats_text.value = f"✓ Доступно: {available}    ✗ Недоступно: {unavailable}"
        self.stats_text.color = ft.Colors.BLUE_900
        self.page.update()
    
    async def _safe_set_buttons(self, enabled):
        self.btn_start.disabled = not enabled
        self.btn_pick_file.disabled = not enabled
        self.page.update()


def main(page: ft.Page):
    app = SiteCheckerApp(page)


if __name__ == "__main__":
    ft.run(main)