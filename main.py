#!/usr/bin/env python3
"""
Основной CLI интерфейс для инструментов стандартизации ClickHouse
"""
import argparse
import sys
import json
from typing import Dict, List
from tabulate import tabulate

from config import Config
from database_analyzer import DatabaseAnalyzer
from field_mapper import FieldMapper
from migration_generator import MigrationGenerator
from logger import StandardizationLogger

class ClickHouseStandardizer:
    def __init__(self):
        self.config = Config()
        self.logger = StandardizationLogger(self.config)
        self.analyzer = DatabaseAnalyzer(self.config)
        self.mapper = FieldMapper(self.config)
        self.migration_gen = MigrationGenerator(self.config)
    
    def analyze_database(self, output_format: str = 'table') -> Dict:
        """Анализ базы данных на соответствие стандартам"""
        self.logger.log_session_start("Анализ базы данных")
        
        try:
            analysis = self.analyzer.analyze_database()
            
            if 'error' in analysis:
                self.logger.log_error(Exception(analysis['error']), "Анализ базы данных")
                return analysis
            
            self.logger.log_analysis_result(analysis)
            
            if output_format == 'json':
                print(json.dumps(analysis, ensure_ascii=False, indent=2))
            else:
                self._print_analysis_table(analysis)
            
            self.logger.log_session_end({'success': True, 'analysis': analysis})
            return analysis
            
        except Exception as e:
            self.logger.log_error(e, "Анализ базы данных")
            self.logger.log_session_end({'success': False, 'error': str(e)})
            return {'error': str(e)}
    
    def _print_analysis_table(self, analysis: Dict):
        """Вывод результатов анализа в табличном формате"""
        print("\n" + "="*60)
        print("АНАЛИЗ БАЗЫ ДАННЫХ CLICKHOUSE")
        print("="*60)
        
        # Общая статистика
        summary = analysis.get('summary', {})
        print(f"\nОбщая статистика:")
        print(f"  База данных: {analysis.get('database_name', 'N/A')}")
        print(f"  Всего таблиц: {analysis.get('total_tables', 0)}")
        print(f"  Таблиц с проблемами: {summary.get('tables_with_issues', 0)}")
        print(f"  Всего столбцов: {summary.get('total_columns', 0)}")
        print(f"  Нестандартных столбцов: {summary.get('non_standard_columns', 0)}")
        
        # Детали по таблицам
        tables_data = []
        for table in analysis.get('tables_analysis', []):
            tables_data.append([
                table['table_name'],
                table['total_columns'],
                table['issues_count'],
                len(table['non_standard_columns'])
            ])
        
        if tables_data:
            print(f"\nДетали по таблицам:")
            print(tabulate(
                tables_data,
                headers=['Таблица', 'Всего столбцов', 'Проблем', 'Нестандартных'],
                tablefmt='grid'
            ))
        
        # Проблемные поля
        print(f"\nПроблемные поля:")
        for table in analysis.get('tables_analysis', []):
            if table['non_standard_columns']:
                print(f"\n  Таблица: {table['table_name']}")
                for column in table['non_standard_columns']:
                    issues = ', '.join(column.get('issues', []))
                    suggestions = ', '.join(column.get('suggestions', []))
                    print(f"    - {column['name']}: {issues}")
                    if suggestions:
                        print(f"      Предложения: {suggestions}")
    
    def create_mapping_plan(self, table_name: str = None) -> Dict:
        """Создание плана преобразования полей"""
        self.logger.log_session_start("Создание плана маппинга", {'table_name': table_name})
        
        try:
            if not self.analyzer.connect():
                error_msg = "Не удалось подключиться к базе данных"
                self.logger.log_error(Exception(error_msg), "Подключение к БД")
                return {'error': error_msg}
            
            if table_name:
                tables = [table_name]
            else:
                tables = self.analyzer.get_tables()
            
            all_mappings = {}
            
            for table in tables:
                columns = self.analyzer.get_table_columns(table)
                field_data = []
                
                for column in columns:
                    field_data.append({
                        'name': column['name'],
                        'type': column['type'],
                        'context': table
                    })
                
                mapping_plan = self.mapper.create_mapping_plan(field_data)
                all_mappings[table] = mapping_plan
                
                self.logger.log_mapping_result(mapping_plan)
            
            self.logger.log_session_end({'success': True, 'mappings': all_mappings})
            return {'success': True, 'mappings': all_mappings}
            
        except Exception as e:
            self.logger.log_error(e, "Создание плана маппинга")
            self.logger.log_session_end({'success': False, 'error': str(e)})
            return {'error': str(e)}
    
    def generate_migrations(self, table_name: str = None) -> Dict:
        """Генерация миграций для стандартизации"""
        self.logger.log_session_start("Генерация миграций", {'table_name': table_name})
        
        try:
            # Получаем план маппинга
            mapping_result = self.create_mapping_plan(table_name)
            if 'error' in mapping_result:
                return mapping_result
            
            migrations_created = []
            
            for table, mappings in mapping_result['mappings'].items():
                # Фильтруем только поля, которые нужно изменить
                fields_to_change = [m for m in mappings if m.get('needs_change', False)]
                
                if fields_to_change:
                    migration_file = self.migration_gen.generate_migration(
                        table, fields_to_change
                    )
                    migrations_created.append(migration_file)
                    
                    # Получаем метаданные для логирования
                    metadata_file = migration_file.replace('.sql', '.json')
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                    
                    self.logger.log_migration_created(migration_file, metadata)
            
            result = {
                'success': True,
                'migrations_created': len(migrations_created),
                'migration_files': migrations_created
            }
            
            self.logger.log_session_end(result)
            return result
            
        except Exception as e:
            self.logger.log_error(e, "Генерация миграций")
            self.logger.log_session_end({'success': False, 'error': str(e)})
            return {'error': str(e)}
    
    def list_migrations(self) -> List[Dict]:
        """Список всех миграций"""
        migrations = self.migration_gen.list_migrations()
        
        if not migrations:
            print("Миграции не найдены")
            return []
        
        print("\n" + "="*80)
        print("СПИСОК МИГРАЦИЙ")
        print("="*80)
        
        table_data = []
        for migration in migrations:
            metadata = migration['metadata']
            table_data.append([
                metadata['migration_name'],
                metadata['table_name'],
                len(metadata['field_mappings']),
                metadata['created_at'],
                'Да' if metadata.get('backup_created') else 'Нет'
            ])
        
        print(tabulate(
            table_data,
            headers=['Имя миграции', 'Таблица', 'Полей', 'Создана', 'Резервная копия'],
            tablefmt='grid'
        ))
        
        return migrations
    
    def execute_migration(self, migration_file: str, dry_run: bool = False) -> Dict:
        """Выполнение миграции"""
        self.logger.log_session_start("Выполнение миграции", {'migration_file': migration_file})
        
        try:
            result = self.migration_gen.execute_migration(migration_file, dry_run)
            self.logger.log_migration_executed(migration_file, result)
            
            self.logger.log_session_end(result)
            return result
            
        except Exception as e:
            self.logger.log_error(e, "Выполнение миграции")
            self.logger.log_session_end({'success': False, 'error': str(e)})
            return {'error': str(e)}

