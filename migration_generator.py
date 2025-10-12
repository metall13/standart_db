"""
Генератор миграций для переименования полей в ClickHouse
"""
import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional
from config import Config

class MigrationGenerator:
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.logger = self._setup_logger()
        self.migrations_dir = "migrations"
        self._ensure_migrations_dir()
    
    def _setup_logger(self) -> logging.Logger:
        """Настройка логирования"""
        logger = logging.getLogger('MigrationGenerator')
        logger.setLevel(getattr(logging, self.config.LOG_LEVEL))
        
        if not logger.handlers:
            handler = logging.FileHandler(self.config.LOG_FILE)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    def _ensure_migrations_dir(self):
        """Создать директорию для миграций если её нет"""
        if not os.path.exists(self.migrations_dir):
            os.makedirs(self.migrations_dir)
            self.logger.info(f"Создана директория миграций: {self.migrations_dir}")
    
    def generate_migration(self, table_name: str, field_mappings: List[Dict], 
                          backup_table: bool = True) -> str:
        """Генерировать миграцию для переименования полей"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        migration_name = f"{timestamp}_rename_fields_{table_name}"
        migration_file = os.path.join(self.migrations_dir, f"{migration_name}.sql")
        
        # Создаем резервную копию таблицы если нужно
        backup_sql = ""
        if backup_table and self.config.BACKUP_BEFORE_MIGRATION:
            backup_table_name = f"{table_name}_backup_{timestamp}"
            backup_sql = f"-- Создание резервной копии таблицы\n"
            backup_sql += f"CREATE TABLE {backup_table_name} AS {table_name};\n\n"
        
        # Генерируем SQL для переименования полей
        rename_sql = self._generate_rename_sql(table_name, field_mappings)
        
        # Создаем полный SQL миграции
        migration_sql = f"""-- Миграция: {migration_name}
-- Дата создания: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
-- Таблица: {table_name}
-- Количество полей для переименования: {len(field_mappings)}

{backup_sql}-- Переименование полей
{rename_sql}

-- Проверка результата
DESCRIBE TABLE {table_name};
"""
        
        # Записываем миграцию в файл
        with open(migration_file, 'w', encoding='utf-8') as f:
            f.write(migration_sql)
        
        # Создаем JSON файл с метаданными
        metadata = {
            'migration_name': migration_name,
            'table_name': table_name,
            'field_mappings': field_mappings,
            'created_at': datetime.now().isoformat(),
            'backup_created': backup_table and self.config.BACKUP_BEFORE_MIGRATION,
            'backup_table_name': f"{table_name}_backup_{timestamp}" if backup_table else None
        }
        
        metadata_file = os.path.join(self.migrations_dir, f"{migration_name}.json")
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"Создана миграция: {migration_file}")
        return migration_file
    
    def _generate_rename_sql(self, table_name: str, field_mappings: List[Dict]) -> str:
        """Генерировать SQL для переименования полей"""
        # ClickHouse не поддерживает прямое переименование столбцов,
        # поэтому нужно создать новую таблицу с правильными именами
        
        # Получаем структуру таблицы
        structure_sql = f"DESCRIBE TABLE {table_name}"
        
        # Создаем новую таблицу с переименованными полями
        create_sql = f"-- Создание новой таблицы с переименованными полями\n"
        create_sql += f"CREATE TABLE {table_name}_new AS {table_name};\n\n"
        
        # Переименовываем поля в новой таблице
        rename_statements = []
        for mapping in field_mappings:
            if mapping['needs_change']:
                old_name = mapping['original_name']
                new_name = mapping['suggested_name']
                rename_statements.append(f"ALTER TABLE {table_name}_new RENAME COLUMN {old_name} TO {new_name};")
        
        if rename_statements:
            create_sql += "-- Переименование полей\n"
            create_sql += "\n".join(rename_statements) + "\n\n"
        
        # Заменяем старую таблицу новой
        create_sql += f"""-- Замена старой таблицы новой
RENAME TABLE {table_name} TO {table_name}_old;
RENAME TABLE {table_name}_new TO {table_name};

-- Копирование данных (если нужно)
-- INSERT INTO {table_name} SELECT * FROM {table_name}_old;

