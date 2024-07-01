from processors._ProcessorMemory import _ProcessorMemory
from typing import Callable, Any

class _ProcessorInterface:
    # Заноcит данные в обработчик
    def push(self, memory_entry):
        pass

    # Получает целевое значение обработчика
    def proceed(self):
        pass

    # Обновляет длительность памяти
    def set_memory_duration(self, duration):
        pass

    # Получает длительность памяти
    def get_memory_duration(self):
        pass

    # Установка обработчика данных в памяти
    def set_processor(self, processor):
        pass

    # Получение текущего обработчика данных
    def get_processor(self):
        pass