"""
Конфигурация для инструментов стандартизации ClickHouse
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # ClickHouse настройки
    CLICKHOUSE_HOST = os.getenv('CLICKHOUSE_HOST', 'localhost')
    CLICKHOUSE_PORT = int(os.getenv('CLICKHOUSE_PORT', 9000))
    CLICKHOUSE_USER = os.getenv('CLICKHOUSE_USER', 'default')
    CLICKHOUSE_PASSWORD = os.getenv('CLICKHOUSE_PASSWORD', '')
    CLICKHOUSE_DATABASE = os.getenv('CLICKHOUSE_DATABASE', 'default')
    
    # Настройки логирования
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'standardization.log')
    
    # Настройки стандартизации
    BACKUP_BEFORE_MIGRATION = True
    DRY_RUN_MODE = False