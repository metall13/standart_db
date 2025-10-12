"""
Примеры использования инструментов стандартизации ClickHouse
"""
import json
from main import ClickHouseStandardizer

def example_analysis():
    """Пример анализа базы данных"""
    print("=== ПРИМЕР АНАЛИЗА БАЗЫ ДАННЫХ ===")
    
    standardizer = ClickHouseStandardizer()
    
    # Анализ всей базы данных
    result = standardizer.analyze_database()
    
    if 'error' in result:
        print(f"Ошибка анализа: {result['error']}")
    else:
        print("Анализ завершен успешно")
        print(f"Найдено проблем: {result.get('total_issues', 0)}")

def example_mapping():
    """Пример создания плана маппинга"""
    print("\n=== ПРИМЕР СОЗДАНИЯ ПЛАНА МАППИНГА ===")
    
    standardizer = ClickHouseStandardizer()
    
    # Создание плана маппинга для конкретной таблицы
    result = standardizer.create_mapping_plan('users')
    
    if 'error' in result:
        print(f"Ошибка создания плана: {result['error']}")
    else:
        print("План маппинга создан успешно")
        for table, mappings in result['mappings'].items():
            print(f"\nТаблица: {table}")
            for mapping in mappings:
                if mapping['needs_change']:
                    print(f"  {mapping['original_name']} -> {mapping['suggested_name']}")

def example_migration():
    """Пример генерации миграций"""
    print("\n=== ПРИМЕР ГЕНЕРАЦИИ МИГРАЦИЙ ===")
    
    standardizer = ClickHouseStandardizer()
    
    # Генерация миграций для всех таблиц
    result = standardizer.generate_migrations()
    
    if 'error' in result:
        print(f"Ошибка генерации миграций: {result['error']}")
    else:
        print(f"Создано миграций: {result['migrations_created']}")
        for migration_file in result['migration_files']:
            print(f"  - {migration_file}")

def example_field_mapping():
    """Пример работы с маппером полей"""
    print("\n=== ПРИМЕР РАБОТЫ С МАППЕРОМ ПОЛЕЙ ===")
    
    from field_mapper import FieldMapper
    
    mapper = FieldMapper()
    
    # Примеры полей для преобразования
    test_fields = [
        'UserId',
        'UserName', 
        'OrderID',
        'TotalAmount',
        'CreatedAt',
        'IsActive',
        'ProductName',
        'StockQuantity'
    ]
    
    print("Преобразование полей:")
    for field in test_fields:
        mapped = mapper.map_field_name(field)
        suggested = mapper.suggest_field_name(field, 'String', 'users')
        print(f"  {field} -> {mapped} (предложение: {suggested})")

def example_database_analyzer():
    """Пример работы с анализатором базы данных"""
    print("\n=== ПРИМЕР РАБОТЫ С АНАЛИЗАТОРОМ БД ===")
    
    from database_analyzer import DatabaseAnalyzer
    
    analyzer = DatabaseAnalyzer()
    
    # Проверка подключения
    if analyzer.connect():
        print("Подключение к ClickHouse успешно")
        
        # Получение списка таблиц
        tables = analyzer.get_tables()
        print(f"Найдено таблиц: {len(tables)}")
        
        # Анализ первой таблицы (если есть)
        if tables:
            table_name = tables[0]
            print(f"\nАнализ таблицы: {table_name}")
            
            columns = analyzer.get_table_columns(table_name)
            print(f"Столбцов в таблице: {len(columns)}")
            
            for column in columns[:5]:  # Показываем первые 5 столбцов
                analysis = analyzer.analyze_field(column['name'])
                print(f"  {column['name']}: {analysis['is_snake_case']} (проблемы: {len(analysis['issues'])})")
    else:
        print("Ошибка подключения к ClickHouse")

def example_logging():
    """Пример работы с системой логирования"""
    print("\n=== ПРИМЕР РАБОТЫ С ЛОГИРОВАНИЕМ ===")
    
    from logger import StandardizationLogger
    
    logger = StandardizationLogger()
    
    # Логирование различных событий
    logger.log_session_start("Тестовая операция", {'test': True})
    logger.log_info("Тестовое информационное сообщение", "Тест")
    logger.log_warning("Тестовое предупреждение", "Тест")
    
    # Получение сводки сессии
    summary = logger.get_session_summary()
    print(f"Логов в сессии: {summary['total_logs']}")
    print(f"Ошибок: {summary['errors_count']}")
    print(f"Предупреждений: {summary['warnings_count']}")
    
    logger.log_session_end({'success': True, 'test': True})

def run_all_examples():
    """Запуск всех примеров"""
    print("ЗАПУСК ПРИМЕРОВ ИСПОЛЬЗОВАНИЯ")
    print("=" * 50)
    
    try:
        example_field_mapping()
        example_database_analyzer()
        example_logging()
        example_analysis()
        example_mapping()
        example_migration()
        
        print("\n" + "=" * 50)
        print("ВСЕ ПРИМЕРЫ ВЫПОЛНЕНЫ УСПЕШНО")
        
    except Exception as e:
        print(f"\nОшибка при выполнении примеров: {e}")

if __name__ == '__main__':
    run_all_examples()