import os
from config import ALLOWED_EXTENSIONS

def load_urls(file_path):
    """Загружает URL из текстового файла"""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Файл не найден: {file_path}")
    
    ext = os.path.splitext(file_path)[1]
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Недопустимый формат: {ext}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        urls = [line.strip() for line in f if line.strip()]
    
    return urls