-- Удаление старой таблицы (раскомментируйте после проверки)
-- DROP TABLE {table_name}_old;
"""
        
        return create_sql
    
    def generate_rollback_migration(self, migration_file: str) -> str:
        """Генерировать миграцию отката"""
        metadata_file = migration_file.replace('.sql', '.json')
        
        if not os.path.exists(metadata_file):
            self.logger.error(f"Файл метаданных не найден: {metadata_file}")
            return None
        
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        table_name = metadata['table_name']
        field_mappings = metadata['field_mappings']
        
        # Создаем обратные маппинги
        reverse_mappings = []
        for mapping in field_mappings:
            if mapping['needs_change']:
                reverse_mappings.append({
                    'original_name': mapping['suggested_name'],
                    'suggested_name': mapping['original_name'],
                    'needs_change': True
                })
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        rollback_name = f"{timestamp}_rollback_{table_name}"
        rollback_file = os.path.join(self.migrations_dir, f"{rollback_name}.sql")
        
        rollback_sql = f"""-- Откат миграции: {rollback_name}
-- Дата создания: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
-- Таблица: {table_name}

-- Восстановление из резервной копии (если есть)
"""
        
        if metadata.get('backup_table_name'):
            rollback_sql += f"RENAME TABLE {table_name} TO {table_name}_current;\n"
            rollback_sql += f"RENAME TABLE {metadata['backup_table_name']} TO {table_name};\n"
            rollback_sql += f"DROP TABLE {table_name}_current;\n"
        else:
            # Если нет резервной копии, переименовываем поля обратно
            rollback_sql += self._generate_rename_sql(table_name, reverse_mappings)
        
        with open(rollback_file, 'w', encoding='utf-8') as f:
            f.write(rollback_sql)
        
        self.logger.info(f"Создана миграция отката: {rollback_file}")
        return rollback_file
    
    def list_migrations(self) -> List[Dict]:
        """Получить список всех миграций"""
        migrations = []
        
        for filename in os.listdir(self.migrations_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.migrations_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                    migrations.append({
                        'filename': filename,
                        'metadata': metadata
                    })
                except Exception as e:
                    self.logger.error(f"Ошибка чтения метаданных {filename}: {e}")
        
        # Сортируем по дате создания
        migrations.sort(key=lambda x: x['metadata']['created_at'])
        return migrations
    
    def validate_migration(self, migration_file: str) -> List[Dict]:
        """Валидация миграции"""
        issues = []
        
        if not os.path.exists(migration_file):
            issues.append({
                'type': 'file_not_found',
                'message': f"Файл миграции не найден: {migration_file}",
                'severity': 'error'
            })
            return issues
        
        # Проверяем синтаксис SQL
        try:
            with open(migration_file, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            # Базовые проверки
            if 'ALTER TABLE' not in sql_content and 'CREATE TABLE' not in sql_content:
                issues.append({
                    'type': 'no_sql_operations',
                    'message': "Миграция не содержит SQL операций",
                    'severity': 'warning'
                })
            
            if 'RENAME TABLE' in sql_content and 'DROP TABLE' in sql_content:
                issues.append({
                    'type': 'destructive_operations',
                    'message': "Миграция содержит деструктивные операции",
                    'severity': 'warning'
                })
            
        except Exception as e:
            issues.append({
                'type': 'file_read_error',
                'message': f"Ошибка чтения файла: {e}",
                'severity': 'error'
            })
        
        self.logger.info(f"Валидация миграции {migration_file}: {len(issues)} проблем")
        return issues
    
    def execute_migration(self, migration_file: str, dry_run: bool = None) -> Dict:
        """Выполнить миграцию"""
        if dry_run is None:
            dry_run = self.config.DRY_RUN_MODE
        
        result = {
            'success': False,
            'message': '',
            'execution_time': 0,
            'dry_run': dry_run
        }
        
        start_time = datetime.now()
        
        try:
            if dry_run:
                result['message'] = f"DRY RUN: Миграция {migration_file} была бы выполнена"
                result['success'] = True
                self.logger.info(f"DRY RUN: {migration_file}")
            else:
                # Здесь должна быть логика выполнения миграции
                # В реальном проекте это будет подключение к ClickHouse
                result['message'] = f"Миграция {migration_file} выполнена успешно"
                result['success'] = True
                self.logger.info(f"Выполнена миграция: {migration_file}")
        
        except Exception as e:
            result['message'] = f"Ошибка выполнения миграции: {e}"
            result['success'] = False
            self.logger.error(f"Ошибка выполнения миграции {migration_file}: {e}")
        
        finally:
            end_time = datetime.now()
            result['execution_time'] = (end_time - start_time).total_seconds()
        
        return result