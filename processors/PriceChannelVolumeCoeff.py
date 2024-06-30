import time

class PriceChannelVolumeCoeff:
    
    _memoryEntryType = dict[str, float | int]

    def __init__(self, prc_deviation : int, memory_duration : int):
        '''
            prcDeviation - процент отклонения от текущей цены для построения канала
            memoryDuration - время в секундах, в течении которого будут учитываться исторические данные
        '''
        self.prc_deviation : int = prc_deviation
        self.memory_duration : int = memory_duration
        self._memory : list[PriceChannelVolumeCoeff._memoryEntryType] = []

    def _update_memory(self, to_put : _memoryEntryType) -> None:
        self._memory.append(to_put)

        # Удаляем неактуальные данные
        self._clear_memory()

    def _clear_memory(self) -> None:
        currentTimestamp: float = time.time()
        deleteUntil = currentTimestamp - self.memory_duration
        filter(
            lambda entry: entry["timestamp"] >= deleteUntil,
            self._memory
        )

    def update(self, entry : _memoryEntryType) -> float:
        self._update_memory(entry)

        upper_bound : float = entry["price"] * (100 + self.prc_deviation)
        lower_bound : float = entry["price"] * (100 - self.prc_deviation)
        channel_volume : float = 0
        total_volume : float = 0

        for mem_entry in self._memory:
            if mem_entry["price"] >= lower_bound and mem_entry["price"] <= upper_bound:
                channel_volume += mem_entry["volume"]

            total_volume += mem_entry["volume"]

        return channel_volume / total_volume