import os
import csv
import shutil
from datetime import datetime

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QPushButton, QLineEdit,
    QLabel, QTableWidget, QTableWidgetItem, QMessageBox,
    QFileDialog, QHeaderView, QComboBox, QDialog,
    QFormLayout, QTextEdit, QSpinBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QDragEnterEvent, QDropEvent

from db import (search_documents, get_document_by_id, update_document,
                delete_document, save_document)


class DragDropLabel(QLabel):
    """Кастомный QLabel с поддержкой drag-and-drop"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMinimumHeight(60)
        self.setStyleSheet("border: 2px dashed #aaa; border-radius: 5px; padding: 10px; background-color: #f8f9fa;")
        self.setText("Перетащите файл сюда\nили нажмите кнопку ниже")
        self.setAlignment(Qt.AlignCenter)
        self.wordWrap = True
        self.file_path = None
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Проверяем, можно ли принять перетаскиваемые данные"""
        if event.mimeData().hasUrls():
            # Проверяем, что перетаскивается хотя бы один файл
            urls = event.mimeData().urls()
            for url in urls:
                if url.isLocalFile():
                    event.acceptProposedAction()
                    self.setStyleSheet("border: 2px solid #28a745; border-radius: 5px; padding: 10px; background-color: #e8f5e9;")
                    return
        event.ignore()
    
    def dragLeaveEvent(self, event):
        """Возвращаем стиль, когда курсор уходит"""
        self.setStyleSheet("border: 2px dashed #aaa; border-radius: 5px; padding: 10px; background-color: #f8f9fa;")
    
    def dropEvent(self, event: QDropEvent):
        """Обрабатываем dropped файл"""
        self.setStyleSheet("border: 2px dashed #aaa; border-radius: 5px; padding: 10px; background-color: #f8f9fa;")
        
        urls = event.mimeData().urls()
        if urls:
            # Берём первый файл
            file_path = urls[0].toLocalFile()
            
            # Проверяем расширение
            allowed_extensions = ['.pdf', '.docx', '.doc', '.xlsx']
            ext = os.path.splitext(file_path)[1].lower()
            
            if ext in allowed_extensions:
                self.file_path = file_path
                self.setText(f"Файл выбран:\n{os.path.basename(file_path)}")
                
                # Уведомляем родительский диалог
                if self.parent():
                    self.parent().on_file_dropped(file_path)
            else:
                self.setText(f"Неподдерживаемый формат\nДопустимые: {', '.join(allowed_extensions)}")
                self.file_path = None
                QMessageBox.warning(self, "Ошибка", f"Формат {ext} не поддерживается.\nДопустимые: {', '.join(allowed_extensions)}")
    
    def set_file(self, file_path):
        """Устанавливает файл программно (через кнопку)"""
        if file_path:
            ext = os.path.splitext(file_path)[1].lower()
            allowed_extensions = ['.pdf', '.docx', '.doc', '.xlsx']
            
            if ext in allowed_extensions:
                self.file_path = file_path
                self.setText(f"Файл выбран:\n{os.path.basename(file_path)}")
            else:
                self.file_path = None
                self.setText(f"Неподдерживаемый формат\nДопустимые: {', '.join(allowed_extensions)}")
                QMessageBox.warning(self, "Ошибка", f"Формат {ext} не поддерживается")
        else:
            self.file_path = None
            self.setText("Перетащите файл сюда\nили нажмите кнопку ниже")
    
    def get_file_path(self):
        return self.file_path
    
    def clear(self):
        self.file_path = None
        self.setText("Перетащите файл сюда\nили нажмите кнопку ниже")


class UploadDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Загрузка документа")
        self.setMinimumSize(550, 650)
        self.setup_ui()
    
    def setup_ui(self):
        main_layout = QVBoxLayout()
        
        # Форма с полями ввода
        form = QFormLayout()
        
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Введите название документа")
        form.addRow("Название:", self.title_input)
        
        self.type_input = QLineEdit()
        self.type_input.setPlaceholderText("Тип документа")
        form.addRow("Тип:", self.type_input)
        
        self.customer_input = QLineEdit()
        self.customer_input.setPlaceholderText("Заказчик")
        form.addRow("Заказчик:", self.customer_input)
        
        self.vendor_input = QLineEdit()
        self.vendor_input.setPlaceholderText("Исполнитель")
        form.addRow("Исполнитель:", self.vendor_input)
        
        self.system_input = QLineEdit()
        self.system_input.setPlaceholderText("Система")
        form.addRow("Система:", self.system_input)
        
        self.author_input = QLineEdit()
        self.author_input.setPlaceholderText("Автор")
        form.addRow("Автор:", self.author_input)
        
        main_layout.addLayout(form)
        
        # Описание
        desc_label = QLabel("Описание:")
        main_layout.addWidget(desc_label)
        
        self.description_input = QTextEdit()
        self.description_input.setMaximumHeight(100)
        main_layout.addWidget(self.description_input)
        
        # Drag-and-drop область
        main_layout.addSpacing(10)
        drop_label = QLabel("Файл документа:")
        main_layout.addWidget(drop_label)
        
        self.drop_area = DragDropLabel(self)
        main_layout.addWidget(self.drop_area)
        
        # Кнопка выбора файла (альтернатива drag-and-drop)
        select_btn = QPushButton("Или выберите файл")
        select_btn.clicked.connect(self.select_file_via_dialog)
        main_layout.addWidget(select_btn)
        
        # Кнопки действий
        buttons_layout = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        save_btn.clicked.connect(self.save_document)
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(save_btn)
        buttons_layout.addWidget(cancel_btn)
        main_layout.addLayout(buttons_layout)
        
        self.setLayout(main_layout)
    
    def on_file_dropped(self, file_path):
        """Вызывается при drop файла в область"""
        # Автоматически подставляем название файла, если поле пустое
        if not self.title_input.text():
            name = os.path.splitext(os.path.basename(file_path))[0]
            self.title_input.setText(name)
    
    def select_file_via_dialog(self):
        """Выбор файла через стандартный диалог"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "Выберите файл", 
            "", 
            "Документы (*.pdf *.docx *.doc *.xlsx);;Все файлы (*.*)"
        )
        
        if file_path:
            self.drop_area.set_file(file_path)
            self.on_file_dropped(file_path)
    
    def save_document(self):
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "Ошибка", "Введите название документа")
            return
        
        file_path = self.drop_area.get_file_path()
        if not file_path or not os.path.exists(file_path):
            QMessageBox.warning(self, "Ошибка", "Выберите файл (перетащите или выберите через диалог)")
            return
        
        doc_data = {
            'title': title,
            'doc_type': self.type_input.text(),
            'customer': self.customer_input.text(),
            'vendor': self.vendor_input.text(),
            'system_type': self.system_input.text(),
            'author': self.author_input.text(),
            'description': self.description_input.toPlainText()
        }
        
        try:
            save_document(doc_data, file_path)
            QMessageBox.information(self, "Успех", "Документ загружен")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{str(e)}")


class EditDialog(QDialog):
    def __init__(self, doc_data, parent=None):
        super().__init__(parent)
        self.document_info = doc_data
        self.setWindowTitle("Редактирование документа")
        self.setMinimumSize(450, 500)
        self.build_interface()
    
    def build_interface(self):
        layout = QVBoxLayout()
        
        form = QFormLayout()
        
        self.title_edit = QLineEdit(self.document_info.get('title', ''))
        form.addRow("Название:", self.title_edit)
        
        self.type_edit = QLineEdit(self.document_info.get('doc_type', ''))
        form.addRow("Тип:", self.type_edit)
        
        self.customer_edit = QLineEdit(self.document_info.get('customer', ''))
        form.addRow("Заказчик:", self.customer_edit)
        
        self.vendor_edit = QLineEdit(self.document_info.get('vendor', ''))
        form.addRow("Исполнитель:", self.vendor_edit)
        
        self.system_edit = QLineEdit(self.document_info.get('system_type', ''))
        form.addRow("Система:", self.system_edit)
        
        self.author_edit = QLineEdit(self.document_info.get('author', ''))
        form.addRow("Автор:", self.author_edit)
        
        layout.addLayout(form)
        
        desc_label = QLabel("Описание:")
        layout.addWidget(desc_label)
        
        self.desc_edit = QTextEdit()
        self.desc_edit.setText(self.document_info.get('description', ''))
        self.desc_edit.setMaximumHeight(120)
        layout.addWidget(self.desc_edit)
        
        buttons = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        save_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(save_btn)
        buttons.addWidget(cancel_btn)
        layout.addLayout(buttons)
        
        self.setLayout(layout)
    
    def get_data(self):
        return {
            'title': self.title_edit.text(),
            'doc_type': self.type_edit.text(),
            'customer': self.customer_edit.text(),
            'vendor': self.vendor_edit.text(),
            'system_type': self.system_edit.text(),
            'author': self.author_edit.text(),
            'description': self.desc_edit.toPlainText()
        }


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Реестр документов")
        self.setMinimumSize(1400, 800)
        
        self.current_page = 1
        self.rows_per_page = 20
        self.total_records = 0
        
        self.setup_main_interface()
        self.perform_search()
    
    def setup_main_interface(self):
        main_layout = QVBoxLayout()
        
        # Строка 1 фильтров
        filter_row1 = QGridLayout()
        filter_row1.setSpacing(10)
        
        filter_row1.addWidget(QLabel("Название:"), 0, 0)
        self.title_filter = QLineEdit()
        self.title_filter.setPlaceholderText("Название документа")
        filter_row1.addWidget(self.title_filter, 0, 1)
        
        filter_row1.addWidget(QLabel("Тип:"), 0, 2)
        self.type_filter = QLineEdit()
        self.type_filter.setPlaceholderText("Тип документа")
        filter_row1.addWidget(self.type_filter, 0, 3)
        
        filter_row1.addWidget(QLabel("Заказчик:"), 0, 4)
        self.customer_filter = QLineEdit()
        self.customer_filter.setPlaceholderText("Заказчик")
        filter_row1.addWidget(self.customer_filter, 0, 5)
        
        for col in [1, 3, 5]:
            filter_row1.setColumnStretch(col, 1)
        
        main_layout.addLayout(filter_row1)
        
        # Строка 2 фильтров
        filter_row2 = QGridLayout()
        filter_row2.setSpacing(10)
        
        filter_row2.addWidget(QLabel("Система:"), 0, 0)
        self.system_filter = QLineEdit()
        self.system_filter.setPlaceholderText("Система")
        filter_row2.addWidget(self.system_filter, 0, 1)
        
        filter_row2.addWidget(QLabel("Исполнитель:"), 0, 2)
        self.vendor_filter = QLineEdit()
        self.vendor_filter.setPlaceholderText("Исполнитель")
        filter_row2.addWidget(self.vendor_filter, 0, 3)
        
        filter_row2.addWidget(QLabel("Автор:"), 0, 4)
        self.author_filter = QLineEdit()
        self.author_filter.setPlaceholderText("Автор")
        filter_row2.addWidget(self.author_filter, 0, 5)
        
        for col in [1, 3, 5]:
            filter_row2.setColumnStretch(col, 1)
        
        main_layout.addLayout(filter_row2)
        
        # Кнопки поиска
        buttons_row = QHBoxLayout()
        search_btn = QPushButton("Найти")
        search_btn.clicked.connect(lambda: self.perform_search(reset_to_first_page=True))
        clear_btn = QPushButton("Очистить")
        clear_btn.clicked.connect(self.reset_filters)
        buttons_row.addWidget(search_btn)
        buttons_row.addWidget(clear_btn)
        buttons_row.addStretch()
        main_layout.addLayout(buttons_row)
        
        # Статистика
        self.stats_display = QLabel("Найдено документов: 0")
        main_layout.addWidget(self.stats_display)
        
        # Таблица
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(9)
        headers = ["ID", "Название", "Тип", "Заказчик", "Исполнитель", "Система", "Автор", "Файл", "Дата"]
        self.results_table.setHorizontalHeaderLabels(headers)
        
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.results_table.setColumnWidth(0, 60)
        self.results_table.setColumnWidth(1, 280)
        self.results_table.setColumnWidth(2, 140)
        self.results_table.setColumnWidth(7, 160)
        self.results_table.horizontalHeader().setStretchLastSection(True)
        
        self.results_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.results_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.results_table.itemDoubleClicked.connect(self.on_row_double_click)
        main_layout.addWidget(self.results_table)
        
        # Пагинация
        pagination_row = QHBoxLayout()
        
        self.prev_page_btn = QPushButton("Назад")
        self.prev_page_btn.clicked.connect(self.go_to_previous_page)
        self.next_page_btn = QPushButton("Вперёд")
        self.next_page_btn.clicked.connect(self.go_to_next_page)
        
        self.page_info_label = QLabel("Страница 1")
        
        pagination_row.addWidget(self.prev_page_btn)
        pagination_row.addWidget(self.page_info_label)
        pagination_row.addWidget(self.next_page_btn)
        pagination_row.addStretch()
        
        pagination_row.addWidget(QLabel("Записей на странице:"))
        self.page_size_selector = QSpinBox()
        self.page_size_selector.setRange(10, 100)
        self.page_size_selector.setValue(20)
        self.page_size_selector.valueChanged.connect(self.on_page_size_changed)
        pagination_row.addWidget(self.page_size_selector)
        
        main_layout.addLayout(pagination_row)
        
        # Кнопки действий
        actions_row = QHBoxLayout()
        
        upload_btn = QPushButton("Загрузить")
        upload_btn.clicked.connect(self.open_upload_dialog)
        
        download_btn = QPushButton("Скачать")
        download_btn.clicked.connect(self.download_selected_documents)
        
        edit_btn = QPushButton("Редактировать")
        edit_btn.clicked.connect(self.edit_selected_document)
        
        delete_btn = QPushButton("Удалить")
        delete_btn.clicked.connect(self.delete_selected_documents)
        
        export_btn = QPushButton("Экспорт CSV")
        export_btn.clicked.connect(self.export_table_to_csv)
        
        actions_row.addWidget(upload_btn)
        actions_row.addWidget(download_btn)
        actions_row.addWidget(edit_btn)
        actions_row.addWidget(delete_btn)
        actions_row.addWidget(export_btn)
        
        main_layout.addLayout(actions_row)
        
        self.setLayout(main_layout)
    
    def get_current_filters(self):
        return {
            'title': self.title_filter.text(),
            'doc_type': self.type_filter.text(),
            'customer': self.customer_filter.text(),
            'vendor': self.vendor_filter.text(),
            'system_type': self.system_filter.text(),
            'author': self.author_filter.text()
        }
    
    def perform_search(self, reset_to_first_page=False):
        if reset_to_first_page:
            self.current_page = 1
        
        filters = self.get_current_filters()
        documents, self.total_records = search_documents(filters, self.current_page, self.rows_per_page)
        
        self.update_table_with_data(documents)
        self.stats_display.setText(f"Найдено документов: {self.total_records}")
        
        total_pages = max(1, (self.total_records + self.rows_per_page - 1) // self.rows_per_page)
        self.page_info_label.setText(f"Страница {self.current_page} из {total_pages}")
        
        self.prev_page_btn.setEnabled(self.current_page > 1)
        self.next_page_btn.setEnabled(self.current_page < total_pages)
    
    def update_table_with_data(self, documents):
        self.results_table.setSortingEnabled(False)
        self.results_table.setRowCount(len(documents))
        
        for i, doc in enumerate(documents):
            self.results_table.setItem(i, 0, QTableWidgetItem(str(doc['id'])))
            self.results_table.setItem(i, 1, QTableWidgetItem(doc['title']))
            self.results_table.setItem(i, 2, QTableWidgetItem(doc['doc_type'] or ''))
            self.results_table.setItem(i, 3, QTableWidgetItem(doc['customer'] or ''))
            self.results_table.setItem(i, 4, QTableWidgetItem(doc['vendor'] or ''))
            self.results_table.setItem(i, 5, QTableWidgetItem(doc['system_type'] or ''))
            self.results_table.setItem(i, 6, QTableWidgetItem(doc['author'] or ''))
            self.results_table.setItem(i, 7, QTableWidgetItem(doc['filename'] or ''))
            self.results_table.setItem(i, 8, QTableWidgetItem(doc['upload_date'] or ''))
        
        self.results_table.setSortingEnabled(True)
    
    def reset_filters(self):
        self.title_filter.clear()
        self.type_filter.clear()
        self.customer_filter.clear()
        self.vendor_filter.clear()
        self.system_filter.clear()
        self.author_filter.clear()
        self.current_page = 1
        self.perform_search()
    
    def go_to_previous_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.perform_search()
    
    def go_to_next_page(self):
        total_pages = (self.total_records + self.rows_per_page - 1) // self.rows_per_page
        if self.current_page < total_pages:
            self.current_page += 1
            self.perform_search()
    
    def on_page_size_changed(self, new_size):
        self.rows_per_page = new_size
        self.current_page = 1
        self.perform_search()
    
    def get_selected_document_ids(self):
        selected_rows = set()
        for item in self.results_table.selectedItems():
            selected_rows.add(item.row())
        
        ids = []
        for row in selected_rows:
            id_item = self.results_table.item(row, 0)
            if id_item:
                ids.append(int(id_item.text()))
        return ids
    
    def open_upload_dialog(self):
        dialog = UploadDialog(self)
        if dialog.exec_():
            self.perform_search(reset_to_first_page=True)
    
    def download_selected_documents(self):
        ids = self.get_selected_document_ids()
        if not ids:
            QMessageBox.warning(self, "Ошибка", "Выберите документ")
            return
        
        if len(ids) == 1:
            doc = get_document_by_id(ids[0])
            if doc:
                save_path, _ = QFileDialog.getSaveFileName(self, "Сохранить файл", doc['filename'])
                if save_path and os.path.exists(doc['filepath']):
                    shutil.copy2(doc['filepath'], save_path)
                    QMessageBox.information(self, "Готово", "Файл сохранён")
        else:
            target_dir = QFileDialog.getExistingDirectory(self, "Выберите папку")
            if target_dir:
                success = 0
                for doc_id in ids:
                    doc = get_document_by_id(doc_id)
                    if doc and os.path.exists(doc['filepath']):
                        shutil.copy2(doc['filepath'], os.path.join(target_dir, doc['filename']))
                        success += 1
                QMessageBox.information(self, "Готово", f"Скачано {success} из {len(ids)} файлов")
    
    def edit_selected_document(self):
        ids = self.get_selected_document_ids()
        if len(ids) != 1:
            QMessageBox.warning(self, "Ошибка", "Выберите один документ")
            return
        
        doc = get_document_by_id(ids[0])
        if not doc:
            return
        
        dialog = EditDialog(doc, self)
        if dialog.exec_():
            update_document(ids[0], dialog.get_data())
            self.perform_search()
            QMessageBox.information(self, "Успех", "Данные обновлены")
    
    def delete_selected_documents(self):
        ids = self.get_selected_document_ids()
        if not ids:
            return
        
        confirm = QMessageBox.question(self, "Удаление", f"Удалить {len(ids)} документ(ов)?",
                                       QMessageBox.Yes | QMessageBox.No)
        if confirm == QMessageBox.Yes:
            for doc_id in ids:
                delete_document(doc_id)
            self.perform_search(reset_to_first_page=True)
            QMessageBox.information(self, "Готово", f"Удалено {len(ids)} документов")
    
    def on_row_double_click(self, item):
        self.download_selected_documents()
    
    def export_table_to_csv(self):
        if self.results_table.rowCount() == 0:
            QMessageBox.warning(self, "Ошибка", "Нет данных для экспорта")
            return
        
        current_date = datetime.now().strftime('%Y%m%d')
        default_name = f"export_{current_date}.csv"
        
        save_path, _ = QFileDialog.getSaveFileName(self, "Сохранить CSV", default_name, "*.csv")
        
        if save_path:
            with open(save_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                
                headers = [self.results_table.horizontalHeaderItem(i).text() for i in range(self.results_table.columnCount())]
                writer.writerow(headers)
                
                for row in range(self.results_table.rowCount()):
                    row_data = []
                    for col in range(self.results_table.columnCount()):
                        item = self.results_table.item(row, col)
                        row_data.append(item.text() if item else "")
                    writer.writerow(row_data)
            
            QMessageBox.information(self, "Готово", "Экспорт завершён")