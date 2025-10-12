# Руководство по использованию системы стандартизации полей ClickHouse

## 🚀 Быстрый старт

### 1. Демонстрация (рекомендуется для начала)
```bash
python3 run_standardization.py --mode demo
```
Эта команда покажет, как система анализирует поля и предлагает стандартизацию без подключения к реальной базе данных.

### 2. Настройка подключения к ClickHouse
Создайте файл `.env` на основе `.env.example`:
```bash
cp .env.example .env
```

Отредактируйте `.env`:
```env
CLICKHOUSE_HOST=your_host
CLICKHOUSE_PORT=9000
CLICKHOUSE_USER=your_user
CLICKHOUSE_PASSWORD=your_password
CLICKHOUSE_DATABASE=your_database
```

### 3. Установка зависимостей (для работы с реальной БД)
```bash
pip install -r requirements.txt
```

## 📊 Основные команды

### Анализ популярных полей
```bash
# Показать топ-20 популярных полей
python3 standardizer_cli.py popular --limit 20

# Показать кандидатов для стандартизации
python3 standardizer_cli.py candidates
```

### Запуск стандартизации
```bash
# Тестовый режим (рекомендуется сначала)
python3 standardizer_cli.py start --dry-run

# Реальная стандартизация
python3 standardizer_cli.py start

# Для конкретных таблиц
python3 standardizer_cli.py start --tables users orders products
```

### Мониторинг процесса
```bash
# Статус процессора
python3 standardizer_cli.py status

# Последние 50 записей лога
python3 standardizer_cli.py logs --limit 50

# Остановка процесса
python3 standardizer_cli.py stop
```

### Интерактивный режим
```bash
python3 standardizer_cli.py interactive
```

## 🎯 Как работает система

### 1. Анализ популярности
Система анализирует все поля в базе данных и выявляет:
- Самые часто используемые наименования
- Группы похожих полей
- Кандидатов для стандартизации

### 2. Группировка похожих полей
Автоматически группирует поля по схожести:
- `UserId`, `user_id`, `userid` → группа "user_id"
- `Email`, `email`, `e_mail` → группа "email"
- `CreatedAt`, `created_at`, `creation_date` → группа "created_at"

### 3. Предложение стандартов
Для каждой группы предлагает стандартное наименование:
- Приоритет snake_case
- Соответствие корпоративным стандартам
- Учет контекста (персональные данные)

### 4. Безопасное переименование
- Создание резервных копий
- Поэтапное переименование
- Детальное логирование
- Возможность отката

## 📋 Стандарты для персональных данных

### Имена пользователей
- `name`, `fname`, `lname`, `firstname`, `lastname` → `full_name`
- `username`, `user_name` → `username`

### Контактная информация
- `email`, `mail`, `e_mail`, `email_address` → `email`
- `phone`, `telephone`, `mobile`, `cell` → `phone_number`
- `address`, `addr`, `location` → `address`

### Идентификаторы
- `id`, `user_id`, `person_id`, `client_id` → `user_id`
- `order_id`, `orderid` → `order_id`
- `product_id`, `productid` → `product_id`

### Временные метки
- `created`, `created_at`, `creation_date` → `created_at`
- `updated`, `updated_at`, `modification_date` → `updated_at`
- `birth`, `birthday`, `dob`, `date_of_birth` → `birth_date`

### Статусы и флаги
- `active`, `enabled`, `is_active` → `is_active`
- `available`, `in_stock`, `is_available` → `is_available`

## 🔍 Мониторинг и логирование

### Логи системы
Все операции записываются в `standardization.log`:
```
2025-10-12 11:18:49 - FieldAnalyzer - INFO - Анализ 100 полей...
2025-10-12 11:18:49 - FieldAnalyzer - INFO - Найдено 21 групп похожих полей
2025-10-12 11:18:49 - BackgroundProcessor - INFO - Переименовано: userid -> user_id
```

### Статистика процесса
```bash
python3 standardizer_cli.py status
```
Показывает:
- Статус процессора (активен/остановлен)
- Количество обработанных таблиц
- Количество переименованных полей
- Количество ошибок
- Время работы

### Отчеты
Система создает JSON отчеты с детальной информацией:
- `standardization_report_YYYYMMDD_HHMMSS.json` - полный отчет анализа
- `session_YYYYMMDD_HHMMSS.json` - лог сессии

## ⚠️ Важные замечания

### Безопасность
1. **Всегда тестируйте в dry-run режиме** перед реальными изменениями
2. **Создавайте резервные копии** базы данных
3. **Проверяйте логи** на наличие ошибок
4. **Тестируйте на копии** продакшн данных

### Производительность
- Процесс работает в фоновом режиме
- Не блокирует работу с базой данных
- Можно остановить и возобновить в любой момент

### Ограничения ClickHouse
- ClickHouse не поддерживает прямое переименование столбцов
- Система создает новые таблицы с правильными именами
- Требуется дополнительное место на диске

## 🛠️ Устранение неполадок

### Ошибки подключения
```bash
# Проверьте настройки в .env
cat .env

# Проверьте доступность ClickHouse
telnet your_host 9000
```

### Ошибки переименования
```bash
# Проверьте логи
python3 standardizer_cli.py logs --limit 100

# Проверьте статус
python3 standardizer_cli.py status
```

### Восстановление после ошибок
1. Остановите процесс: `python3 standardizer_cli.py stop`
2. Проверьте логи на ошибки
3. Исправьте проблемы
4. Запустите заново: `python3 standardizer_cli.py start`

## 📞 Поддержка

При возникновении проблем:
1. Проверьте логи системы
2. Убедитесь в правильности настроек подключения
3. Протестируйте в dry-run режиме
4. Создайте issue в репозитории с описанием проблемы