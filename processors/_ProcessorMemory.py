import time
from numba import jit

class _ProcessorMemory:
    # Инициализация пустой памяти 
    def __init__(self, duration):
        self._memory = []
        self._added = []
        self._deleted = []
        self.duration = duration

    # Занесение данных в память
    def _put(self, to_put):
        self._memory.append(to_put)

    # Удаление устаревших данных из памяти
    # Работает только для последовательно занесённых данных 
    @jit
    def _actualize(self):
        currentTimestamp = time.time()
        deleteUntil = currentTimestamp - self.duration

        leave_from = 0
        for entry in self._memory:
            if entry["timestamp"] < deleteUntil:
                leave_from += 1
        
        if leave_from < len(self._memory):
            self._memory = self._memory[leave_from:]
        else:
            self._memory = []

    def __iter__(self):
        for entry in self._memory:
            yield entry
    
    def __getitem__(self, index):
        return self._memory[index]

    def __len__(self):
        return len(self._memory)