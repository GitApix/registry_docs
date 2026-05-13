#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
from PyQt5.QtWidgets import QApplication, QMessageBox

# Добавляем текущую директорию в путь поиска модулей
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from db import init_db
from gui import MainWindow


def main():
    """
    Точка входа в приложение
    """
    # Создаём объект приложения Qt
    app = QApplication(sys.argv)
    app.setApplicationName("Реестр документов")
    app.setOrganizationName("Учебный проект")
    
    try:
        # Инициализируем базу данных (создаём папки и таблицы)
        print("Инициализация базы данных...")
        init_db()
        print("База данных готова")
        
        # Создаём и показываем главное окно
        window = MainWindow()
        window.show()
        
        # Запускаем цикл обработки событий
        sys.exit(app.exec_())
        
    except Exception as error:
        # Если что-то пошло не так - показываем ошибку
        QMessageBox.critical(
            None, 
            "Критическая ошибка", 
            f"Приложение не может запуститься:\n\n{error}\n\n"
            f"Проверьте права на запись в папке программы."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()