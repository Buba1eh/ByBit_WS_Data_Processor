from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from ConnectionManager import ConnectionManager
import uvicorn


app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def root(request : Request):
    return templates.TemplateResponse (
        request=request, name="index.html"
    )

@app.websocket("/ws")
async def endpoint(websocket : WebSocket):
    await manager.connect(websocket)
    try:
        while(True):
            data = await websocket.receive_json()

            if data["type"] == "ping":
                print("Ping received: " + str(data["timestamp"]))
                response = {
                    "type": "pong",
                    "timestamp": data["timestamp"]
                }
                await websocket.send_json(response)

            if data["type"] == "subscribe":
                print("Received subscribe request at " + str(data["timestamp"]) + ":")
                print("\t", data["topics"])
                await manager.subsribe(websocket, data["topics"], data["interval"])
    except WebSocketDisconnect:
        print("Client disconnected!")
        manager.disconnect(websocket)

#if __name__ == "__main__":
#    uvicorn.run(app, host="0.0.0.0", port=8000)