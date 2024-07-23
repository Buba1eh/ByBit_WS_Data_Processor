from copy import deepcopy
from processors.WindowProcessor import WindowProcessor, build_channel_price_volume_coeff_callback, build_buy_sell_strength_callback
import threading
import queue
import time

def get_bybit_reader(pairs: list[str]):
    from pybit.unified_trading import WebSocket 

    # Т.к. reader и writer будут вызываться из разных потоков и
    # обращаться к inputQueue асинхронно, то для синхронизации
    # будет использоваться механизм блокировок
    history = {}
    inputQueue = queue.Queue()
    lock = threading.Lock()

    wpCPVC = {}
    wpBSS = {}
    for pair in pairs:
        wpCPVC[pair] = WindowProcessor(
            memory_duration=30,
            processor=build_channel_price_volume_coeff_callback(prc_deviation=0.1),
            add_timestamp=False
        )
        wpBSS[pair] = WindowProcessor(
            memory_duration=30,
            processor=build_buy_sell_strength_callback(),
            add_timestamp=False
        )

    ws = WebSocket(
        testnet=False,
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
        nonlocal inputQueue, lock, wpCPVC, wpBSS, history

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

                # Запись в истории
                historyEntry = history.get(pairName, {}).get(topicName, None)

                if topicName == "tickers":
                    pass
                elif topicName == "kline":
                    startTime = time.time()

                    #TODO: не лучше ли сразу передавать весь массив с изменениями свечи,
                    # а не только последний элемент
                    wpCPVC[pairName].push({
                        "price": float(receivedData[-1]["close"]),
                        "volume": float(receivedData[-1]["volume"]),
                        "start": float(receivedData[-1]["start"]),
                        "timestamp": int(receivedTopic["ts"]) / 1000
                    })

                    volCoeff = wpCPVC[pairName].proceed()
                    klinePrice = receivedData[-1]["close"]

                    response["pairName"] = pairName
                    response["topicName"] = topicName

                    if historyEntry != None:
                        if volCoeff != historyEntry["Volume_Coeff"]:
                            response["body"]["Volume_Coeff"] = volCoeff
                            history[pairName][topicName]["Volume_Coeff"] = volCoeff
                        if klinePrice != historyEntry["Price"]:
                            response["body"]["Price"] = klinePrice
                            history[pairName][topicName]["Price"] = klinePrice
                    else:
                        if not history.get(pairName, {}):
                            history[pairName] = {}
                        history[pairName][topicName] = {
                            "Price": klinePrice,
                            "Volume_Coeff": volCoeff
                        }

                        response["body"]["Price"] = klinePrice
                        response["body"]["Volume_Coeff"] = volCoeff

                    if response["body"]:
                        responses.append(response)
                    
                    print(f"{pairName} kline: {time.time() - startTime}")

                elif topicName == "publicTrade":
                    startTime = time.time()

                    wpBSS[pairName].push({
                        "data": receivedData,
                        "timestamp": int(receivedTopic["ts"]) / 1000
                    })

                    (buy, buy_volume), (sell, sell_volume) = wpBSS[pairName].proceed()

                    response["pairName"] = pairName
                    response["topicName"] = topicName

                    if historyEntry != None:
                        if buy != historyEntry["Buy"]:
                            response["body"]["Buy"] = buy
                            response["body"]["Buy_Volume"] = buy_volume
                            response["body"]["Buy_Ratio"] = buy / (buy + sell)
                            response["body"]["Buy_Volume_Ratio"] = buy_volume / (buy_volume + sell_volume)
                            history[pairName][topicName]["Buy"] = buy
                        if sell != historyEntry["Sell"]:
                            response["body"]["Sell"] = sell
                            response["body"]["Sell_Volume"] = sell_volume
                            response["body"]["Buy_Ratio"] = buy / (buy + sell)
                            response["body"]["Buy_Volume_Ratio"] = buy_volume / (buy_volume + sell_volume)
                            history[pairName][topicName]["Sell"] = sell
                    else:
                        if not history.get(pairName, {}):
                            history[pairName] = {}
                        history[pairName][topicName] = {
                            "Buy": buy,
                            "Sell": sell
                        }

                        response["body"]["Buy"] = buy
                        response["body"]["Sell"] = sell
                        response["body"]["Buy_Volume"] = buy_volume
                        response["body"]["Sell_Volume"] = sell_volume
                        response["body"]["Buy_Ratio"] = buy / (buy + sell)
                        response["body"]["Buy_Volume_Ratio"] = buy_volume / (buy_volume + sell_volume)

                    if response["body"]:
                        responses.append(response)

                    print(f"{pairName} publicTrade: {time.time() - startTime}")

        return responses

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