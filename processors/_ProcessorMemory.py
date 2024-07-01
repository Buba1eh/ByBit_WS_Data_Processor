import time

class _ProcessorMemory:
    # Инициализация пустой памяти 
    def __init__(self, duration):
        self._memory = []
        self.duration = duration

    # Занесение данных в память
    def _put(self, to_put):
        self._memory.append(to_put)

    # Удаление устаревших данных из памяти
    def _actualize(self):
        currentTimestamp = time.time()
        deleteUntil = currentTimestamp - self.duration
        self._memory = list(filter(
            lambda entry: entry["timestamp"] >= deleteUntil,
            self._memory
        ))
    
    def __iter__(self):
        for entry in self._memory:
            yield entry
    
    def __getitem__(self, index):
        return self._memory[index]

    def __len__(self):
        return len(self._memory)