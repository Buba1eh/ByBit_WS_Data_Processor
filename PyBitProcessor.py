from copy import deepcopy
from typing import List
import threading
import queue

def get_bybit_reader(pairs: List[str]):
    from pybit.unified_trading import WebSocket 

    # Т.к. reader и writer будут вызываться из разных потоков и
    # обращаться к inputQueue асинхронно, то для синхронизации
    # будет использоваться механизм блокировок
    history = {}
    inputQueue = queue.Queue()
    lock = threading.Lock()

    ws = WebSocket(
        testnet=True,
        channel_type="linear"
    )

    def terminator():
        nonlocal ws
        if ws:
            ws.exit()

    def writer(message):
        nonlocal inputQueue, lock
        with lock:
            # Убил на эту грёбань часа 4.
            # Дети, используйте языки с типизацией
            # и ссылочными механизмами
            # TODO: нужно как-то избавиться от deepcopy
            inputQueue.put(deepcopy(message))

    def reader():
        nonlocal history, inputQueue, lock

        responses = []
        with lock:
            while not inputQueue.empty():
                receivedTopic = inputQueue.get()
                inputQueue.task_done()

                msgType = receivedTopic["topic"].split('.')
                topicName = msgType[0]
                pairName = msgType[-1]
                receivedData = receivedTopic["data"]
                response = {
                    "pairName": "",
                    "topicName": "",
                    "body": {}
                }

                historyEntry = history.get(pairName, {}).get(topicName, None)
                if historyEntry is not None:
                    differentKeys = [key for key in receivedData.keys() if receivedData[key] != historyEntry[key]]
                    for key in differentKeys:
                        history[pairName][topicName][key] = receivedData[key]

                        response["pairName"] = pairName
                        response["topicName"] = topicName
                        response["body"][key] = receivedData[key]
                    responses.append(response)
                else:
                    history[pairName] = {}
                    history[pairName][topicName] = receivedData

                    response["pairName"] = pairName
                    response["topicName"] = topicName
                    response["body"] = receivedData
                    responses.append(response)

        return responses

    ws.ticker_stream(
        symbol=pairs,
        callback=writer
    )

    return reader, terminator