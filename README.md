# ClickHouse Field Standardization Tools

Инструменты для автоматической стандартизации полей в базе данных ClickHouse с персональными данными. Система работает в фоновом режиме, анализирует популярные наименования и приводит их к единому стандарту.

## Возможности

- 🔍 **Анализ популярных наименований** - выявление самых часто используемых полей
- 🔄 **Детектор похожих полей** - автоматическое группирование схожих наименований
- 🚀 **Фоновая стандартизация** - работа в фоновом режиме без остановки системы
- 📊 **Умное логирование** - детальное отслеживание успешных и неуспешных переименований
- 🎯 **Стандартизация персональных данных** - специальные правила для полей с личной информацией
- 🛡️ **Безопасность** - создание резервных копий и режим тестирования
- 📈 **Статистика и отчеты** - подробная аналитика по стандартизации

## Установка

1. Клонируйте репозиторий:
```bash
git clone <repository-url>
cd standart_db
```

2. Установите зависимости:
```bash
pip install -r requirements.txt
```

3. Настройте конфигурацию:
```bash
cp .env.example .env
# Отредактируйте .env файл с вашими настройками ClickHouse
```

## Быстрый старт

### 1. Демонстрация (без подключения к БД)
```bash
python3 demo_standardizer.py
```

### 2. Запуск фоновой стандартизации
```bash
python3 standardizer_cli.py start --dry-run
```

### 3. Проверка статуса
```bash
python3 standardizer_cli.py status
```

### 4. Просмотр логов
```bash
python3 standardizer_cli.py logs --limit 50
```

### 5. Анализ популярных полей
```bash
python3 standardizer_cli.py popular --limit 20
```

### 6. Интерактивный режим
```bash
python3 standardizer_cli.py interactive
```

## Конфигурация

Создайте файл `.env` на основе `.env.example`:

```env
# ClickHouse настройки
CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=9000
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=your_password
CLICKHOUSE_DATABASE=your_database

# Настройки логирования
LOG_LEVEL=INFO
LOG_FILE=standardization.log
```

## Стандарты именования

Проект следует стандартам ClickHouse именования полей:

### Основные принципы
- **snake_case**: Используйте нижний регистр с подчеркиваниями
- **Префиксы**: `_id`, `_at`, `_status`, `_count`, `_amount`
- **Булевы поля**: `is_`, `has_`, `can_`, `should_`

### Примеры преобразований
- `UserId` → `user_id`
- `OrderNumber` → `order_number`
- `CreatedAt` → `created_at`
- `IsActive` → `is_active`
- `TotalAmount` → `total_amount`

## Структура проекта

```
standart_db/
├── standardizer_cli.py    # Основной CLI для фоновой стандартизации
├── demo_standardizer.py   # Демонстрация без внешних зависимостей
├── background_processor.py # Фоновый процессор стандартизации
├── field_analyzer.py      # Анализатор популярных наименований
├── config.py              # Конфигурация
├── database_analyzer.py   # Анализатор базы данных
├── field_mapper.py        # Маппер полей
├── migration_generator.py # Генератор миграций
├── logger.py              # Система логирования
├── examples.py            # Примеры использования
├── simple_test.py         # Простые тесты
├── requirements.txt       # Зависимости
├── .env.example          # Пример конфигурации
├── migrations/           # Директория миграций
└── README.md            # Документация
```

## API Reference

### BackgroundProcessor (Основной)
```python
from background_processor import BackgroundProcessor

processor = BackgroundProcessor()
processor.start_processing(tables=['users', 'orders'], dry_run=True)
status = processor.get_status()
logs = processor.get_logs(limit=50)
```

### FieldAnalyzer (Анализ популярности)
```python
from field_analyzer import FieldAnalyzer

analyzer = FieldAnalyzer()
analysis = analyzer.analyze_field_frequency(fields)
candidates = analyzer.find_standardization_candidates()
```

### DatabaseAnalyzer
```python
from database_analyzer import DatabaseAnalyzer

analyzer = DatabaseAnalyzer()
analyzer.connect()
tables = analyzer.get_tables()
analysis = analyzer.analyze_database()
```

### FieldMapper
```python
from field_mapper import FieldMapper

mapper = FieldMapper()
mapped_name = mapper.map_field_name('UserId')  # 'user_id'
suggested = mapper.suggest_field_name('UserId', 'UInt64', 'users')
```

## Работа с персональными данными

Система специально оптимизирована для работы с персональными данными и включает:

### Стандартные паттерны для персональных данных
- **Имена**: `name`, `fname`, `lname`, `firstname`, `lastname` → `full_name`
- **Email**: `email`, `mail`, `e_mail`, `email_address` → `email`
- **Телефоны**: `phone`, `telephone`, `mobile`, `cell` → `phone_number`
- **Адреса**: `address`, `addr`, `location` → `address`
- **Даты рождения**: `birth`, `birthday`, `dob` → `birth_date`
- **Идентификаторы**: `id`, `user_id`, `person_id` → `user_id`

### Автоматическое обнаружение похожих полей
Система автоматически группирует похожие поля и предлагает стандартные наименования:
```bash
python3 standardizer_cli.py candidates
```

### Безопасная стандартизация
- Создание резервных копий перед изменениями
- Режим тестирования (dry-run)
- Детальное логирование всех операций
- Возможность отката изменений

## Примеры использования

### Демонстрация (без подключения к БД)
```bash
python3 demo_standardizer.py
```

### Запуск фоновой стандартизации
```bash
# Тестовый режим
python3 standardizer_cli.py start --dry-run

# Реальная стандартизация
python3 standardizer_cli.py start

# Для конкретных таблиц
python3 standardizer_cli.py start --tables users orders products
```

### Мониторинг процесса
```bash
# Статус
python3 standardizer_cli.py status

# Логи
python3 standardizer_cli.py logs --limit 100

# Популярные поля
python3 standardizer_cli.py popular --limit 30
```

## Логирование

Все операции логируются в файл `standardization.log`. Дополнительно создаются сессионные логи в формате JSON.

## Безопасность

- Все миграции создают резервные копии таблиц
- Поддерживается режим dry-run для тестирования
- Валидация миграций перед выполнением
- Детальное логирование всех операций

## Поддержка

Для вопросов и предложений создавайте issues в репозитории.

## Лицензия

MIT License