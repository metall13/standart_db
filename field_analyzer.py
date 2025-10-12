"""
Анализатор популярных наименований полей в ClickHouse
"""
import re
import logging
from collections import Counter, defaultdict
from typing import Dict, List, Tuple, Set
from difflib import SequenceMatcher
from config import Config

class FieldAnalyzer:
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.logger = self._setup_logger()
        
        # Словарь для анализа популярности
        self.field_frequency = Counter()
        self.field_variations = defaultdict(set)
        self.similarity_threshold = 0.7
        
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
    
    def _setup_logger(self) -> logging.Logger:
        """Настройка логирования"""
        logger = logging.getLogger('FieldAnalyzer')
        logger.setLevel(getattr(logging, self.config.LOG_LEVEL))
        
        if not logger.handlers:
            handler = logging.FileHandler(self.config.LOG_FILE)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    def analyze_field_frequency(self, fields: List[Dict]) -> Dict:
        """Анализ частоты использования полей"""
        self.logger.info(f"Анализ частоты использования {len(fields)} полей")
        
        # Собираем статистику по полям
        for field in fields:
            field_name = field['name'].lower()
            self.field_frequency[field_name] += 1
            
            # Группируем похожие поля
            self._group_similar_fields(field_name)
        
        # Анализируем популярные поля
        popular_fields = self.field_frequency.most_common(20)
        
        # Находим вариации популярных полей
        variations_analysis = self._analyze_variations()
        
        result = {
            'total_fields': len(fields),
            'unique_fields': len(self.field_frequency),
            'popular_fields': popular_fields,
            'variations': variations_analysis,
            'standardization_candidates': self._find_standardization_candidates()
        }
        
        self.logger.info(f"Найдено {len(result['standardization_candidates'])} кандидатов для стандартизации")
        return result
    
    def _group_similar_fields(self, field_name: str):
        """Группировка похожих полей"""
        for existing_field in self.field_variations:
            if self._are_similar(field_name, existing_field):
                self.field_variations[existing_field].add(field_name)
                return
        
        # Если не найдено похожих, создаем новую группу
        self.field_variations[field_name].add(field_name)
    
    def _are_similar(self, field1: str, field2: str) -> bool:
        """Проверка схожести полей"""
        # Удаляем общие суффиксы и префиксы
        clean1 = self._clean_field_name(field1)
        clean2 = self._clean_field_name(field2)
        
        # Проверяем схожесть
        similarity = SequenceMatcher(None, clean1, clean2).ratio()
        
        # Проверяем вхождение одного в другое
        contains_similarity = clean1 in clean2 or clean2 in clean1
        
        return similarity >= self.similarity_threshold or contains_similarity
    
    def _clean_field_name(self, field_name: str) -> str:
        """Очистка имени поля от суффиксов и префиксов"""
        # Удаляем общие суффиксы
        suffixes = ['_id', '_at', '_date', '_time', '_name', '_value', '_text']
        for suffix in suffixes:
            if field_name.endswith(suffix):
                field_name = field_name[:-len(suffix)]
                break
        
        # Удаляем общие префиксы
        prefixes = ['user_', 'client_', 'customer_', 'person_', 'data_']
        for prefix in prefixes:
            if field_name.startswith(prefix):
                field_name = field_name[len(prefix):]
                break
        
        return field_name
    
    def _analyze_variations(self) -> Dict:
        """Анализ вариаций полей"""
        variations = {}
        
        for base_field, variations_set in self.field_variations.items():
            if len(variations_set) > 1:
                variations[base_field] = {
                    'count': len(variations_set),
                    'variations': list(variations_set),
                    'most_common': self._find_most_common_variation(variations_set)
                }
        
        return variations
    
    def _find_most_common_variation(self, variations: Set[str]) -> str:
        """Поиск наиболее часто используемой вариации"""
        frequency_scores = {}
        
        for variation in variations:
            score = 0
            # Бонус за snake_case
            if self._is_snake_case(variation):
                score += 10
            # Бонус за стандартные суффиксы
            if any(variation.endswith(suffix) for suffix in ['_id', '_at', '_name', '_email']):
                score += 5
            # Бонус за длину (не слишком короткие)
            if len(variation) > 3:
                score += 2
            
            frequency_scores[variation] = score
        
        return max(frequency_scores.items(), key=lambda x: x[1])[0]
    
    def _is_snake_case(self, field_name: str) -> bool:
        """Проверка соответствия snake_case"""
        pattern = r'^[a-z][a-z0-9_]*$'
        return bool(re.match(pattern, field_name))
    
    def _find_standardization_candidates(self) -> List[Dict]:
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
        
        # Сортируем по уверенности и количеству вхождений
        candidates.sort(key=lambda x: (x['confidence'], x['total_occurrences']), reverse=True)
        
        return candidates
    
    def _suggest_standard_name(self, field_name: str) -> str:
        """Предложение стандартного имени"""
        # Сначала приводим к snake_case
        standard_name = self._to_snake_case(field_name)
        
        # Применяем правила для персональных данных
        for category, patterns in self.personal_data_patterns.items():
            for pattern in patterns:
                if pattern in standard_name.lower():
                    return self._apply_personal_data_standard(category, standard_name)
        
        return standard_name
    
    def _to_snake_case(self, field_name: str) -> str:
        """Конвертация в snake_case"""
        # Уже в snake_case
        if self._is_snake_case(field_name):
            return field_name
        
        # Конвертируем CamelCase в snake_case
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', field_name)
        s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
        return s2.lower()
    
    def _apply_personal_data_standard(self, category: str, field_name: str) -> str:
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
    
    def _calculate_confidence(self, variations: Set[str], suggested: str) -> float:
        """Расчет уверенности в предложении"""
        confidence = 0.0
        
        # Базовый бонус за количество вариаций
        confidence += min(len(variations) * 0.1, 0.5)
        
        # Бонус за соответствие стандартам
        if self._is_snake_case(suggested):
            confidence += 0.3
        
        # Бонус за стандартные суффиксы
        if any(suggested.endswith(suffix) for suffix in ['_id', '_at', '_name', '_email']):
            confidence += 0.2
        
        # Бонус за длину
        if 3 <= len(suggested) <= 20:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def find_duplicate_fields(self, fields: List[Dict]) -> List[Dict]:
        """Поиск дублирующихся полей"""
        field_groups = defaultdict(list)
        
        for field in fields:
            # Группируем по очищенному имени
            clean_name = self._clean_field_name(field['name'].lower())
            field_groups[clean_name].append(field)
        
        duplicates = []
        for clean_name, field_list in field_groups.items():
            if len(field_list) > 1:
                duplicates.append({
                    'clean_name': clean_name,
                    'fields': field_list,
                    'count': len(field_list),
                    'suggested_standard': self._suggest_standard_name(clean_name)
                })
        
        return duplicates
    
    def generate_standardization_plan(self, fields: List[Dict]) -> Dict:
        """Генерация плана стандартизации"""
        self.logger.info("Генерация плана стандартизации")
        
        # Анализируем частоту
        frequency_analysis = self.analyze_field_frequency(fields)
        
        # Находим дубликаты
        duplicates = self.find_duplicate_fields(fields)
        
        # Создаем план переименования
        rename_plan = []
        
        # Обрабатываем кандидатов для стандартизации
        for candidate in frequency_analysis['standardization_candidates']:
            if candidate['confidence'] > 0.6:  # Высокая уверенность
                for variation in candidate['variations']:
                    if variation != candidate['suggested_standard']:
                        rename_plan.append({
                            'from': variation,
                            'to': candidate['suggested_standard'],
                            'confidence': candidate['confidence'],
                            'reason': 'standardization',
                            'variations_count': len(candidate['variations'])
                        })
        
        # Обрабатываем дубликаты
        for duplicate in duplicates:
            standard_name = duplicate['suggested_standard']
            for field in duplicate['fields']:
                if field['name'].lower() != standard_name:
                    rename_plan.append({
                        'from': field['name'],
                        'to': standard_name,
                        'confidence': 0.9,  # Высокая уверенность для дубликатов
                        'reason': 'duplicate_elimination',
                        'variations_count': duplicate['count']
                    })
        
        # Удаляем дубликаты в плане
        seen = set()
        unique_plan = []
        for item in rename_plan:
            key = (item['from'], item['to'])
            if key not in seen:
                seen.add(key)
                unique_plan.append(item)
        
        plan = {
            'total_fields': len(fields),
            'fields_to_rename': len(unique_plan),
            'rename_plan': unique_plan,
            'frequency_analysis': frequency_analysis,
            'duplicates': duplicates,
            'estimated_impact': self._estimate_impact(unique_plan)
        }
        
        self.logger.info(f"План стандартизации: {len(unique_plan)} полей для переименования")
        return plan
    
    def _estimate_impact(self, rename_plan: List[Dict]) -> Dict:
        """Оценка влияния стандартизации"""
        high_confidence = len([item for item in rename_plan if item['confidence'] > 0.8])
        medium_confidence = len([item for item in rename_plan if 0.5 < item['confidence'] <= 0.8])
        low_confidence = len([item for item in rename_plan if item['confidence'] <= 0.5])
        
        return {
            'high_confidence_changes': high_confidence,
            'medium_confidence_changes': medium_confidence,
            'low_confidence_changes': low_confidence,
            'total_confidence_score': sum(item['confidence'] for item in rename_plan) / len(rename_plan) if rename_plan else 0
        }