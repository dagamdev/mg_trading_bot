import time
import random
import requests
from typing import Deque, Literal
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

BOT_TOKEN = 'AAGpdO9ydgGOgCAA8r84QPsjGKxUkLWkFOw'

def generate_request_id():
    """
    Genera un request_id con el formato 'prefijo_sufijo'.
    Basado en el patrón observado: 1775428429_229506140
    """
    # El primer segmento parece ser un timestamp Unix de 10 dígitos
    parte_1 = int(time.time())
    
    # El segundo segmento suele ser un identificador de microsegundos 
    # o un número aleatorio para asegurar unicidad en mensajes rápidos
    parte_2 = random.randint(100000000, 999999999) 
    
    return f"{parte_1}_{parte_2}"

def get_local_time():
    now = datetime.now()
    seconds = now.hour * 3600 + now.minute * 60 + now.second
    return seconds

def get_expiration_time():
    # Obtener el tiempo actual
    hour = time.time()
    actual_date = datetime.fromtimestamp(hour)
    
    # Lógica de 30 segundos
    # Si segundos <= 30 -> +1 minuto
    # Si segundos > 30  -> +2 minutos
    minutos_a_sumar = 1 if actual_date.second <= 30 else 2
    
    # Calcular nueva fecha redondeada al minuto :00
    new_date = actual_date + timedelta(minutes=minutos_a_sumar)
    new_date = new_date.replace(second=0, microsecond=0)
    
    # Devolver como entero (Unix Timestamp de 10 dígitos)
    return int(new_date.timestamp())

def send_telegram_message(text: str):
    url = f"https://api.telegram.org/bot8169322411:{BOT_TOKEN}/sendMessage"

    payload = {
        "chat_id": "7843992668" if True else "5796800628",
        "text": text,
        "parse_mode": "HTML"
    }

    try:
        response = requests.post(url, json=payload)
        data = response.json()
        # print(data)
    except Exception as err:
        print("Error:", err)

def get_route_translations(groups=None, route="es"):
    if groups is None:
        groups = ["desktop", "billing"]

    url = "https://trade.exnova.com/api/lang/route-translations"

    response = requests.get(
        url,
        params={
            "groups[]": groups,
            "route": route
        },
        timeout=20
    )

    response.raise_for_status()

    return response.json()

def weighted_winrate(results: Deque[Literal[1, 0]] | list[int]) -> float:
    if not results:
        return 0.0

    weights = range(1, len(results) + 1)

    weighted_sum = sum(r * w for r, w in zip(results, weights))
    total_weights = sum(weights)

    return weighted_sum / total_weights

def current_streak(results: Deque[int] | list[int]):
    if not results:
        return 0

    last = results[-1]
    streak = 0

    for r in reversed(results):
        if r == last:
            streak += 1
        else:
            break

    return streak if last == 1 else -streak

def format_time (time:float):
    minute = 60

    hours = int(time / (60 * minute))
    minutes = int(time % (60 * minute) / 60)
    seconds = int(time % 60)

    return f'{str(hours).zfill(2)}:{str(minutes).zfill(2)}:{str(seconds).zfill(2)}'

def format_signals (text):
    signals = []
    in_m1 = False
    actual_text = ''
    asset_name = ''
    signal_time = 0
    direction = ''
    signals_count = 0

    # hoy = datetime.now()
    hoy_colombia = datetime.now(ZoneInfo("America/Bogota")).replace(day=27)

    def handle_text(text: str):
        nonlocal asset_name
        nonlocal signal_time
        nonlocal direction
        nonlocal signals_count
        
        if in_m1: 
            if '-OTC' in text and not asset_name:
                asset_name = text

            if len(text) == 5 and ':' in text:
                h, m = map(int, text.split(":"))
                dt_colombia = datetime(
                    hoy_colombia.year,
                    hoy_colombia.month,
                    hoy_colombia.day,
                    h,
                    m,
                    tzinfo=ZoneInfo("America/Bogota")
                )
                timestamp = dt_colombia.timestamp()

                # Convertir a milisegundos
                signal_time = int(timestamp)

            if text == 'PUT' or text == 'CALL':
                direction = text
                signals_count += 1
                # print(f'{signals_count}. Guardando', asset_name, signal_time, direction)
                signals.append({
                    'asset_name': asset_name,
                    'signal_time': signal_time,
                    'direction': direction
                })

    for i, c in enumerate(text):
        if c.isspace():
            if actual_text:
                # print(actual_text)

                if actual_text == 'M1':
                    in_m1 = True
                elif len(actual_text) == 2 and actual_text.startswith('M'):
                    in_m1 = False

                handle_text(actual_text)

            actual_text = ''
        else:
            actual_text += c

            if len(text) == i + 1:
                # print(f'Ultimo: {actual_text}')
                handle_text(actual_text)

    return signals

def get_signals_with_file (file_name):
    with open(file_name, "r", encoding="utf-8") as f:
        content = f.read()

    return format_signals(content)

# print(get_signals_with_file('27-06-2026.txt'))
# signals = format_signals('''
#     M1  EURGBP-OTC  23:27  PUT   
#     M1  EURGBP-OTC  23:28  CALL   
#     M1  EURGBP-OTC  23:29  CALL
# ''')
# print(signals)
