#!/usr/bin/env python3
"""
Тестовый скрипт для проверки инструментов стандартизации
"""
import sys
import os
from main import ClickHouseStandardizer

def test_field_mapping():
    """Тест маппинга полей"""
    print("=== ТЕСТ МАППИНГА ПОЛЕЙ ===")
    
    from field_mapper import FieldMapper
    mapper = FieldMapper()
    
    test_cases = [
        ('UserId', 'user_id'),
        ('OrderNumber', 'order_number'),
        ('CreatedAt', 'created_at'),
        ('IsActive', 'is_active'),
        ('TotalAmount', 'total_amount'),
        ('ProductName', 'product_name'),
        ('StockQuantity', 'stock_quantity'),
        ('LastLoginAt', 'last_login_at'),
        ('PaymentMethod', 'payment_method'),
        ('ShippingAddress', 'shipping_address')
    ]
    
    passed = 0
    total = len(test_cases)
    
    for original, expected in test_cases:
        result = mapper.map_field_name(original)
        if result == expected:
            print(f"✅ {original} -> {result}")
            passed += 1
        else:
            print(f"❌ {original} -> {result} (ожидалось: {expected})")
    
    print(f"\nРезультат: {passed}/{total} тестов пройдено")
    return passed == total

def test_database_analyzer():
    """Тест анализатора базы данных"""
    print("\n=== ТЕСТ АНАЛИЗАТОРА БД ===")
    
    from database_analyzer import DatabaseAnalyzer
    analyzer = DatabaseAnalyzer()
    
    # Тест проверки snake_case
    test_fields = [
        ('user_id', True),
        ('UserId', False),
        ('user-name', False),
        ('userName', False),
        ('user_id_123', True),
        ('_user_id', False),
        ('user_id_', False)
    ]
    
    passed = 0
    total = len(test_fields)
    
    for field, expected in test_fields:
        result = analyzer.is_snake_case(field)
        if result == expected:
            print(f"✅ {field}: {result}")
            passed += 1
        else:
            print(f"❌ {field}: {result} (ожидалось: {expected})")
    
    print(f"\nРезультат: {passed}/{total} тестов пройдено")
    return passed == total

def test_migration_generator():
    """Тест генератора миграций"""
    print("\n=== ТЕСТ ГЕНЕРАТОРА МИГРАЦИЙ ===")
    
    from migration_generator import MigrationGenerator
    migration_gen = MigrationGenerator()
    
    # Тестовые данные
    test_mappings = [
        {
            'original_name': 'UserId',
            'suggested_name': 'user_id',
            'needs_change': True,
            'field_type': 'UInt64'
        },
        {
            'original_name': 'UserName',
            'suggested_name': 'username',
            'needs_change': True,
            'field_type': 'String'
        }
    ]
    
    try:
        # Создаем тестовую миграцию
        migration_file = migration_gen.generate_migration('test_table', test_mappings)
        
        if os.path.exists(migration_file):
            print(f"✅ Миграция создана: {migration_file}")
            
            # Проверяем содержимое
            with open(migration_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if 'ALTER TABLE' in content and 'RENAME COLUMN' in content:
                print("✅ Миграция содержит необходимые SQL команды")
                return True
            else:
                print("❌ Миграция не содержит необходимые SQL команды")
                return False
        else:
            print("❌ Файл миграции не создан")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка создания миграции: {e}")
        return False

def test_logging():
    """Тест системы логирования"""
    print("\n=== ТЕСТ СИСТЕМЫ ЛОГИРОВАНИЯ ===")
    
    from logger import StandardizationLogger
    logger = StandardizationLogger()
    
    try:
        # Тестовые операции
        logger.log_session_start("Тестовая операция")
        logger.log_info("Тестовое сообщение", "Тест")
        logger.log_warning("Тестовое предупреждение", "Тест")
        
        # Получаем сводку
        summary = logger.get_session_summary()
        
        if summary['total_logs'] > 0:
            print("✅ Логирование работает корректно")
            print(f"   Логов в сессии: {summary['total_logs']}")
            return True
        else:
            print("❌ Логирование не работает")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка логирования: {e}")
        return False

def test_cli_interface():
    """Тест CLI интерфейса"""
    print("\n=== ТЕСТ CLI ИНТЕРФЕЙСА ===")
    
    try:
        # Тестируем создание стандартизатора
        standardizer = ClickHouseStandardizer()
        
        if standardizer.config and standardizer.logger:
            print("✅ CLI интерфейс инициализирован корректно")
            return True
        else:
            print("❌ Ошибка инициализации CLI интерфейса")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка CLI интерфейса: {e}")
        return False

def run_all_tests():
    """Запуск всех тестов"""
    print("ЗАПУСК ТЕСТОВ СТАНДАРТИЗАЦИИ")
    print("=" * 50)
    
    tests = [
        ("Маппинг полей", test_field_mapping),
        ("Анализатор БД", test_database_analyzer),
        ("Генератор миграций", test_migration_generator),
        ("Система логирования", test_logging),
        ("CLI интерфейс", test_cli_interface)
    ]
    
    passed_tests = 0
    total_tests = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        try:
            if test_func():
                passed_tests += 1
        except Exception as e:
            print(f"❌ Ошибка в тесте {test_name}: {e}")
    
    print("\n" + "=" * 50)
    print(f"РЕЗУЛЬТАТ: {passed_tests}/{total_tests} тестов пройдено")
    
    if passed_tests == total_tests:
        print("🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        return True
    else:
        print("⚠️  НЕКОТОРЫЕ ТЕСТЫ НЕ ПРОЙДЕНЫ")
        return False

if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)