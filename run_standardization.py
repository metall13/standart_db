#!/usr/bin/env python3
"""
Скрипт для запуска стандартизации полей ClickHouse
"""
import sys
import os
import argparse
from datetime import datetime

def main():
    parser = argparse.ArgumentParser(description='Запуск стандартизации полей ClickHouse')
    parser.add_argument('--mode', choices=['demo', 'background', 'interactive'], 
                       default='demo', help='Режим работы')
    parser.add_argument('--dry-run', action='store_true', 
                       help='Тестовый режим без изменений')
    parser.add_argument('--tables', nargs='+', 
                       help='Конкретные таблицы для обработки')
    
    args = parser.parse_args()
    
    print("🎯 СИСТЕМА СТАНДАРТИЗАЦИИ ПОЛЕЙ CLICKHOUSE")
    print("=" * 50)
    print(f"Режим: {args.mode}")
    print(f"Время запуска: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    if args.mode == 'demo':
        print("🚀 Запуск демонстрации...")
        try:
            from demo_standardizer import demo_standardization
            demo_standardization()
        except ImportError as e:
            print(f"❌ Ошибка импорта: {e}")
            print("💡 Убедитесь, что все файлы на месте")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Ошибка демонстрации: {e}")
            sys.exit(1)
    
    elif args.mode == 'background':
        print("🚀 Запуск фоновой стандартизации...")
        try:
            from standardizer_cli import StandardizerCLI
            cli = StandardizerCLI()
            cli.start_standardization(args.tables, args.dry_run)
        except ImportError as e:
            print(f"❌ Ошибка импорта: {e}")
            print("💡 Установите зависимости: pip install -r requirements.txt")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Ошибка фоновой обработки: {e}")
            sys.exit(1)
    
    elif args.mode == 'interactive':
        print("🚀 Запуск интерактивного режима...")
        try:
            from standardizer_cli import StandardizerCLI
            cli = StandardizerCLI()
            cli.interactive_mode()
        except ImportError as e:
            print(f"❌ Ошибка импорта: {e}")
            print("💡 Установите зависимости: pip install -r requirements.txt")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Ошибка интерактивного режима: {e}")
            sys.exit(1)
    
    print("\n✅ Выполнение завершено")

if __name__ == '__main__':
    main()