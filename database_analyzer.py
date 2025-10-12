"""
Анализатор базы данных ClickHouse для выявления нестандартных полей
"""
import re
import logging
from typing import List, Dict, Tuple, Optional
from clickhouse_driver import Client
from config import Config

class DatabaseAnalyzer:
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.client = None
        self.logger = self._setup_logger()
        
    def _setup_logger(self) -> logging.Logger:
        """Настройка логирования"""
        logger = logging.getLogger('DatabaseAnalyzer')
        logger.setLevel(getattr(logging, self.config.LOG_LEVEL))
        
        if not logger.handlers:
            handler = logging.FileHandler(self.config.LOG_FILE)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    def connect(self) -> bool:
        """Подключение к ClickHouse"""
        try:
            self.client = Client(
                host=self.config.CLICKHOUSE_HOST,
                port=self.config.CLICKHOUSE_PORT,
                user=self.config.CLICKHOUSE_USER,
                password=self.config.CLICKHOUSE_PASSWORD,
                database=self.config.CLICKHOUSE_DATABASE
            )
            self.logger.info(f"Подключение к ClickHouse успешно: {self.config.CLICKHOUSE_HOST}:{self.config.CLICKHOUSE_PORT}")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка подключения к ClickHouse: {e}")
            return False
    
    def get_tables(self) -> List[str]:
        """Получить список всех таблиц в базе данных"""
        try:
            result = self.client.execute("SHOW TABLES")
            tables = [row[0] for row in result]
            self.logger.info(f"Найдено таблиц: {len(tables)}")
            return tables
        except Exception as e:
            self.logger.error(f"Ошибка получения списка таблиц: {e}")
            return []
    
    def get_table_columns(self, table_name: str) -> List[Dict]:
        """Получить информацию о столбцах таблицы"""
        try:
            query = f"""
            SELECT 
                name,
                type,
                default_kind,
                default_expression,
                comment
            FROM system.columns 
            WHERE database = '{self.config.CLICKHOUSE_DATABASE}' 
            AND table = '{table_name}'
            ORDER BY position
            """
            result = self.client.execute(query)
            
            columns = []
            for row in result:
                columns.append({
                    'name': row[0],
                    'type': row[1],
                    'default_kind': row[2],
                    'default_expression': row[3],
                    'comment': row[4]
                })
            
            self.logger.info(f"Получено столбцов для таблицы {table_name}: {len(columns)}")
            return columns
        except Exception as e:
            self.logger.error(f"Ошибка получения столбцов таблицы {table_name}: {e}")
            return []
    
    def is_snake_case(self, field_name: str) -> bool:
        """Проверить, соответствует ли имя поля стандарту snake_case"""
        # Проверяем, что имя содержит только строчные буквы, цифры и подчеркивания
        # и не начинается с цифры
        pattern = r'^[a-z][a-z0-9_]*$'
        return bool(re.match(pattern, field_name))
    
    def is_standard_field_name(self, field_name: str) -> bool:
        """Проверить, соответствует ли имя поля стандартам ClickHouse"""
        if not self.is_snake_case(field_name):
            return False
        
        # Проверяем соответствие стандартным префиксам и суффиксам
        standard_patterns = [
            r'.*_id$',           # ID поля
            r'.*_at$',           # Временные поля
            r'.*_status$',       # Статусы
            r'.*_count$',        # Количества
            r'.*_amount$',       # Суммы
            r'.*_total$',        # Итоги
            r'^is_.*',           # Булевы поля
            r'^has_.*',          # Булевы поля
            r'^can_.*',          # Булевы поля
            r'^should_.*',       # Булевы поля
        ]
        
        # Если поле не соответствует стандартным паттернам, но написано в snake_case,
        # то оно может быть валидным (например, простое имя поля)
        if any(re.match(pattern, field_name) for pattern in standard_patterns):
            return True
        
        # Проверяем, что это не сокращение (длина больше 2 символов)
        if len(field_name) <= 2:
            return False
        
        # Проверяем, что нет сокращений
        common_abbreviations = ['id', 'pk', 'fk', 'uid', 'pid', 'cid']
        if field_name.lower() in common_abbreviations:
            return True
        
        return True  # Если snake_case и не сокращение, считаем валидным
    
    def analyze_field(self, field_name: str) -> Dict:
        """Анализ отдельного поля"""
        analysis = {
            'field_name': field_name,
            'is_snake_case': self.is_snake_case(field_name),
            'is_standard': self.is_standard_field_name(field_name),
            'issues': [],
            'suggestions': []
        }
        
        if not analysis['is_snake_case']:
            analysis['issues'].append('Не соответствует snake_case')
            analysis['suggestions'].append(self._suggest_snake_case_name(field_name))
        
        if not analysis['is_standard']:
            analysis['issues'].append('Не соответствует стандартам именования')
            analysis['suggestions'].append(self._suggest_standard_name(field_name))
        
        return analysis
    
    def _suggest_snake_case_name(self, field_name: str) -> str:
        """Предложить имя в snake_case"""
        # Конвертируем CamelCase в snake_case
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', field_name)
        s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
        return s2.lower()
    
    def _suggest_standard_name(self, field_name: str) -> str:
        """Предложить стандартное имя поля"""
        # Здесь можно добавить логику для предложения стандартных имен
        # на основе семантики поля
        return field_name
    
    def analyze_table(self, table_name: str) -> Dict:
        """Анализ таблицы на соответствие стандартам"""
        columns = self.get_table_columns(table_name)
        
        analysis = {
            'table_name': table_name,
            'total_columns': len(columns),
            'non_standard_columns': [],
            'issues_count': 0,
            'columns_analysis': []
        }
        
        for column in columns:
            field_analysis = self.analyze_field(column['name'])
            field_analysis.update(column)
            
            if field_analysis['issues']:
                analysis['non_standard_columns'].append(field_analysis)
                analysis['issues_count'] += len(field_analysis['issues'])
            
            analysis['columns_analysis'].append(field_analysis)
        
        self.logger.info(f"Анализ таблицы {table_name}: {analysis['issues_count']} проблем из {analysis['total_columns']} столбцов")
        return analysis
    
    def analyze_database(self) -> Dict:
        """Полный анализ базы данных"""
        if not self.connect():
            return {'error': 'Не удалось подключиться к базе данных'}
        
        tables = self.get_tables()
        
        analysis = {
            'database_name': self.config.CLICKHOUSE_DATABASE,
            'total_tables': len(tables),
            'tables_analysis': [],
            'total_issues': 0,
            'summary': {}
        }
        
        for table in tables:
            table_analysis = self.analyze_table(table)
            analysis['tables_analysis'].append(table_analysis)
            analysis['total_issues'] += table_analysis['issues_count']
        
        # Создаем сводку
        analysis['summary'] = {
            'tables_with_issues': len([t for t in analysis['tables_analysis'] if t['issues_count'] > 0]),
            'total_columns': sum(t['total_columns'] for t in analysis['tables_analysis']),
            'non_standard_columns': sum(len(t['non_standard_columns']) for t in analysis['tables_analysis'])
        }
        
        self.logger.info(f"Анализ базы данных завершен: {analysis['summary']['tables_with_issues']} таблиц с проблемами")
        return analysis