#!/usr/bin/env python3
"""
Демонстрация стандартизации полей ClickHouse без внешних зависимостей
"""
import re
import json
from collections import Counter, defaultdict
from datetime import datetime
from difflib import SequenceMatcher

class DemoFieldAnalyzer:
    def __init__(self):
        # Стандартные паттерны для персональных данных
        self.personal_data_patterns = {
            'name': ['name', 'fname', 'lname', 'firstname', 'lastname', 'fullname', 'имя', 'фамилия'],
            'email': ['email', 'mail', 'e_mail', 'email_address', 'почта', 'электронная_почта'],
            'phone': ['phone', 'telephone', 'tel', 'mobile', 'cell', 'телефон', 'мобильный'],
            'address': ['address', 'addr', 'location', 'адрес', 'местоположение'],
            'birth_date': ['birth', 'birthday', 'dob', 'date_of_birth', 'дата_рождения'],
            'id': ['id', 'user_id', 'person_id', 'client_id', 'customer_id', 'идентификатор'],
            'created': ['created', 'created_at', 'creation_date', 'дата_создания'],
            'updated': ['updated', 'updated_at', 'modification_date', 'дата_обновления']
        }
        
        self.field_frequency = Counter()
        self.field_variations = defaultdict(set)
        self.similarity_threshold = 0.7
    
    def analyze_fields(self, fields):
        """Анализ полей"""
        print(f"🔍 Анализ {len(fields)} полей...")
        
        # Собираем статистику
        for field in fields:
            field_name = field.lower()
            self.field_frequency[field_name] += 1
            self._group_similar_fields(field_name)
        
        # Анализируем результаты
        popular_fields = self.field_frequency.most_common(10)
        variations = self._analyze_variations()
        candidates = self._find_standardization_candidates()
        
        return {
            'total_fields': len(fields),
            'unique_fields': len(self.field_frequency),
            'popular_fields': popular_fields,
            'variations': variations,
            'candidates': candidates
        }
    
    def _group_similar_fields(self, field_name):
        """Группировка похожих полей"""
        for existing_field in self.field_variations:
            if self._are_similar(field_name, existing_field):
                self.field_variations[existing_field].add(field_name)
                return
        
        self.field_variations[field_name].add(field_name)
    
    def _are_similar(self, field1, field2):
        """Проверка схожести полей"""
        clean1 = self._clean_field_name(field1)
        clean2 = self._clean_field_name(field2)
        
        similarity = SequenceMatcher(None, clean1, clean2).ratio()
        contains_similarity = clean1 in clean2 or clean2 in clean1
        
        return similarity >= self.similarity_threshold or contains_similarity
    
    def _clean_field_name(self, field_name):
        """Очистка имени поля"""
        suffixes = ['_id', '_at', '_date', '_time', '_name', '_value', '_text']
        for suffix in suffixes:
            if field_name.endswith(suffix):
                field_name = field_name[:-len(suffix)]
                break
        
        prefixes = ['user_', 'client_', 'customer_', 'person_', 'data_']
        for prefix in prefixes:
            if field_name.startswith(prefix):
                field_name = field_name[len(prefix):]
                break
        
        return field_name
    
    def _analyze_variations(self):
        """Анализ вариаций"""
        variations = {}
        
        for base_field, variations_set in self.field_variations.items():
            if len(variations_set) > 1:
                variations[base_field] = {
                    'count': len(variations_set),
                    'variations': list(variations_set),
                    'most_common': self._find_most_common_variation(variations_set)
                }
        
        return variations
    
    def _find_most_common_variation(self, variations):
        """Поиск наиболее популярной вариации"""
        frequency_scores = {}
        
        for variation in variations:
            score = 0
            if self._is_snake_case(variation):
                score += 10
            if any(variation.endswith(suffix) for suffix in ['_id', '_at', '_name', '_email']):
                score += 5
            if len(variation) > 3:
                score += 2
            
            frequency_scores[variation] = score
        
        return max(frequency_scores.items(), key=lambda x: x[1])[0]
    
    def _is_snake_case(self, field_name):
        """Проверка snake_case"""
        pattern = r'^[a-z][a-z0-9_]*$'
        return bool(re.match(pattern, field_name))
    
    def _find_standardization_candidates(self):
        """Поиск кандидатов для стандартизации"""
        candidates = []
        
        for base_field, variations_set in self.field_variations.items():
            if len(variations_set) > 1:
                most_common = self._find_most_common_variation(variations_set)
                standard_name = self._suggest_standard_name(most_common)
                
                candidates.append({
                    'base_field': base_field,
                    'variations': list(variations_set),
                    'most_common': most_common,
                    'suggested_standard': standard_name,
                    'total_occurrences': sum(self.field_frequency[v] for v in variations_set),
                    'confidence': self._calculate_confidence(variations_set, standard_name)
                })
        
        candidates.sort(key=lambda x: (x['confidence'], x['total_occurrences']), reverse=True)
        return candidates
    
    def _suggest_standard_name(self, field_name):
        """Предложение стандартного имени"""
        standard_name = self._to_snake_case(field_name)
        
        for category, patterns in self.personal_data_patterns.items():
            for pattern in patterns:
                if pattern in standard_name.lower():
                    return self._apply_personal_data_standard(category, standard_name)
        
        return standard_name
    
    def _to_snake_case(self, field_name):
        """Конвертация в snake_case"""
        if self._is_snake_case(field_name):
            return field_name
        
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', field_name)
        s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
        return s2.lower()
    
    def _apply_personal_data_standard(self, category, field_name):
        """Применение стандартов для персональных данных"""
        standards = {
            'name': 'full_name',
            'email': 'email',
            'phone': 'phone_number',
            'address': 'address',
            'birth_date': 'birth_date',
            'id': 'user_id',
            'created': 'created_at',
            'updated': 'updated_at'
        }
        
        return standards.get(category, field_name)
    
    def _calculate_confidence(self, variations, suggested):
        """Расчет уверенности"""
        confidence = 0.0
        
        confidence += min(len(variations) * 0.1, 0.5)
        
        if self._is_snake_case(suggested):
            confidence += 0.3
        
        if any(suggested.endswith(suffix) for suffix in ['_id', '_at', '_name', '_email']):
            confidence += 0.2
        
        if 3 <= len(suggested) <= 20:
            confidence += 0.1
        
        return min(confidence, 1.0)

