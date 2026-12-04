import zmq
import json
from PSBoard import *

ps = PSBoard()

def handle_request(request):
    cmd = request.get("command")  
    args = request.get("args", {})
    print(cmd,args)
    
    if cmd == "get_status":
        ret = ps.get_status()
        return {"status": "ok", "val": ret}
    if cmd == "open":
        ps.open()
        return {"status": "ok"}
    elif cmd == "close":
        ps.close()
        return {"status": "ok"}
    elif cmd == "ru_on_off":
        on_off = args.get("on_off")
        vtype = args.get("vtype")
        RU = args.get("RU")
        ps.ru_on_off(on_off,vtype,RU)
        return {"status": "ok"}
    else:
        return {"status": "error", "message": f"Unknown command {cmd}"}

context = zmq.Context()
socket = context.socket(zmq.REP)
socket.bind("tcp://0.0.0.0:5555")  # Listen on all interfaces

print("PSBoard server listening on port 5555")

while True:
    message = socket.recv_string()
    try:
        request = json.loads(message)
        response = handle_request(request)
    except Exception as e:
        response = {"status": "error", "message": str(e)}

    socket.send_string(json.dumps(response))
