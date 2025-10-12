"""
Маппер для преобразования полей ClickHouse в стандартный формат
"""
import re
import logging
from typing import Dict, List, Optional, Tuple
from config import Config

class FieldMapper:
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.logger = self._setup_logger()
        
        # Словарь стандартных преобразований
        self.standard_mappings = {
            # ID поля
            'id': 'id',
            'Id': 'id',
            'ID': 'id',
            'pk': 'id',
            'Pk': 'id',
            'PK': 'id',
            
            # Пользователи
            'UserId': 'user_id',
            'UserID': 'user_id',
            'userid': 'user_id',
            'UserName': 'username',
            'Username': 'username',
            'Email': 'email',
            'Phone': 'phone',
            'PasswordHash': 'password_hash',
            'IsActive': 'is_active',
            'LastLoginAt': 'last_login_at',
            
            # Заказы
            'OrderId': 'order_id',
            'OrderID': 'order_id',
            'OrderNumber': 'order_number',
            'OrderStatus': 'order_status',
            'TotalAmount': 'total_amount',
            'Currency': 'currency',
            'PaymentMethod': 'payment_method',
            'ShippingAddress': 'shipping_address',
            
            # Продукты
            'ProductId': 'product_id',
            'ProductID': 'product_id',
            'ProductName': 'product_name',
            'ProductCode': 'product_code',
            'CategoryId': 'category_id',
            'CategoryID': 'category_id',
            'Price': 'price',
            'StockQuantity': 'stock_quantity',
            'IsAvailable': 'is_available',
            
            # Временные метки
            'CreatedAt': 'created_at',
            'Created': 'created_at',
            'UpdatedAt': 'updated_at',
            'Updated': 'updated_at',
            'DeletedAt': 'deleted_at',
            'Deleted': 'deleted_at',
            'PublishedAt': 'published_at',
            'Published': 'published_at',
        }
        
        # Паттерны для автоматического преобразования
        self.conversion_patterns = [
            # CamelCase в snake_case
            (r'([a-z])([A-Z])', r'\1_\2'),
            # Удаление множественных подчеркиваний
            (r'_+', '_'),
            # Удаление подчеркиваний в начале и конце
            (r'^_+|_+$', ''),
        ]
    
    def _setup_logger(self) -> logging.Logger:
        """Настройка логирования"""
        logger = logging.getLogger('FieldMapper')
        logger.setLevel(getattr(logging, self.config.LOG_LEVEL))
        
        if not logger.handlers:
            handler = logging.FileHandler(self.config.LOG_FILE)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    def map_field_name(self, field_name: str) -> str:
        """Преобразовать имя поля в стандартный формат"""
        original_name = field_name
        
        # Сначала проверяем точные совпадения в словаре
        if field_name in self.standard_mappings:
            mapped_name = self.standard_mappings[field_name]
            self.logger.debug(f"Точное совпадение: {field_name} -> {mapped_name}")
            return mapped_name
        
        # Применяем паттерны преобразования
        mapped_name = field_name
        for pattern, replacement in self.conversion_patterns:
            mapped_name = re.sub(pattern, replacement, mapped_name)
        
        # Приводим к нижнему регистру
        mapped_name = mapped_name.lower()
        
        # Удаляем множественные подчеркивания
        mapped_name = re.sub(r'_+', '_', mapped_name)
        
        # Удаляем подчеркивания в начале и конце
        mapped_name = mapped_name.strip('_')
        
        self.logger.debug(f"Преобразование: {original_name} -> {mapped_name}")
        return mapped_name
    
    def suggest_field_name(self, field_name: str, field_type: str = None, context: str = None) -> str:
        """Предложить стандартное имя поля с учетом контекста"""
        # Сначала применяем базовое преобразование
        suggested_name = self.map_field_name(field_name)
        
        # Если есть контекст, пытаемся улучшить предложение
        if context:
            suggested_name = self._apply_context_rules(suggested_name, context)
        
        # Если есть тип поля, применяем правила для типов
        if field_type:
            suggested_name = self._apply_type_rules(suggested_name, field_type)
        
        return suggested_name
    
    def _apply_context_rules(self, field_name: str, context: str) -> str:
        """Применить правила на основе контекста"""
        context_lower = context.lower()
        
        # Правила для таблиц пользователей
        if 'user' in context_lower or 'account' in context_lower:
            if field_name in ['id', 'pk']:
                return 'user_id'
            elif field_name in ['name', 'username']:
                return 'username'
            elif field_name in ['email', 'mail']:
                return 'email'
            elif field_name in ['phone', 'telephone']:
                return 'phone'
            elif field_name in ['active', 'enabled']:
                return 'is_active'
        
        # Правила для таблиц заказов
        elif 'order' in context_lower:
            if field_name in ['id', 'pk']:
                return 'order_id'
            elif field_name in ['number', 'num']:
                return 'order_number'
            elif field_name in ['status', 'state']:
                return 'order_status'
            elif field_name in ['total', 'amount', 'sum']:
                return 'total_amount'
            elif field_name in ['currency', 'curr']:
                return 'currency'
        
        # Правила для таблиц продуктов
        elif 'product' in context_lower or 'item' in context_lower:
            if field_name in ['id', 'pk']:
                return 'product_id'
            elif field_name in ['name', 'title']:
                return 'product_name'
            elif field_name in ['code', 'sku']:
                return 'product_code'
            elif field_name in ['price', 'cost']:
                return 'price'
            elif field_name in ['stock', 'quantity', 'qty']:
                return 'stock_quantity'
            elif field_name in ['available', 'active']:
                return 'is_available'
        
        return field_name
    
    def _apply_type_rules(self, field_name: str, field_type: str) -> str:
        """Применить правила на основе типа поля"""
        type_lower = field_type.lower()
        
        # Для временных полей
        if 'datetime' in type_lower or 'timestamp' in type_lower:
            if not field_name.endswith('_at'):
                if field_name in ['created', 'creation']:
                    return 'created_at'
                elif field_name in ['updated', 'modified']:
                    return 'updated_at'
                elif field_name in ['deleted']:
                    return 'deleted_at'
                elif field_name in ['published']:
                    return 'published_at'
                else:
                    return f"{field_name}_at"
        
        # Для булевых полей
        elif 'bool' in type_lower or 'uint8' in type_lower:
            if not field_name.startswith(('is_', 'has_', 'can_', 'should_')):
                if field_name in ['active', 'enabled', 'visible']:
                    return f"is_{field_name}"
                elif field_name in ['deleted', 'hidden']:
                    return f"is_{field_name}"
                else:
                    return f"is_{field_name}"
        
        # Для ID полей
        elif 'uint' in type_lower and field_name.endswith('id'):
            if not field_name.endswith('_id'):
                return f"{field_name}_id"
        
        return field_name
    
    def create_mapping_plan(self, fields: List[Dict]) -> List[Dict]:
        """Создать план преобразования полей"""
        mapping_plan = []
        
        for field in fields:
            original_name = field['name']
            suggested_name = self.suggest_field_name(
                original_name, 
                field.get('type'), 
                field.get('context', '')
            )
            
            mapping_item = {
                'original_name': original_name,
                'suggested_name': suggested_name,
                'field_type': field.get('type', ''),
                'context': field.get('context', ''),
                'needs_change': original_name != suggested_name,
                'confidence': self._calculate_confidence(original_name, suggested_name)
            }
            
            mapping_plan.append(mapping_item)
        
        self.logger.info(f"Создан план преобразования для {len(fields)} полей")
        return mapping_plan
    
    def _calculate_confidence(self, original: str, suggested: str) -> float:
        """Вычислить уверенность в предложенном преобразовании"""
        if original == suggested:
            return 1.0
        
        # Если есть точное совпадение в словаре
        if original in self.standard_mappings:
            return 0.9
        
        # Если предложение значительно отличается от оригинала
        if len(suggested) < len(original) * 0.5:
            return 0.3
        
        # Если предложение содержит стандартные суффиксы
        standard_suffixes = ['_id', '_at', '_status', '_count', '_amount']
        if any(suggested.endswith(suffix) for suffix in standard_suffixes):
            return 0.8
        
        # Базовая уверенность
        return 0.6
    
    def validate_mapping_plan(self, mapping_plan: List[Dict]) -> List[Dict]:
        """Валидация плана преобразования"""
        issues = []
        
        # Проверяем на дубликаты
        suggested_names = [item['suggested_name'] for item in mapping_plan]
        duplicates = [name for name in set(suggested_names) if suggested_names.count(name) > 1]
        
        if duplicates:
            issues.append({
                'type': 'duplicate_names',
                'message': f"Найдены дублирующиеся имена: {duplicates}",
                'severity': 'error'
            })
        
        # Проверяем на слишком короткие имена
        short_names = [item for item in mapping_plan if len(item['suggested_name']) < 2]
        if short_names:
            issues.append({
                'type': 'short_names',
                'message': f"Найдены слишком короткие имена: {[item['suggested_name'] for item in short_names]}",
                'severity': 'warning'
            })
        
        # Проверяем на нестандартные символы
        invalid_chars = []
        for item in mapping_plan:
            if not re.match(r'^[a-z][a-z0-9_]*$', item['suggested_name']):
                invalid_chars.append(item['suggested_name'])
        
        if invalid_chars:
            issues.append({
                'type': 'invalid_characters',
                'message': f"Найдены имена с недопустимыми символами: {invalid_chars}",
                'severity': 'error'
            })
        
        self.logger.info(f"Валидация завершена: {len(issues)} проблем")
        return issues