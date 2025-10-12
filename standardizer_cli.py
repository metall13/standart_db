#!/usr/bin/env python3
"""
CLI для фоновой стандартизации полей ClickHouse
"""
import argparse
import sys
import time
import json
from datetime import datetime
from typing import Dict, List

from config import Config
from background_processor import BackgroundProcessor
from field_analyzer import FieldAnalyzer

class StandardizerCLI:
    def __init__(self):
        self.config = Config()
        self.processor = BackgroundProcessor(self.config)
        self.analyzer = FieldAnalyzer(self.config)
    
    def start_standardization(self, tables: List[str] = None, dry_run: bool = False):
        """Запуск стандартизации"""
        print("🚀 Запуск стандартизации полей ClickHouse")
        print("=" * 50)
        
        if dry_run:
            print("⚠️  РЕЖИМ ТЕСТИРОВАНИЯ (DRY RUN) - изменения не будут применены")
        
        print(f"📊 Анализ популярных наименований...")
        
        # Получаем отчет о популярных полях
        report = self.processor.get_popular_fields_report()
        
        if 'error' in report:
            print(f"❌ Ошибка анализа: {report['error']}")
            return False
        
        print(f"✅ Найдено {report['total_fields']} полей в {report['unique_fields']} уникальных наименований")
        
        if report['popular_fields']:
            print("\n📈 Топ-10 популярных полей:")
            for i, (field, count) in enumerate(report['popular_fields'][:10], 1):
                print(f"  {i:2d}. {field} ({count} раз)")
        
        if report['standardization_candidates']:
            print(f"\n🎯 Найдено {len(report['standardization_candidates'])} кандидатов для стандартизации:")
            for i, candidate in enumerate(report['standardization_candidates'][:5], 1):
                print(f"  {i}. {candidate['most_common']} -> {candidate['suggested_standard']}")
                print(f"     Вариации: {', '.join(candidate['variations'][:3])}{'...' if len(candidate['variations']) > 3 else ''}")
                print(f"     Уверенность: {candidate['confidence']:.2f}")
        
        # Запускаем фоновую обработку
        print(f"\n🔄 Запуск фоновой обработки...")
        self.processor.start_processing(tables, dry_run)
        
        print("✅ Стандартизация запущена в фоновом режиме")
        print("💡 Используйте 'status' для проверки прогресса")
        print("💡 Используйте 'logs' для просмотра логов")
        print("💡 Используйте 'stop' для остановки")
        
        return True
    
    def show_status(self):
        """Показать статус процессора"""
        status = self.processor.get_status()
        
        print("📊 СТАТУС СТАНДАРТИЗАЦИИ")
        print("=" * 30)
        
        if status['is_running']:
            print("🟢 Статус: АКТИВЕН")
        else:
            print("🔴 Статус: ОСТАНОВЛЕН")
        
        stats = status['stats']
        print(f"📋 Обработано таблиц: {stats['processed_tables']}")
        print(f"✅ Переименовано полей: {stats['renamed_fields']}")
        print(f"❌ Ошибок переименования: {stats['failed_renames']}")
        
        if stats['start_time']:
            uptime = status['uptime']
            hours = int(uptime // 3600)
            minutes = int((uptime % 3600) // 60)
            seconds = int(uptime % 60)
            print(f"⏱️  Время работы: {hours:02d}:{minutes:02d}:{seconds:02d}")
        
        if stats['last_activity']:
            print(f"🕐 Последняя активность: {stats['last_activity'].strftime('%H:%M:%S')}")
        
        return status
    
    def show_logs(self, limit: int = 20):
        """Показать логи"""
        logs = self.processor.get_logs(limit)
        
        print(f"📝 ПОСЛЕДНИЕ {len(logs)} ЗАПИСЕЙ ЛОГА")
        print("=" * 40)
        
        for log in logs:
            timestamp = log['timestamp']
            message = log['message']
            
            # Определяем тип сообщения по ключевым словам
            if 'ERROR' in message:
                icon = "❌"
            elif 'WARNING' in message:
                icon = "⚠️ "
            elif 'INFO' in message:
                icon = "ℹ️ "
            else:
                icon = "📝"
            
            print(f"{icon} {timestamp} {message}")
        
        return logs
    
    def stop_standardization(self):
        """Остановить стандартизацию"""
        print("🛑 Остановка стандартизации...")
        self.processor.stop_processing()
        print("✅ Стандартизация остановлена")
        return True
    
    def show_popular_fields(self, limit: int = 20):
        """Показать популярные поля"""
        report = self.processor.get_popular_fields_report()
        
        if 'error' in report:
            print(f"❌ Ошибка: {report['error']}")
            return False
        
        print("📊 ПОПУЛЯРНЫЕ НАИМЕНОВАНИЯ ПОЛЕЙ")
        print("=" * 40)
        
        print(f"📈 Всего полей: {report['total_fields']}")
        print(f"🔢 Уникальных наименований: {report['unique_fields']}")
        
        if report['popular_fields']:
            print(f"\n🏆 Топ-{min(limit, len(report['popular_fields']))} популярных полей:")
            for i, (field, count) in enumerate(report['popular_fields'][:limit], 1):
                print(f"  {i:2d}. {field:<30} ({count:3d} раз)")
        
        if report['variations']:
            print(f"\n🔄 Найдено {len(report['variations'])} групп похожих полей:")
            for i, (base_field, data) in enumerate(list(report['variations'].items())[:10], 1):
                print(f"  {i:2d}. {base_field} ({data['count']} вариаций)")
                print(f"      Вариации: {', '.join(data['variations'][:5])}{'...' if len(data['variations']) > 5 else ''}")
        
        return report
    
    def show_standardization_candidates(self):
        """Показать кандидатов для стандартизации"""
        report = self.processor.get_popular_fields_report()
        
        if 'error' in report:
            print(f"❌ Ошибка: {report['error']}")
            return False
        
        candidates = report.get('standardization_candidates', [])
        
        if not candidates:
            print("✅ Кандидатов для стандартизации не найдено")
            return True
        
        print("🎯 КАНДИДАТЫ ДЛЯ СТАНДАРТИЗАЦИИ")
        print("=" * 50)
        
        for i, candidate in enumerate(candidates, 1):
            print(f"\n{i:2d}. {candidate['most_common']} -> {candidate['suggested_standard']}")
            print(f"    Уверенность: {candidate['confidence']:.2f}")
            print(f"    Вхождений: {candidate['total_occurrences']}")
            print(f"    Вариации: {', '.join(candidate['variations'][:5])}{'...' if len(candidate['variations']) > 5 else ''}")
        
        return candidates
    
    def interactive_mode(self):
        """Интерактивный режим"""
        print("🎮 ИНТЕРАКТИВНЫЙ РЕЖИМ СТАНДАРТИЗАЦИИ")
        print("=" * 40)
        print("Доступные команды:")
        print("  start [--dry-run]  - Запустить стандартизацию")
        print("  status             - Показать статус")
        print("  logs [N]           - Показать последние N логов")
        print("  popular [N]        - Показать популярные поля")
        print("  candidates         - Показать кандидатов для стандартизации")
        print("  stop               - Остановить стандартизацию")
        print("  quit               - Выход")
        print()
        
        while True:
            try:
                command = input("> ").strip().split()
                if not command:
                    continue
                
                cmd = command[0].lower()
                
                if cmd == 'quit' or cmd == 'exit':
                    if self.processor.is_running:
                        print("⚠️  Процессор активен. Остановите его командой 'stop'")
                        continue
                    break
                
                elif cmd == 'start':
                    dry_run = '--dry-run' in command
                    self.start_standardization(dry_run=dry_run)
                
                elif cmd == 'status':
                    self.show_status()
                
                elif cmd == 'logs':
                    limit = 20
                    if len(command) > 1 and command[1].isdigit():
                        limit = int(command[1])
                    self.show_logs(limit)
                
                elif cmd == 'popular':
                    limit = 20
                    if len(command) > 1 and command[1].isdigit():
                        limit = int(command[1])
                    self.show_popular_fields(limit)
                
                elif cmd == 'candidates':
                    self.show_standardization_candidates()
                
                elif cmd == 'stop':
                    self.stop_standardization()
                
                else:
                    print(f"❌ Неизвестная команда: {cmd}")
                
                print()
                
            except KeyboardInterrupt:
                print("\n⚠️  Прервано пользователем")
                if self.processor.is_running:
                    self.stop_standardization()
                break
            except Exception as e:
                print(f"❌ Ошибка: {e}")

def main():
    parser = argparse.ArgumentParser(description='CLI для стандартизации полей ClickHouse')
    subparsers = parser.add_subparsers(dest='command', help='Доступные команды')
    
    # Команда запуска
    start_parser = subparsers.add_parser('start', help='Запустить стандартизацию')
    start_parser.add_argument('--dry-run', action='store_true', help='Тестовый режим без изменений')
    start_parser.add_argument('--tables', nargs='+', help='Конкретные таблицы для обработки')
    
    # Команда статуса
    subparsers.add_parser('status', help='Показать статус')
    
    # Команда логов
    logs_parser = subparsers.add_parser('logs', help='Показать логи')
    logs_parser.add_argument('--limit', type=int, default=20, help='Количество записей')
    
    # Команда популярных полей
    popular_parser = subparsers.add_parser('popular', help='Показать популярные поля')
    popular_parser.add_argument('--limit', type=int, default=20, help='Количество полей')
    
    # Команда кандидатов
    subparsers.add_parser('candidates', help='Показать кандидатов для стандартизации')
    
    # Команда остановки
    subparsers.add_parser('stop', help='Остановить стандартизацию')
    
    # Интерактивный режим
    subparsers.add_parser('interactive', help='Интерактивный режим')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    cli = StandardizerCLI()
    
    try:
        if args.command == 'start':
            cli.start_standardization(args.tables, args.dry_run)
        elif args.command == 'status':
            cli.show_status()
        elif args.command == 'logs':
            cli.show_logs(args.limit)
        elif args.command == 'popular':
            cli.show_popular_fields(args.limit)
        elif args.command == 'candidates':
            cli.show_standardization_candidates()
        elif args.command == 'stop':
            cli.stop_standardization()
        elif args.command == 'interactive':
            cli.interactive_mode()
    
    except KeyboardInterrupt:
        print("\n⚠️  Прервано пользователем")
        if cli.processor.is_running:
            cli.stop_standardization()
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()