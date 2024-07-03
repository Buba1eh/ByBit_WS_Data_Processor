import time
from processors._ProcessorMemory import _ProcessorMemory
from processors._ProcessorInterface import _ProcessorInterface
from copy import deepcopy

class WindowProcessor(_ProcessorInterface):
    
    def __init__(
            self, 
            memory_duration, 
            processor,
            add_timestamp = True):

        super().__init__()
        self._memory = _ProcessorMemory(memory_duration)
        self._processor = processor
        self._add_timestamp = add_timestamp

        self._pre_push = None

    def push(self, memory_entry):
        if self._add_timestamp:
            memory_entry["timestamp"] = time.time()

        if self._pre_push:
            memory_entry = self._pre_push(deepcopy(self._memory), memory_entry)

        self._memory._put(memory_entry)
    
    def proceed(self):
        self._memory._actualize()
        return self._processor(deepcopy(self._memory))

    def set_memory_duration(self, duration):
        self._memory.duration = duration

    def get_memory_duration(self):
        return self._memory.duration

    def set_processor(self, processor):
        self.processor = processor

    def get_processor(self):
        return self.processor

    def set_prepush(self, prepush):
        self._pre_push = prepush

    def get_prepush(self):
        return self._pre_push


# ----- Конфигураторы обратных вызовов (процессоров) для WindowProcessor -----
# ----------------------------------------------------------------------------
def build_channel_price_volume_coeff_callback(
        prc_deviation, 
        price_field_name = "price", 
        volume_field_name = "volume",
        start_field_name = "start"):

    def callback(memory):
        if len(memory) == 0:
            return 0

        # TODO: Возможно можно оптимизировать решение ниже с помощью
        # передачи метки времени start начала свечи. Таким образом можно будет
        # сгруппировать свечи и отменять аккумуляцию простым смещение и разницей 

        # Объёма приходят аккумулированными, а confirm не обновляется ByBit, поэтому
        # модифицируем записи в памяти вручную
        for i in range(len(memory) - 1, 0, -1):
            try:
                if memory[i][start_field_name] == memory[i-1][start_field_name]:
                    memory[i][volume_field_name] = memory[i][volume_field_name] - memory[i-1][volume_field_name]
            except Exception as ex:
                print(ex)

        # Сбрасываем объём первой записи в ноль, т.к.
        # данные могут начать приходить с начальным объёмом
        # (первая запись не обновится в цикле выше автоматически)
        memory[0][volume_field_name] = 0


        last = memory[-1]
        upper_bound = last[price_field_name] * (1 + prc_deviation / 100)
        lower_bound = last[price_field_name] * (1 - prc_deviation / 100)
        channel_volume = 0
        total_volume = 0

        for entry in memory:
            if entry[price_field_name] >= lower_bound and entry[price_field_name] <= upper_bound:
                channel_volume += entry[volume_field_name]
            
            total_volume += entry[volume_field_name]

        try:
            return channel_volume / total_volume
        except:
            return 0

    return callback

def build_buy_sell_strength_callback():

    def callback(memory):
        buy = 0
        sell = 0
        buy_volume = 0
        sell_volume = 0

        for entries in memory:
            for entry in entries["data"]:
                volume = float(entry["v"])
                if entry["S"] == "Buy":
                    buy += 1
                    buy_volume += volume
                else:
                    sell += 1
                    sell_volume += volume
        
        return [(buy, buy_volume), (sell, sell_volume)]

    return callback