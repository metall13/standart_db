#!/usr/bin/env python3
"""
Простой тест без внешних зависимостей
"""
import sys
import os

def test_field_mapping():
    """Тест маппинга полей без внешних зависимостей"""
    print("=== ТЕСТ МАППИНГА ПОЛЕЙ ===")
    
    # Импортируем только нужные модули
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    try:
        from field_mapper import FieldMapper
        mapper = FieldMapper()
        
        test_cases = [
            ('UserId', 'user_id'),
            ('OrderNumber', 'order_number'),
            ('CreatedAt', 'created_at'),
            ('IsActive', 'is_active'),
            ('TotalAmount', 'total_amount')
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
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def test_database_analyzer():
    """Тест анализатора без подключения к БД"""
    print("\n=== ТЕСТ АНАЛИЗАТОРА БД ===")
    
    try:
        from database_analyzer import DatabaseAnalyzer
        analyzer = DatabaseAnalyzer()
        
        # Тест проверки snake_case
        test_fields = [
            ('user_id', True),
            ('UserId', False),
            ('user-name', False),
            ('userName', False),
            ('user_id_123', True)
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
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def test_config():
    """Тест конфигурации"""
    print("\n=== ТЕСТ КОНФИГУРАЦИИ ===")
    
    try:
        from config import Config
        config = Config()
        
        # Проверяем основные настройки
        required_attrs = [
            'CLICKHOUSE_HOST',
            'CLICKHOUSE_PORT', 
            'CLICKHOUSE_USER',
            'CLICKHOUSE_DATABASE',
            'LOG_LEVEL',
            'LOG_FILE'
        ]
        
        passed = 0
        total = len(required_attrs)
        
        for attr in required_attrs:
            if hasattr(config, attr):
                print(f"✅ {attr}: {getattr(config, attr)}")
                passed += 1
            else:
                print(f"❌ {attr}: отсутствует")
        
        print(f"\nРезультат: {passed}/{total} атрибутов найдено")
        return passed == total
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def run_simple_tests():
    """Запуск простых тестов"""
    print("ЗАПУСК ПРОСТЫХ ТЕСТОВ")
    print("=" * 40)
    
    tests = [
        ("Конфигурация", test_config),
        ("Маппинг полей", test_field_mapping),
        ("Анализатор БД", test_database_analyzer)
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
    
    print("\n" + "=" * 40)
    print(f"РЕЗУЛЬТАТ: {passed_tests}/{total_tests} тестов пройдено")
    
    if passed_tests == total_tests:
        print("🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        return True
    else:
        print("⚠️  НЕКОТОРЫЕ ТЕСТЫ НЕ ПРОЙДЕНЫ")
        return False

if __name__ == '__main__':
    success = run_simple_tests()
    sys.exit(0 if success else 1)