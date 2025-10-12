"""
Система логирования для инструментов стандартизации ClickHouse
"""
import os
import logging
import json
from datetime import datetime
from typing import Dict, List, Optional
from config import Config

class StandardizationLogger:
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.logger = self._setup_logger()
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_log = []
    
    def _setup_logger(self) -> logging.Logger:
        """Настройка основного логгера"""
        logger = logging.getLogger('StandardizationLogger')
        logger.setLevel(getattr(logging, self.config.LOG_LEVEL))
        
        # Очищаем существующие обработчики
        logger.handlers.clear()
        
        # Файловый обработчик
        file_handler = logging.FileHandler(self.config.LOG_FILE, encoding='utf-8')
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
        # Консольный обработчик
        console_handler = logging.StreamHandler()
        console_formatter = logging.Formatter(
            '%(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        
        return logger
    
    def log_session_start(self, operation: str, details: Dict = None):
        """Логирование начала сессии"""
        session_info = {
            'session_id': self.session_id,
            'operation': operation,
            'start_time': datetime.now().isoformat(),
            'details': details or {}
        }
        
        self.session_log.append(session_info)
        self.logger.info(f"Начало сессии {self.session_id}: {operation}")
        
        if details:
            self.logger.info(f"Детали: {json.dumps(details, ensure_ascii=False, indent=2)}")
    
    def log_session_end(self, result: Dict):
        """Логирование окончания сессии"""
        session_info = {
            'session_id': self.session_id,
            'end_time': datetime.now().isoformat(),
            'result': result
        }
        
        self.session_log.append(session_info)
        
        if result.get('success', False):
            self.logger.info(f"Сессия {self.session_id} завершена успешно")
        else:
            self.logger.error(f"Сессия {self.session_id} завершена с ошибкой: {result.get('message', 'Неизвестная ошибка')}")
    
    def log_analysis_result(self, analysis: Dict):
        """Логирование результата анализа"""
        self.logger.info(f"Анализ завершен:")
        self.logger.info(f"  - Таблиц проанализировано: {analysis.get('total_tables', 0)}")
        self.logger.info(f"  - Таблиц с проблемами: {analysis.get('summary', {}).get('tables_with_issues', 0)}")
        self.logger.info(f"  - Всего проблем: {analysis.get('total_issues', 0)}")
        
        # Детальное логирование проблем
        for table_analysis in analysis.get('tables_analysis', []):
            if table_analysis.get('issues_count', 0) > 0:
                self.logger.warning(f"Таблица {table_analysis['table_name']}: {table_analysis['issues_count']} проблем")
                
                for column in table_analysis.get('non_standard_columns', []):
                    self.logger.warning(f"  - Поле {column['name']}: {', '.join(column.get('issues', []))}")
    
    def log_mapping_result(self, mapping_plan: List[Dict]):
        """Логирование результата маппинга"""
        total_fields = len(mapping_plan)
        fields_to_change = len([f for f in mapping_plan if f.get('needs_change', False)])
        
        self.logger.info(f"Маппинг завершен:")
        self.logger.info(f"  - Всего полей: {total_fields}")
        self.logger.info(f"  - Требуют изменения: {fields_to_change}")
        
        # Логируем изменения с высокой уверенностью
        high_confidence = [f for f in mapping_plan if f.get('confidence', 0) > 0.8]
        if high_confidence:
            self.logger.info(f"  - Высокая уверенность ({len(high_confidence)} полей):")
            for field in high_confidence[:5]:  # Показываем первые 5
                self.logger.info(f"    {field['original_name']} -> {field['suggested_name']}")
    
    def log_migration_created(self, migration_file: str, metadata: Dict):
        """Логирование создания миграции"""
        self.logger.info(f"Создана миграция: {migration_file}")
        self.logger.info(f"  - Таблица: {metadata.get('table_name')}")
        self.logger.info(f"  - Полей для переименования: {len(metadata.get('field_mappings', []))}")
        self.logger.info(f"  - Резервная копия: {'Да' if metadata.get('backup_created') else 'Нет'}")
    
    def log_migration_executed(self, migration_file: str, result: Dict):
        """Логирование выполнения миграции"""
        if result.get('success', False):
            self.logger.info(f"Миграция {migration_file} выполнена успешно")
            if result.get('execution_time'):
                self.logger.info(f"  - Время выполнения: {result['execution_time']:.2f} сек")
        else:
            self.logger.error(f"Ошибка выполнения миграции {migration_file}: {result.get('message')}")
    
    def log_error(self, error: Exception, context: str = ""):
        """Логирование ошибок"""
        error_info = {
            'error_type': type(error).__name__,
            'error_message': str(error),
            'context': context,
            'timestamp': datetime.now().isoformat()
        }
        
        self.logger.error(f"Ошибка {context}: {error_info}")
        
        # Сохраняем в сессионный лог
        self.session_log.append({
            'type': 'error',
            'timestamp': datetime.now().isoformat(),
            'error_info': error_info
        })
    
    def log_warning(self, message: str, context: str = ""):
        """Логирование предупреждений"""
        self.logger.warning(f"{context}: {message}")
        
        self.session_log.append({
            'type': 'warning',
            'timestamp': datetime.now().isoformat(),
            'message': message,
            'context': context
        })
    
    def log_info(self, message: str, context: str = ""):
        """Логирование информационных сообщений"""
        self.logger.info(f"{context}: {message}")
        
        self.session_log.append({
            'type': 'info',
            'timestamp': datetime.now().isoformat(),
            'message': message,
            'context': context
        })
    
    def get_session_summary(self) -> Dict:
        """Получить сводку по текущей сессии"""
        errors = [log for log in self.session_log if log.get('type') == 'error']
        warnings = [log for log in self.session_log if log.get('type') == 'warning']
        
        return {
            'session_id': self.session_id,
            'total_logs': len(self.session_log),
            'errors_count': len(errors),
            'warnings_count': len(warnings),
            'session_log': self.session_log
        }
    
    def save_session_log(self, filename: str = None):
        """Сохранить лог сессии в файл"""
        if not filename:
            filename = f"session_{self.session_id}.json"
        
        log_data = {
            'session_id': self.session_id,
            'created_at': datetime.now().isoformat(),
            'logs': self.session_log
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(log_data, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"Лог сессии сохранен: {filename}")
    
    def cleanup_old_logs(self, days: int = 30):
        """Очистка старых логов"""
        try:
            log_dir = os.path.dirname(self.config.LOG_FILE) or '.'
            current_time = datetime.now().timestamp()
            cutoff_time = current_time - (days * 24 * 60 * 60)
            
            cleaned_count = 0
            for filename in os.listdir(log_dir):
                if filename.startswith('session_') and filename.endswith('.json'):
                    filepath = os.path.join(log_dir, filename)
                    if os.path.getmtime(filepath) < cutoff_time:
                        os.remove(filepath)
                        cleaned_count += 1
            
            self.logger.info(f"Очищено старых логов: {cleaned_count}")
            
        except Exception as e:
            self.logger.error(f"Ошибка очистки логов: {e}")