import sqlite3
import os
import shutil
from datetime import datetime
import sys

def get_base_path():
    """Возвращает правильный базовый путь как для .py, так и для .exe"""
    if getattr(sys, 'frozen', False):
        # Запущено как .exe
        return os.path.dirname(sys.executable)
    else:
        # Запущено как .py скрипт
        return os.path.dirname(os.path.abspath(__file__))

# Пути относительно базовой директории
BASE_DIR = get_base_path()
DB_PATH = os.path.join(BASE_DIR, "database", "registry.db")
STORAGE_DIR = os.path.join(BASE_DIR, "storage", "documents")

def init_db():
    """Создаёт папки и таблицу если их нет"""
    # Проверяем и создаём папку для БД
    db_folder = os.path.dirname(DB_PATH)
    if not os.path.exists(db_folder):
        os.makedirs(db_folder)
        print(f"Создана папка БД: {db_folder}")
    
    # Проверяем и создаём папку для файлов
    if not os.path.exists(STORAGE_DIR):
        os.makedirs(STORAGE_DIR)
        print(f"Создана папка для файлов: {STORAGE_DIR}")
    
    # Подключаемся и создаём таблицу (если её ещё нет)
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    
    # SQL для создания таблицы документов
    create_table_sql = '''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            doc_type TEXT,
            customer TEXT,
            vendor TEXT,
            system_type TEXT,
            author TEXT,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            upload_date TEXT,
            description TEXT
        )
    '''
    cursor.execute(create_table_sql)
    
    connection.commit()
    connection.close()
    print(f"База данных инициализирована: {DB_PATH}")

def get_conn():
    """Возвращает соединение с БД - простая обёртка"""
    return sqlite3.connect(DB_PATH)

def save_document(doc_data, source_file):
    """
    Сохраняет файл и запись в БД.
    doc_data: словарь с мета-информацией
    source_file: путь к исходному файлу на диске
    """
    # Формируем новое имя файла: дата_время_название.расширение
    current_time = datetime.now().strftime('%Y%m%d_%H%M%S')
    file_extension = os.path.splitext(source_file)[1]
    safe_title = doc_data['title'][:30].replace(' ', '_').replace('/', '_').replace('\\', '_')
    new_filename = f"{current_time}_{safe_title}{file_extension}"
    new_path = os.path.join(STORAGE_DIR, new_filename)
    
    # Копируем файл
    shutil.copy2(source_file, new_path)
    
    # Подключаемся к БД и вставляем запись
    connection = get_conn()
    cursor = connection.cursor()
    
    insert_sql = '''
        INSERT INTO documents (title, doc_type, customer, vendor, 
                 system_type, author, filename, filepath, upload_date, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    '''
    
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    description_text = doc_data.get('description', '')
    
    cursor.execute(insert_sql, (
        doc_data['title'], 
        doc_data['doc_type'], 
        doc_data['customer'],
        doc_data['vendor'], 
        doc_data['system_type'], 
        doc_data['author'],
        new_filename, 
        new_path, 
        now,
        description_text
    ))
    
    connection.commit()
    document_id = cursor.lastrowid
    connection.close()
    
    return document_id, new_path

def search_documents(filters, page=1, page_size=20):
    """Поиск документов с фильтрацией и пагинацией"""
    connection = get_conn()
    cursor = connection.cursor()
    
    where_conditions = []
    query_params = []
    
    title_filter = filters.get('title')
    if title_filter:
        where_conditions.append("title LIKE ?")
        query_params.append(f"%{title_filter}%")
    
    type_filter = filters.get('doc_type')
    if type_filter:
        where_conditions.append("doc_type LIKE ?")
        query_params.append(f"%{type_filter}%")
    
    customer_filter = filters.get('customer')
    if customer_filter:
        where_conditions.append("customer LIKE ?")
        query_params.append(f"%{customer_filter}%")
    
    vendor_filter = filters.get('vendor')
    if vendor_filter:
        where_conditions.append("vendor LIKE ?")
        query_params.append(f"%{vendor_filter}%")
    
    system_filter = filters.get('system_type')
    if system_filter:
        where_conditions.append("system_type LIKE ?")
        query_params.append(f"%{system_filter}%")
    
    author_filter = filters.get('author')
    if author_filter:
        where_conditions.append("author LIKE ?")
        query_params.append(f"%{author_filter}%")
    
    if where_conditions:
        where_clause = " AND ".join(where_conditions)
    else:
        where_clause = "1=1"
    
    count_sql = f"SELECT COUNT(*) FROM documents WHERE {where_clause}"
    cursor.execute(count_sql, query_params)
    total_count = cursor.fetchone()[0]
    
    offset = (page - 1) * page_size
    
    select_sql = f'''
        SELECT id, title, doc_type, customer, vendor, system_type, 
               author, filename, upload_date, description
        FROM documents WHERE {where_clause}
        ORDER BY id DESC LIMIT ? OFFSET ?
    '''
    cursor.execute(select_sql, query_params + [page_size, offset])
    rows = cursor.fetchall()
    connection.close()
    
    result_list = []
    for row in rows:
        doc_dict = {
            'id': row[0],
            'title': row[1],
            'doc_type': row[2] if row[2] else '',
            'customer': row[3] if row[3] else '',
            'vendor': row[4] if row[4] else '',
            'system_type': row[5] if row[5] else '',
            'author': row[6] if row[6] else '',
            'filename': row[7],
            'upload_date': row[8] if row[8] else '',
            'description': row[9] if row[9] else ''
        }
        result_list.append(doc_dict)
    
    return result_list, total_count

def get_document_by_id(doc_id):
    """Получает один документ по его ID"""
    connection = get_conn()
    cursor = connection.cursor()
    cursor.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
    row = cursor.fetchone()
    connection.close()
    
    if row is None:
        return None
    
    document = {
        'id': row[0],
        'title': row[1],
        'doc_type': row[2] if row[2] else '',
        'customer': row[3] if row[3] else '',
        'vendor': row[4] if row[4] else '',
        'system_type': row[5] if row[5] else '',
        'author': row[6] if row[6] else '',
        'filename': row[7],
        'filepath': row[8],
        'upload_date': row[9] if row[9] else '',
        'description': row[10] if row[10] else ''
    }
    return document

def update_document(doc_id, data):
    """Обновляет метаданные документа (без изменения файла)"""
    connection = get_conn()
    cursor = connection.cursor()
    
    update_sql = '''
        UPDATE documents SET title=?, doc_type=?, customer=?, vendor=?,
        system_type=?, author=?, description=? WHERE id=?
    '''
    
    desc = data.get('description', '')
    
    cursor.execute(update_sql, (
        data['title'], 
        data['doc_type'], 
        data['customer'], 
        data['vendor'],
        data['system_type'], 
        data['author'],
        desc, 
        doc_id
    ))
    
    connection.commit()
    connection.close()

def delete_document(doc_id):
    """Удаляет документ: сначала файл, потом запись из БД"""
    connection = get_conn()
    cursor = connection.cursor()
    
    cursor.execute("SELECT filepath FROM documents WHERE id = ?", (doc_id,))
    row = cursor.fetchone()
    
    if row and row[0]:
        file_to_delete = row[0]
        if os.path.exists(file_to_delete):
            try:
                os.remove(file_to_delete)
            except OSError:
                pass
    
    cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    connection.commit()
    connection.close()