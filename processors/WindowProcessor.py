from processors._ProcessorInterface import _ProcessorInterface
from copy import deepcopy
import time

class WindowProcessor(_ProcessorInterface):
    
    def __init__(
            self, 
            memory_duration, 
            processor,
            add_timestamp = True):

        super().__init__()
        # 3 вида памяти для расширения границ оптимизации в callbackах
        self._general_memory = []
        self._added_memory = []     # Обновляется вместе с general_memory, очищается после каждого _processor
        self._deleted_memory = []   # Обновляется после actualize, очищается после каждого _processor

        self._duration = memory_duration
        self._processor = processor
        self._add_timestamp = add_timestamp

    def push(self, memory_entry):
        if self._add_timestamp:
            memory_entry["timestamp"] = time.time()

        self._general_memory.append(deepcopy(memory_entry))
        self._added_memory.append(deepcopy(memory_entry))
    
    def proceed(self):
        self._actualize()

        result =  self._processor(self._general_memory, self._added_memory, self._deleted_memory)

        self._added_memory = []
        self._deleted_memory = []

        return result

    def set_memory_duration(self, duration):
        self._duration = duration

    def get_memory_duration(self):
        return self._duration

    def set_processor(self, processor):
        self._processor = processor

    def get_processor(self):
        return self._processor

    def _actualize(self):
        currentTimestamp = time.time()
        deleteUntil = currentTimestamp - self._duration

        leave_from = 0
        for entry in self._general_memory:
            if entry["timestamp"] < deleteUntil:
                leave_from += 1
                self._deleted_memory.append(deepcopy(entry))
            else:
                break
        
        if leave_from < len(self._general_memory):
            self._general_memory = self._general_memory[leave_from:]
        else:
            self._general_memory = []



# ----- Конфигураторы обратных вызовов (процессоров) для WindowProcessor -----
# ----------------------------------------------------------------------------
def build_channel_price_volume_coeff_callback(
        prc_deviation, 
        price_field_name = "price", 
        volume_field_name = "volume",
        start_field_name = "start"):

    disacc_memory = []

    def callback(memory, added, deleted):
        nonlocal disacc_memory

        if len(memory) == 0:
            return 0

        if len(added) != 0:
            # Снимает аккумуляцию с n-1 элементов списка added
            for i in range(len(added) - 1, 0, -1):
                try:
                    if added[i][start_field_name] == added[i-1][start_field_name]:
                        added[i][volume_field_name] = added[i][volume_field_name] - added[i-1][volume_field_name]
                except Exception as ex:
                    print(ex) 

            # Находим в memory элемент, который предшествует первому элементу
            # списка added, чтобы убрать с него аккумуляцию
            before_first_added = len(added) + 1
            if before_first_added >= len(memory):
                added[0][volume_field_name] = 0
            elif memory[-before_first_added][start_field_name] == added[0][start_field_name]:
                volume_to_metigate = memory[-before_first_added][volume_field_name]
                added[0][volume_field_name] = added[0][volume_field_name] - volume_to_metigate

        # Модифицируем дисаккумулированную память
        disacc_memory = disacc_memory[len(deleted):]
        for entry in added:
            disacc_memory.append(entry)
        

        last = disacc_memory[-1]
        upper_bound = last[price_field_name] * (1 + prc_deviation / 100)
        lower_bound = last[price_field_name] * (1 - prc_deviation / 100)
        channel_volume = 0
        total_volume = 0

        for entry in disacc_memory:
            if entry[price_field_name] >= lower_bound and entry[price_field_name] <= upper_bound:
                channel_volume += entry[volume_field_name]
            
            total_volume += entry[volume_field_name]

        try:
            return channel_volume / total_volume
        except:
            return 0

    return callback

def build_buy_sell_strength_callback():

    history = {
        "buy" : 0,
        "sell" : 0,
        "buy_volume" : 0.0,
        "sell_volume" : 0.0
    }

    def callback(_, added, deleted):
        nonlocal history

        for entries in added:
            for entry in entries["data"]:
                volume = float(entry["v"])
                if entry["S"] == "Buy":
                    history["buy"] += 1
                    history["buy_volume"] += volume
                else:
                    history["sell"] += 1
                    history["sell_volume"] += volume

        for entries in deleted:
            for entry in entries["data"]:
                volume = float(entry["v"])
                if entry["S"] == "Buy":
                    history["buy"] -= 1
                    history["buy_volume"] -= volume
                else:
                    history["sell"] -= 1
                    history["sell_volume"] -= volume

        
        return [
            (history["buy"], history["buy_volume"]), 
            (history["sell"], history["sell_volume"])
        ]

    return callback