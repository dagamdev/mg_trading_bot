import json
import utils
from time import time
from typing import Callable

request_id = 1
Callback = Callable[[dict], None]
pending_requests: dict[str, Callback] = {}

def send_message (ws, event_name, msg_body, callback: Callback | None=None):
  global request_id
  global pending_requests

  try: 
    if isinstance(msg_body, dict):
      json_data = json.dumps({
        "name": event_name,
        "request_id": str(request_id),
        "local_time": utils.get_local_time(),
        "msg": msg_body
      })
      
      ws.send(json_data)
    else: 
       ws.send(msg_body)

    if callback:
        pending_requests[str(request_id)] = callback

    request_id += 1
    # print(f"🔵 {json_data}")
  except Exception as e:
    print(f"❌ Error al enviar mensaje: {e}")

def fetch_candles(ws, active_id, from_time):
    send_message(ws, "sendMessage", {"name":"get-candles","version":"2.0","body":{
        "active_id":active_id,
        "size":60,
        # "from_id":580100,
        # "to_id":580145,
        "from": from_time,
        # "to": int(time.time()),
        "count": 1000,
        "split_normalization":True,
        "only_closed":True
    }})

def fetch_last_candles(ws, active_id):
    send_message(ws, "sendMessage", {"name":"get-candles","version":"2.0","body":{
        "active_id":active_id,
        "size":60,
        # "from_id":580100,
        # "to_id":580145,
        # "from": from_time,
        "to": int(time()),
        "count": 40,
        "split_normalization":True,
        "only_closed":True
    }})

from pathlib import Path
FILE_STATE = 'state.json'

def load_state():
    if not Path(FILE_STATE).exists():
        return {}

    with open(FILE_STATE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_state(new_state):
    with open(FILE_STATE, "w", encoding="utf-8") as f:
        json.dump(new_state, f, indent=2, ensure_ascii=False)


import csv
from datetime import datetime

ARCHIVO = "operations-28-06-2026.csv"

if not Path(ARCHIVO).exists():
    with open(ARCHIVO, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "asset_name",
            "asset_id",
            "invest",
            "direction",
            "payout",
            "result",
            "profit",
            "open_price",
            "close_price",
            "signal_price",
            "open_time",
            "signal_time",
            "close_time",
        ])

def save_operation(
    asset_name,
    asset_id,
    invest,
    direction,
    payout,
    result,
    profit,
    open_price,
    close_price,
    signal_price,
    open_time,
    signal_time,
    close_time
):
    with open(ARCHIVO, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        writer.writerow([
            asset_name,
            asset_id,
            invest,
            direction,
            payout,
            result,
            profit,
            open_price,
            close_price,
            signal_price,
            open_time,
            signal_time,
            close_time
        ])