def demo_standardization():
    """Демонстрация стандартизации"""
    print("🎯 ДЕМОНСТРАЦИЯ СТАНДАРТИЗАЦИИ ПОЛЕЙ CLICKHOUSE")
    print("=" * 60)
    
    # Примеры полей из реальной базы данных
    sample_fields = [
        # Пользователи
        'UserId', 'user_id', 'UserID', 'userid', 'ID',
        'UserName', 'username', 'Name', 'FullName', 'full_name',
        'Email', 'email', 'EmailAddress', 'e_mail', 'почта',
        'Phone', 'phone', 'Telephone', 'Mobile', 'телефон',
        'Address', 'address', 'Location', 'адрес',
        'BirthDate', 'birth_date', 'Birthday', 'DOB', 'дата_рождения',
        'CreatedAt', 'created_at', 'CreationDate', 'дата_создания',
        'UpdatedAt', 'updated_at', 'ModificationDate', 'дата_обновления',
        'IsActive', 'is_active', 'Active', 'Enabled',
        
        # Заказы
        'OrderId', 'order_id', 'OrderID', 'orderid',
        'OrderNumber', 'order_number', 'OrderNum', 'ordernum',
        'OrderStatus', 'order_status', 'Status', 'state',
        'TotalAmount', 'total_amount', 'Total', 'Sum', 'Amount',
        'Currency', 'currency', 'Curr',
        'PaymentMethod', 'payment_method', 'Payment', 'PayMethod',
        'ShippingAddress', 'shipping_address', 'ShipAddr', 'DeliveryAddress',
        
        # Продукты
        'ProductId', 'product_id', 'ProductID', 'productid',
        'ProductName', 'product_name', 'Name', 'Title', 'ProductTitle',
        'ProductCode', 'product_code', 'Code', 'SKU', 'sku',
        'CategoryId', 'category_id', 'CategoryID', 'categoryid',
        'Price', 'price', 'Cost', 'Value',
        'StockQuantity', 'stock_quantity', 'Stock', 'Quantity', 'Qty',
        'IsAvailable', 'is_available', 'Available', 'InStock'
    ]
    
    analyzer = DemoFieldAnalyzer()
    
    # Анализируем поля
    print(f"📊 Анализ {len(sample_fields)} полей...")
    analysis = analyzer.analyze_fields(sample_fields)
    
    print(f"\n📈 РЕЗУЛЬТАТЫ АНАЛИЗА:")
    print(f"   Всего полей: {analysis['total_fields']}")
    print(f"   Уникальных наименований: {analysis['unique_fields']}")
    
    # Показываем популярные поля
    print(f"\n🏆 ТОП-10 ПОПУЛЯРНЫХ ПОЛЕЙ:")
    for i, (field, count) in enumerate(analysis['popular_fields'], 1):
        print(f"   {i:2d}. {field:<25} ({count:2d} раз)")
    
    # Показываем вариации
    if analysis['variations']:
        print(f"\n🔄 НАЙДЕНО {len(analysis['variations'])} ГРУПП ПОХОЖИХ ПОЛЕЙ:")
        for i, (base_field, data) in enumerate(list(analysis['variations'].items())[:10], 1):
            print(f"   {i:2d}. {base_field} ({data['count']} вариаций)")
            print(f"       Вариации: {', '.join(data['variations'][:5])}{'...' if len(data['variations']) > 5 else ''}")
    
    # Показываем кандидатов для стандартизации
    if analysis['candidates']:
        print(f"\n🎯 КАНДИДАТЫ ДЛЯ СТАНДАРТИЗАЦИИ:")
        for i, candidate in enumerate(analysis['candidates'][:10], 1):
            print(f"\n   {i:2d}. {candidate['most_common']} -> {candidate['suggested_standard']}")
            print(f"       Уверенность: {candidate['confidence']:.2f}")
            print(f"       Вхождений: {candidate['total_occurrences']}")
            print(f"       Вариации: {', '.join(candidate['variations'][:5])}{'...' if len(candidate['variations']) > 5 else ''}")
    
    # Показываем план переименования
    print(f"\n📋 ПЛАН ПЕРЕИМЕНОВАНИЯ:")
    rename_count = 0
    for candidate in analysis['candidates']:
        if candidate['confidence'] > 0.6:
            for variation in candidate['variations']:
                if variation != candidate['suggested_standard']:
                    rename_count += 1
                    print(f"   {variation:<25} -> {candidate['suggested_standard']}")
    
    print(f"\n✅ Всего полей для переименования: {rename_count}")
    
    # Сохраняем результаты
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = f"standardization_report_{timestamp}.json"
    
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 Отчет сохранен: {report_file}")
    
    return analysis

if __name__ == '__main__':
    demo_standardization()