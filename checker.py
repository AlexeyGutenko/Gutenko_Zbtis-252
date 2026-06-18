# checker.py
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from config import TIMEOUT, MAX_WORKERS, USER_AGENT


def check_url(url: str) -> tuple:
    """
    Проверяет доступность одного URL через HTTP GET запрос.
    
    :param url: URL для проверки (должен начинаться с http:// или https://)
    :return: Кортеж (url, is_available, status_info)
             - url: исходный URL
             - is_available: True если код ответа 200, иначе False
             - status_info: код ответа (int) или строка с описанием ошибки
    """
    try:
        response = requests.get(
            url,
            timeout=TIMEOUT,
            headers={'User-Agent': USER_AGENT},
            allow_redirects=True,
            verify=False  # Отключаем проверку SSL для скорости (можно включить True)
        )
        
        # Успех только если код 200
        is_available = response.status_code == 200
        return (url, is_available, response.status_code)
    
    except requests.exceptions.Timeout:
        return (url, False, "Timeout")
    
    except requests.exceptions.ConnectionError:
        return (url, False, "Connection Error")
    
    except requests.exceptions.RequestException as e:
        return (url, False, f"Error: {type(e).__name__}")
    
    except Exception as e:
        return (url, False, f"Unknown: {str(e)}")


def check_urls_batch(urls: list, progress_callback=None) -> list:
    """
    Многопоточная проверка списка URL.
    
    :param urls: Список URL для проверки
    :param progress_callback: Функция обратного вызова для обновления прогресса
                              Вызывается как callback(current, total)
    :return: Список кортежей [(url, is_available, status_info), ...]
    """
    results = []
    total = len(urls)
    completed = 0
    
    # Создаем пул потоков
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Запускаем все задачи
        future_to_url = {
            executor.submit(check_url, url): url 
            for url in urls
        }
        
        # Собираем результаты по мере выполнения
        for future in as_completed(future_to_url):
            result = future.result()
            results.append(result)
            completed += 1
            
            # Вызываем callback для обновления прогресса в GUI
            if progress_callback:
                progress_callback(completed, total)
    
    return results




