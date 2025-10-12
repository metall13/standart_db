# ClickHouse Field Standardization Tools

Инструменты для стандартизации полей в базе данных ClickHouse согласно корпоративным стандартам именования.

## Возможности

- 🔍 **Анализ базы данных** - выявление нестандартных полей
- 🔄 **Автоматическое преобразование** - конвертация полей в snake_case
- 📋 **Планирование миграций** - создание планов переименования
- 🚀 **Генерация миграций** - автоматическое создание SQL миграций
- 📊 **Детальное логирование** - отслеживание всех операций
- 🛡️ **Безопасность** - создание резервных копий перед изменениями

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

### 1. Анализ базы данных
```bash
python main.py analyze
```

### 2. Создание плана маппинга
```bash
python main.py mapping --table users
```

### 3. Генерация миграций
```bash
python main.py migrate --table users
```

### 4. Выполнение миграций
```bash
python main.py execute migrations/20241212_143022_rename_fields_users.sql --dry-run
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
├── main.py                 # Основной CLI интерфейс
├── config.py              # Конфигурация
├── database_analyzer.py   # Анализатор базы данных
├── field_mapper.py        # Маппер полей
├── migration_generator.py # Генератор миграций
├── logger.py              # Система логирования
├── examples.py            # Примеры использования
├── requirements.txt       # Зависимости
├── .env.example          # Пример конфигурации
├── migrations/           # Директория миграций
└── README.md            # Документация
```

## API Reference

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

### MigrationGenerator
```python
from migration_generator import MigrationGenerator

migration_gen = MigrationGenerator()
migration_file = migration_gen.generate_migration('users', field_mappings)
```

## Примеры использования

Запустите примеры:
```bash
python examples.py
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