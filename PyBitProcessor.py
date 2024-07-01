from copy import deepcopy
from processors.WindowProcessor import WindowProcessor, build_channel_price_volume_coeff_callback, build_buy_sell_strength_callback
import threading
import queue

def get_bybit_reader(pairs: list[str]):
    from pybit.unified_trading import WebSocket 

    # Т.к. reader и writer будут вызываться из разных потоков и
    # обращаться к inputQueue асинхронно, то для синхронизации
    # будет использоваться механизм блокировок
    history = {}
    inputQueue = queue.Queue()
    lock = threading.Lock()

    callbackCPVC = build_channel_price_volume_coeff_callback(
        prc_deviation=0.05
    )
    callbackBSS = build_buy_sell_strength_callback()

    wpCPVC = {}
    wpBSS = {}
    for pair in pairs:
        wpCPVC[pair] = WindowProcessor(
            memory_duration=120,
            processor=callbackCPVC,
            add_timestamp=False
        )
        wpBSS[pair] = WindowProcessor(
            memory_duration=120,
            processor=callbackBSS,
            add_timestamp=False
        )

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
        nonlocal inputQueue, lock, wpCPVC, wpBSS

        print(inputQueue.qsize())
        responses = []

        with lock:
            while not inputQueue.empty():
                receivedTopic = inputQueue.get()
                inputQueue.task_done()

                # Тема, пара и данные сообщения
                msgType = receivedTopic["topic"].split('.')
                topicName = msgType[0]
                pairName = msgType[-1]
                receivedData = receivedTopic["data"]

                # Шаблон ответа
                response = {
                    "pairName": "",
                    "topicName": "",
                    "body": {}
                }

                if topicName == "tickers":
                    pass
                elif topicName == "kline":

                    #TODO: не лучше ли сразу передавать весь массив с изменениями свечи,
                    # а не только последний элемент
                    wpCPVC[pairName].push({
                        "price": float(receivedData[-1]["close"]),
                        "volume": float(receivedData[-1]["volume"]),
                        "timestamp": int(receivedTopic["ts"]) / 1000
                    })

                    volCoeff = wpCPVC[pairName].proceed()
                    klinePrice = receivedData[-1]["close"]

                    response["pairName"] = pairName
                    response["topicName"] = topicName
                    response["body"]["Price"] = klinePrice
                    response["body"]["Volume_Coeff"] = volCoeff

                    responses.append(response)

                elif topicName == "publicTrade":

                    wpBSS[pairName].push({
                        "data": receivedData,
                        "timestamp": int(receivedTopic["ts"]) / 1000
                    })

                    (buy, buy_volume), (sell, sell_volume) = wpBSS[pairName].proceed()

                    response["pairName"] = pairName
                    response["topicName"] = topicName
                    response["body"]["Buy"] = buy
                    response["body"]["Sell"] = sell
                    response["body"]["Buy_Volume"] = buy_volume
                    response["body"]["Sell_Volume"] = sell_volume
                    response["body"]["Buy_Ratio"] = buy / (buy + sell)
                    response["body"]["Buy_Volume_Ratio"] = buy_volume / (buy_volume + sell_volume)

                    responses.append(response)

        return responses
    #def reader():
    #    nonlocal history, inputQueue, lock

    #    responses = []
    #    with lock:
    #        while not inputQueue.empty():
    #            receivedTopic = inputQueue.get()
    #            inputQueue.task_done()

    #            msgType = receivedTopic["topic"].split('.')
    #            topicName = msgType[0]
    #            pairName = msgType[-1]
    #            receivedData = receivedTopic["data"]
    #            response = {
    #                "pairName": "",
    #                "topicName": "",
    #                "body": {}
    #            }

    #            historyEntry = history.get(pairName, {}).get(topicName, None)
    #            if historyEntry is not None:
    #                differentKeys = [key for key in receivedData.keys() if receivedData[key] != historyEntry[key]]
    #                for key in differentKeys:
    #                    history[pairName][topicName][key] = receivedData[key]

    #                    response["pairName"] = pairName
    #                    response["topicName"] = topicName
    #                    response["body"][key] = receivedData[key]
    #                responses.append(response)
    #            else:
    #                history[pairName] = {}
    #                history[pairName][topicName] = receivedData

    #                response["pairName"] = pairName
    #                response["topicName"] = topicName
    #                response["body"] = receivedData
    #                responses.append(response)

    #    return responses

    #ws.ticker_stream(
    #    symbol=pairs,
    #    callback=writer
    #)

    ws.kline_stream(
        interval=1,
        symbol=pairs,
        callback=writer
    )
    ws.trade_stream(
        symbol=pairs,
        callback=writer
    )

    return reader, terminator