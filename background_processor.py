"""
Фоновый процессор для стандартизации полей ClickHouse
"""
import time
import threading
import logging
from datetime import datetime
from typing import Dict, List, Optional
from clickhouse_driver import Client
from config import Config
from field_analyzer import FieldAnalyzer
from logger import StandardizationLogger

class BackgroundProcessor:
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.logger = StandardizationLogger(self.config)
        self.analyzer = FieldAnalyzer(self.config)
        self.client = None
        self.is_running = False
        self.processing_thread = None
        self.stats = {
            'processed_tables': 0,
            'renamed_fields': 0,
            'failed_renames': 0,
            'start_time': None,
            'last_activity': None
        }
    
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
            self.logger.log_info("Подключение к ClickHouse успешно", "BackgroundProcessor")
            return True
        except Exception as e:
            self.logger.log_error(e, "Подключение к ClickHouse")
            return False
    
    def start_processing(self, tables: List[str] = None, dry_run: bool = False):
        """Запуск фоновой обработки"""
        if self.is_running:
            self.logger.log_warning("Процессор уже запущен", "BackgroundProcessor")
            return
        
        if not self.connect():
            self.logger.log_error(Exception("Не удалось подключиться к ClickHouse"), "BackgroundProcessor")
            return
        
        self.is_running = True
        self.stats['start_time'] = datetime.now()
        
        # Запускаем в отдельном потоке
        self.processing_thread = threading.Thread(
            target=self._process_tables,
            args=(tables, dry_run),
            daemon=True
        )
        self.processing_thread.start()
        
        self.logger.log_info(f"Фоновый процессор запущен (dry_run={dry_run})", "BackgroundProcessor")
    
    def stop_processing(self):
        """Остановка фоновой обработки"""
        if not self.is_running:
            self.logger.log_warning("Процессор не запущен", "BackgroundProcessor")
            return
        
        self.is_running = False
        
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=30)
        
        self.logger.log_info("Фоновый процессор остановлен", "BackgroundProcessor")
    
    def _process_tables(self, tables: List[str] = None, dry_run: bool = False):
        """Обработка таблиц в фоновом режиме"""
        try:
            if not tables:
                tables = self._get_all_tables()
            
            self.logger.log_session_start("Фоновая стандартизация", {
                'tables_count': len(tables),
                'dry_run': dry_run
            })
            
            for table_name in tables:
                if not self.is_running:
                    break
                
                self._process_table(table_name, dry_run)
                self.stats['processed_tables'] += 1
                self.stats['last_activity'] = datetime.now()
                
                # Небольшая пауза между таблицами
                time.sleep(1)
            
            self.logger.log_session_end({
                'success': True,
                'stats': self.stats
            })
            
        except Exception as e:
            self.logger.log_error(e, "Фоновая обработка")
            self.logger.log_session_end({
                'success': False,
                'error': str(e)
            })
        finally:
            self.is_running = False
    
    def _get_all_tables(self) -> List[str]:
        """Получение списка всех таблиц"""
        try:
            result = self.client.execute("SHOW TABLES")
            return [row[0] for row in result]
        except Exception as e:
            self.logger.log_error(e, "Получение списка таблиц")
            return []
    
    def _process_table(self, table_name: str, dry_run: bool = False):
        """Обработка отдельной таблицы"""
        self.logger.log_info(f"Обработка таблицы: {table_name}", "TableProcessor")
        
        try:
            # Получаем информацию о полях
            fields = self._get_table_fields(table_name)
            if not fields:
                self.logger.log_warning(f"Не удалось получить поля таблицы {table_name}", "TableProcessor")
                return
            
            # Анализируем поля
            standardization_plan = self.analyzer.generate_standardization_plan(fields)
            
            if not standardization_plan['rename_plan']:
                self.logger.log_info(f"Таблица {table_name} не требует стандартизации", "TableProcessor")
                return
            
            # Выполняем переименования
            self._execute_renames(table_name, standardization_plan['rename_plan'], dry_run)
            
        except Exception as e:
            self.logger.log_error(e, f"Обработка таблицы {table_name}")
    
    def _get_table_fields(self, table_name: str) -> List[Dict]:
        """Получение полей таблицы"""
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
            
            fields = []
            for row in result:
                fields.append({
                    'name': row[0],
                    'type': row[1],
                    'default_kind': row[2],
                    'default_expression': row[3],
                    'comment': row[4],
                    'table': table_name
                })
            
            return fields
        except Exception as e:
            self.logger.log_error(e, f"Получение полей таблицы {table_name}")
            return []
    
    def _execute_renames(self, table_name: str, rename_plan: List[Dict], dry_run: bool = False):
        """Выполнение переименований полей"""
        self.logger.log_info(f"Переименование {len(rename_plan)} полей в таблице {table_name}", "FieldRenamer")
        
        for rename_item in rename_plan:
            if not self.is_running:
                break
            
            try:
                success = self._rename_field(
                    table_name,
                    rename_item['from'],
                    rename_item['to'],
                    dry_run
                )
                
                if success:
                    self.stats['renamed_fields'] += 1
                    self.logger.log_info(
                        f"Успешно переименовано: {rename_item['from']} -> {rename_item['to']}",
                        "FieldRenamer"
                    )
                else:
                    self.stats['failed_renames'] += 1
                    self.logger.log_warning(
                        f"Не удалось переименовать: {rename_item['from']} -> {rename_item['to']}",
                        "FieldRenamer"
                    )
                
            except Exception as e:
                self.stats['failed_renames'] += 1
                self.logger.log_error(e, f"Переименование {rename_item['from']} -> {rename_item['to']}")
    
    def _rename_field(self, table_name: str, old_name: str, new_name: str, dry_run: bool = False) -> bool:
        """Переименование отдельного поля"""
        if dry_run:
            self.logger.log_info(f"DRY RUN: {old_name} -> {new_name} в таблице {table_name}", "FieldRenamer")
            return True
        
        try:
            # ClickHouse не поддерживает прямое переименование столбцов
            # Нужно создать новую таблицу с правильными именами
            
            # Получаем структуру таблицы
            structure_query = f"DESCRIBE TABLE {table_name}"
            structure = self.client.execute(structure_query)
            
            # Создаем новую таблицу с переименованными полями
            new_table_name = f"{table_name}_new_{int(time.time())}"
            
            # Формируем CREATE TABLE запрос
            create_query = self._build_create_table_query(table_name, new_table_name, structure, old_name, new_name)
            
            # Выполняем создание новой таблицы
            self.client.execute(create_query)
            
            # Копируем данные
            copy_query = f"INSERT INTO {new_table_name} SELECT * FROM {table_name}"
            self.client.execute(copy_query)
            
            # Переименовываем таблицы
            self.client.execute(f"RENAME TABLE {table_name} TO {table_name}_old")
            self.client.execute(f"RENAME TABLE {new_table_name} TO {table_name}")
            
            # Удаляем старую таблицу
            self.client.execute(f"DROP TABLE {table_name}_old")
            
            return True
            
        except Exception as e:
            self.logger.log_error(e, f"Переименование поля {old_name} -> {new_name}")
            return False
    
    def _build_create_table_query(self, original_table: str, new_table: str, structure: List, old_name: str, new_name: str) -> str:
        """Построение CREATE TABLE запроса с переименованными полями"""
        columns = []
        
        for row in structure:
            column_name = row[0]
            column_type = row[1]
            
            # Переименовываем нужное поле
            if column_name == old_name:
                column_name = new_name
            
            columns.append(f"{column_name} {column_type}")
        
        return f"CREATE TABLE {new_table} ({', '.join(columns)}) ENGINE = MergeTree() ORDER BY tuple()"
    
    def get_status(self) -> Dict:
        """Получение статуса процессора"""
        return {
            'is_running': self.is_running,
            'stats': self.stats,
            'uptime': (datetime.now() - self.stats['start_time']).total_seconds() if self.stats['start_time'] else 0
        }
    
    def get_logs(self, limit: int = 100) -> List[Dict]:
        """Получение логов процессора"""
        try:
            with open(self.config.LOG_FILE, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Берем последние N строк
            recent_lines = lines[-limit:] if len(lines) > limit else lines
            
            logs = []
            for line in recent_lines:
                if line.strip():
                    logs.append({
                        'timestamp': line.split(' - ')[0] if ' - ' in line else '',
                        'message': line.strip()
                    })
            
            return logs
        except Exception as e:
            self.logger.log_error(e, "Получение логов")
            return []
    
    def get_popular_fields_report(self) -> Dict:
        """Получение отчета о популярных полях"""
        try:
            if not self.client:
                return {'error': 'Нет подключения к базе данных'}
            
            # Получаем все поля из всех таблиц
            query = f"""
            SELECT 
                table,
                name,
                type
            FROM system.columns 
            WHERE database = '{self.config.CLICKHOUSE_DATABASE}'
            ORDER BY table, name
            """
            result = self.client.execute(query)
            
            fields = []
            for row in result:
                fields.append({
                    'table': row[0],
                    'name': row[1],
                    'type': row[2]
                })
            
            # Анализируем популярность
            analysis = self.analyzer.analyze_field_frequency(fields)
            
            return {
                'total_fields': analysis['total_fields'],
                'unique_fields': analysis['unique_fields'],
                'popular_fields': analysis['popular_fields'][:20],  # Топ 20
                'variations': analysis['variations'],
                'standardization_candidates': analysis['standardization_candidates'][:10]  # Топ 10 кандидатов
            }
            
        except Exception as e:
            self.logger.log_error(e, "Получение отчета о популярных полях")
            return {'error': str(e)}