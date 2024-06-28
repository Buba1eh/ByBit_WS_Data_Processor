import asyncio
from fastapi import WebSocket, WebSocketDisconnect
from typing import List, Tuple, Callable

class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []
        self.subscribers: List[
            Tuple[
                WebSocket,
                Callable[
                    [], 
                    None
                ]
            ]
        ] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        index = self.active_connections.index(websocket)
        self.active_connections.pop(index)
        index, terminator = [(i, tup[1]) for i, tup in enumerate(self.subscribers) if tup[0] == websocket][0]
        terminator()
        self.subscribers.pop(index)

    async def subsribe(self, websocket: WebSocket, topics: List[str], interval: int):
        response = {
            "type": "subscribe",
            "error": False,
            "errorMsg": ""
        }
        if websocket in self.subscribers:
            response["error"] = True
            response["errorMsg"] = "You are already subscribed. Consider reconnecting"
        else:
            reader, terminator = get_bybit_reader(topics=topics)
            asyncio.create_task(
                self.send_periodic_message(
                    websocket, 
                    reader,
                    interval
                )
            )
            self.subscribers.append((websocket, terminator))
        await websocket.send_json(response)

    async def send_periodic_message(self, websocket: WebSocket, callback, interval: int):
        while True:
            try:
                response = {
                    "type": "update",
                    "data": callback()
                }
                await asyncio.sleep(interval)
                await websocket.send_json(response)
            except WebSocketDisconnect:
                self.disconnect(websocket)
                break
            except Exception as ex:
                print(ex)
                break

def get_bybit_reader(topics: List[str]):
    # TODO: ввести историю именений. Отправлять update только 
    # когда изменились интересующие поля, а не пришёл новый снапшот
    from pybit.unified_trading import WebSocket 

    lastTopic = ""
    lastTopicBody = {}

    ws = WebSocket(
        testnet=True,
        channel_type="linear"
    )

    def terminator():
        nonlocal ws
        if ws:
            ws.exit()

    def writer(message):
        nonlocal lastTopic, lastTopicBody
        lastTopic = message["topic"].split(".")[1]
        lastTopicBody = message["data"]

    def reader():
        nonlocal lastTopic, lastTopicBody

        if not lastTopic:
            return {}

        response = {
            "topic": lastTopic,
            "body": ""
        }
        response["body"] += "<div>Index Price: " + lastTopicBody["indexPrice"] + "</div>"
        response["body"] += "<div>% Change 24H: " + lastTopicBody["price24hPcnt"] + "</div>"
        response["body"] += "<div>Open Interest: " + lastTopicBody["openInterest"] + "</div>"

        lastTopic = ""
        lastTopicBody = {}

        return response

    ws.ticker_stream(
        symbol=topics,
        callback=writer
    )

    return reader, terminator