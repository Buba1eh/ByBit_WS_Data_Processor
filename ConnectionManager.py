from fastapi import WebSocket, WebSocketDisconnect
from typing import List, Tuple, Callable
from PyBitProcessor import get_bybit_reader
import asyncio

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

    async def subsribe(self, websocket: WebSocket, pairs: List[str], interval: int):
        response = {
            "type": "subscribe",
            "error": False,
            "errorMsg": ""
        }
        if websocket in [sub[0] for sub in self.subscribers]:
            response["error"] = True
            response["errorMsg"] = "You are already subscribed. Consider reconnecting"
        else:
            reader, terminator = get_bybit_reader(pairs=pairs)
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