def main():
    parser = argparse.ArgumentParser(description='Инструменты стандартизации ClickHouse')
    subparsers = parser.add_subparsers(dest='command', help='Доступные команды')
    
    # Команда анализа
    analyze_parser = subparsers.add_parser('analyze', help='Анализ базы данных')
    analyze_parser.add_argument('--format', choices=['table', 'json'], default='table',
                              help='Формат вывода результатов')
    
    # Команда маппинга
    mapping_parser = subparsers.add_parser('mapping', help='Создание плана маппинга')
    mapping_parser.add_argument('--table', help='Конкретная таблица для анализа')
    
    # Команда генерации миграций
    migrate_parser = subparsers.add_parser('migrate', help='Генерация миграций')
    migrate_parser.add_argument('--table', help='Конкретная таблица для миграции')
    
    # Команда списка миграций
    subparsers.add_parser('list', help='Список миграций')
    
    # Команда выполнения миграции
    execute_parser = subparsers.add_parser('execute', help='Выполнение миграции')
    execute_parser.add_argument('migration_file', help='Файл миграции для выполнения')
    execute_parser.add_argument('--dry-run', action='store_true', help='Тестовый запуск')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    standardizer = ClickHouseStandardizer()
    
    try:
        if args.command == 'analyze':
            result = standardizer.analyze_database(args.format)
            if 'error' in result:
                print(f"Ошибка: {result['error']}")
                sys.exit(1)
        
        elif args.command == 'mapping':
            result = standardizer.create_mapping_plan(args.table)
            if 'error' in result:
                print(f"Ошибка: {result['error']}")
                sys.exit(1)
        
        elif args.command == 'migrate':
            result = standardizer.generate_migrations(args.table)
            if 'error' in result:
                print(f"Ошибка: {result['error']}")
                sys.exit(1)
            else:
                print(f"Создано миграций: {result['migrations_created']}")
        
        elif args.command == 'list':
            standardizer.list_migrations()
        
        elif args.command == 'execute':
            result = standardizer.execute_migration(args.migration_file, args.dry_run)
            if 'error' in result:
                print(f"Ошибка: {result['error']}")
                sys.exit(1)
            else:
                print(f"Результат: {result['message']}")
    
    except KeyboardInterrupt:
        print("\nОперация прервана пользователем")
        sys.exit(1)
    except Exception as e:
        print(f"Неожиданная ошибка: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()