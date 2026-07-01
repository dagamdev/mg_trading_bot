import threading
import time
import utils
import json
import functions
import websocket
import traceback
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import time
from pathlib import Path

# equal es resultado neutral

# Cola donde se guardan las señales
# signals = queue.Queue()
signals = []
otc_assets = {}
ws: websocket.WebSocketApp
open_assets = []
asset_names = {}
balance_id = 0

open_operation_ids = []
state = functions.load_state()
signal_price = 0
signal_time = 0
open_price = 0

open_trade = False
asset_id_trade = 0
trade_direction = 'PUT'

all_candles = []

file_signals = utils.get_signals_with_file('27-06-2026.txt')
# file_signals = utils.format_signals('''M1  EURGBP-OTC  18:51  PUT
#     M1  EURGBP-OTC  18:52  PUT   
#     M1  EURGBP-OTC  18:57  CALL   
#     M1  EURGBP-OTC  18:58  CALL   
#     M1  EURGBP-OTC  18:59  CALL   
#     M1  EURGBP-OTC  19:02  CALL   
#     M1  EURGBP-OTC  19:03  CALL ''')

# --- HILO 1: BOT (simulación de trading / websocket) ---
def bot():
    global ws

    ssid = 'add9d97308e9618a5e5a3fed9d33cf1u'
    session_id = ''
    user_id = ''
    # open_assets
    # Para obtener imagenes como icono del activo es con esto:
    # https://fsms.trade.astronbroker.com/storage/public/5a/cb/6fa29264d/76.png

    def on_open(ws):
        print("### Conexión Abierta ###")
        
        # 1. El primer paso suele ser enviar el SSID para autenticarse
        # Sustituye 'TU_SSID_AQUÍ' por el que encontraste en el navegador
        auth_msg = {
            "name": "authenticate",
            "request_id": utils.generate_request_id(), # Puedes usar el mismo para probar
            "local_time": utils.get_local_time(),
            "msg": {
                "ssid": ssid, # Pega aquí el código que ocultaste
                "protocol": 3,
                "session_id": "",
                "client_session_id": ""
            }
        }
        ws.send(json.dumps(auth_msg))

    def on_message(ws, message):
        global candles_count
        global all_candles
        global file_index
        global initial_time
        global otc_assets
        global asset_names
        global balance_id
        global open_trade
        global open_operation_ids
        global signal_price
        global signal_time
        global open_price
        global asset_id_trade
        global trade_direction
        
        # Aquí recibirás los JSON que viste en la pestaña 'Messages'
        data = json.loads(message)
        name = data.get('name')
        msg = data.get('msg')
    
        if not (name in ['timeSync', 'candles', 'candle-generated', 'underlying-list', 'trading-params', 'position-changed',
            'result', 'option'
        ]):
            print(f"🟢 Mensaje recibido: {data}")

        # Envia mensajes cuando se confirma la sesion
        if name == 'front': 
            session_id = data['session_id']
            print('front: ==>', {session_id})

            # Obtengo la id del usuario y otros datos
            functions.send_message(ws, 'sendMessage', {"name":"get-additional-blocks","version":"1.0"})

            ws.send(json.dumps({
                "name":"setOptions",
                "request_id":utils.generate_request_id(),
                "local_time": utils.get_local_time(),
                "msg":{"sendResults": True}
            }))

            # obtener el valance de ambas cuentas, demo y real
            # functions.send_message(ws, 'sendMessage', {"name":"internal-billing.get-balances","version":"1.0","body":{"types_ids":[1,2,3,4],"tournaments_statuses_ids":[3,2]}})

            # functions.send_message(ws, "sendMessage", {"name":"set-user-settings","version":"1.0","body":{"name":"traderoom_gl_common","version":4,"client_id":"1781820499570000","config":{"balanceId":1239074810,"theme":"light","isSoundDisabled":False,"openedLeftPanelSections":"","isPlotCandleWidthAutoChanged":False,"assetSortConfig":{"binary|":"profit_new_desc","blitz-option|":"profit_new_desc","cfd|Commodity":"volume_desc","cfd|ETF":"volume_desc","cfd|Stock":"volume_desc","digital-option|":"profit_new_desc","exchange-option|":"name_asc","fx-option|":"nextexp_asc","marginal-cfd|Commodity":"volume_desc","marginal-cfd|ETF":"volume_desc","marginal-cfd|Index":"volume_desc","marginal-cfd|Stock":"volume_desc","marginal-crypto|":"volume_desc","marginal-forex|":"volume_desc","trade-rush|":"volume_desc","|most_traded":"volume_desc"},"lastSelectedActiveCategory":"binary","customSettings":{},"isPosDashedLineVisible":True,"notAutoSelectClosestStrike":True,"isNewOptionInCurrentTab":False,"isShowClosedDealPopup":True,"isShowPendingOption":False,"isHideBalance":False,"isShowBidAskOnPlot":False,"isShowBgMap":False,"isShowDottedOptionLine":True,"isHideChangePositionNotification":False,"isShowOptionAmountOnPlot":False,"notHideAllStrike":True,"tradingLeverages":{},"favoriteEmoji":[],"portfolioWithoutInvestment":False,"alreadySettedFlags":["hide_multipliers_disabled_pro"],"lastCandles":{"binary":60,"turbo":60,"digital-option":60,"cfd":3600,"forex":10,"crypto":10,"fx-option":60,"marginal-forex":3600,"marginal-cfd":3600,"marginal-crypto":3600,"exchange-option":10,"blitz-option":60},"isShowAlertsNotification":True,"leftPanelButtonsStates":["AssetSelector&&true","Portfolio&&true","PerformanceDashboard&&true","History&&true","Alerts&&true","Chat&&true","Leaderboard&&false","Webinars&&true","Promo&&false","MarketAnalysis&&false","Tournaments&&true","FAQ&&false","Tutorials&&false","ShowMore&&true"],"leftPanelButtonsStatesVer":0,"selectedMarketAnalysisTab":"MARKET_NEWS","marginBannerWasClosed":False,"marginPlotTypeWasChanged":True,"isPortfolioHidden":True,"portfolioWasHiddenOnce":True,"portfolioSort":{},"lastSlowBrowserNotifyDate":-1,"isCashbackTooltipClosed":False,"isCashbackPromoHidden":False,"isBlitzPromoHidden":False,"prevCashbackState":"disabled","lastDepositBonusStatus":"paid","isSignalsOpened":True,"isEliteClubOpened":False,"wasLoyaltyNoticeHidden":False,"wasLoyaltyNoticeShown":False,"isCandleTimerVisible":True,"candleTimerMode":0}}})
                                
            # Peticion a la lista de activos
            # ws.send(json.dumps({
            #     "name":"sendMessage",
            #     "request_id":"13",
            #     "local_time":utils.get_local_time(),
            #     "msg":{"name":"get-currencies-list","version":"5.0","body":{}}
            # }))

            # Pide la configuracion del usuario lo que incluye el id de cuanta selecionado, los activos habiertos
            # api.send_message(ws, "sendMessage", {
            #     "name":"get-user-settings",
            #     "version":"2.0",
            #     "body":{
            #         "configs":[
            #             {"name":"traderoom_gl_welcome","version":1},
            #             {"name":"traderoom_gl_common","version":4},
            #             {"name":"traderoom_gl_grid","version":2},
            #             # {"name":"traderoom_fav_assets","version":1},
            #             {"name":"leaderboard","version":1},
            #             {"name":"marketing_data","version":1},
            #             {"name":"margin-trading-settings","version":1}
            #         ]
            #     }
            # })

            
            # Para comparar o vender en opciones binarias
            # api.send_message(ws, "sendMessage", {"name":"binary-options.open-option","version":"2.0","body":{
            #     "user_balance_id":1225028945,
            #     "active_id":76,
            #     "option_type_id":3,
            #     "direction":"call",
            #     "expired":1775501220,
            #     "refund_value":0,
            #     "price":1.0,
            #     "value":1175105,
            #     "profit_percent":89
            # }})

            # Sesubscribe al evento que detecta cambios en los comisiones
            # functions.send_message(ws,  "subscribeMessage", {"name":"top-assets-updated","version":"3.0","params":{"routingFilters":{"instrument_type":"binary-option","region_id":-1}}})

            # Detecta cambios en los activos
            # {"name":"subscribeMessage","request_id":"s_61","local_time":24387,"msg":{"name":"digital-option-instruments.underlying-list-changed","version":"3.0","params":{"routingFilters":{"user_group_id":309,"is_regulated":False}}}}

            # Peticion de la ultima vela del activo en sus diferentes temporalidades
            # api.send_message(ws, 'sendMessage', {"name":"get-first-candles","version":"1.0","body":{"active_id":2270,"split_normalization":True}})

            # Obtiene datos de cada cuenta, demo y real, se necesita el id de la cuenta a obtener los datos
            # api.send_message(ws, "sendMessage", {"name":"marginal-portfolio.get-marginal-balance","version":"1.0","body":{"user_balance_id":1225028945}})

            # Obtener comisiones y profits de los activos digitales
            # api.send_message(ws, "sendMessage", {"name":"trading-settings.get-trading-group-params","version":"2.0","body":{"instrument_type":"digital-option"}})

            def get_commisions_and_assets():
                print('Obteniendo Comisiones y Lista de Activos')
                # Obtener las comisiones en opciones binarias
                functions.send_message(ws, "sendMessage", {"name":"trading-settings.get-trading-group-params","version":"2.0","body":{"instrument_type":"turbo-option"}})

                # Obtener la lista de activos digitales, asi obtener el id del activo
                functions.send_message(ws, "sendMessage", {"name":"digital-option-instruments.get-underlying-list","version":"3.0","body":{}})

                timer = threading.Timer(60 * 60, get_commisions_and_assets)
                timer.daemon = True
                timer.start()

            get_commisions_and_assets()

            functions.send_message(ws, "sendMessage", {
                "name":"internal-billing.get-balances",
                "version":"1.0","body":{
                    "types_ids":[1,2,3,4],
                    "tournaments_statuses_ids":[3,2]
                }}
            )
           
            # Subscripcion a evento que detecta resultado de operacion en binarias
            # functions.send_message(ws, "subscribeMessage", {"name":"portfolio.position-changed","version":"3.0","params":{"routingFilters":{"user_id":183461925,"user_balance_id":1225028945,"instrument_type":"turbo-option"}}})

            # Suscribe al evento que muestra cuando se actualiza el valance
            # api.send_message(ws,
            #     'subscribeMessage', 
            #     {"name":"marginal-portfolio.balance-changed","version":"1.0"}
            # )

            # Suscribir a los cambios de grafico espesifico por su ID
            # functions.send_message(ws, 'subscribeMessage', {"name":"candle-generated","params":{"routingFilters":{"active_id":76,"size":60}}})
        
        request_id = data.get('request_id')
        if request_id == '1':
            global user_id
            user_id = data.get('msg')['user_id'] or ''
            print(f'User id: {user_id}')

        if request_id in functions.pending_requests and name != 'result':
            functions.pending_requests.pop(request_id)(data)

        if name == 'balances':
            balances = data.get('msg', [])
            balance_acount = next((b for b in balances if b['type'] == 4), None)

            if not balance_acount:
                print('Error balance no encontrado')
                return
            
            user_id = balance_acount['user_id']
            balance_id = balance_acount['id']
            print('Balance id: ', balance_id)
            functions.send_message(ws, "subscribeMessage", {"name":"portfolio.position-changed","version":"3.0","params":{"routingFilters":{"user_id":user_id,"user_balance_id":balance_id,"instrument_type":"turbo-option"}}})

        if name == 'trading-params':
            global commissions
            commissions_list = msg.get('commissions')
            # print(commissions)
            if commissions_list:
                commissions = {
                    c['active_id']: c['value']
                    for c in commissions_list
                }

        if name == 'underlying-list':
            global actual_asset

            msg = data.get('msg')
            assets = msg.get('underlying')
            # print(len(assets))
            otc_assets = {
                u['name']: {k: v for k, v in u.items() if k in ['active_id', 'name', 'image']} 
                for u in assets 
                if 'OTC' in u.get('name')
                and (not '/' in u.get('name'))
                # and commissions.get(u.get('active_id'), 100) <= 12
            }

            asset_names = {
                a['active_id']: a['name']
                for a in assets 
                if 'OTC' in a.get('name')
                and (not '/' in a.get('name'))
            }

            # print(otc_assets)
            print('Assets: ', len(otc_assets))
            
            functions.fetch_candles(ws, otc_assets['EURGBP-OTC']['active_id'], file_signals[0]['signal_time'])

        if  name == 'candles':
            candles = msg.get('candles')
            all_candles.extend(candles)

            if len(candles) == 1000 and candles[-1]['from'] < file_signals[-1]['signal_time']:
                functions.fetch_candles(ws, otc_assets['EURGBP-OTC']['active_id'], candles[-1]['to'])

            else:
                print(f'Velas obteniedas: {len(all_candles)}')
                print(f'Primera vela: {all_candles[0]}')
                print(f'Ultima vela: {all_candles[-1]}')

                # Backtesting del dia
                management_type = 'mg'

                print(f'Signals count: {len(file_signals)}')
                # print(file_signals)
                print(f'Primera signal: {file_signals[0]} {datetime.fromtimestamp(file_signals[0]['signal_time'])}')
                payout = .87
                levels = [1, 2, 3, 4, 5, 6]
                show_print = False
                incremental_amount = False

                for level in levels:
                    initial_balance = 100
                    balance = initial_balance
                    ITMs = 0
                    OTMs = 0
                    ATMs = 0
                    winStreak = 0
                    lossStreak = 0
                    maxWinStreak = 0
                    maxLossStreak = 0
                    initialAmount = 1
                    levelCount = 0
                    max_balance = balance
                    min_balance = balance

                    print('='*30)
                    print(f'Testeo con {management_type}{level} | Capital inicial ${balance} | Profit: {payout * 100}%')
                    invest = initialAmount

                    for i in range(len(all_candles) - 1):
                        c1 = all_candles[i]
                        c2 = all_candles[i+1]

                        signal = next((s for s in file_signals if s['signal_time'] == c1['to']), None)

                        # if signal:
                        #     print(signal, datetime.fromtimestamp(signal['signal_time']))

                        if not signal:
                            continue

                        direction = signal['direction']

                        if balance < invest:
                            print('\nCapital insuficiente')
                            break

                        if c1['close'] < c2['close'] if direction == 'CALL' else c1['close'] > c2['close']:
                            ITMs += 1
                            winStreak += 1
                            lossStreak = 0

                            profit = invest * payout
                            balance += profit

                            if show_print:
                                print(f'🟢 win | Invest: {invest:.2f} | Profit: {profit:.2f} | Bal: {balance:.2f} | {datetime.fromtimestamp(c1['to'])}')

                            if management_type == 'mg':
                                levelCount = 0
                            
                            elif management_type == 'interest':

                                if levelCount >= level:
                                    levelCount = 0
                                    invest = (balance * .01 if balance * .01 >= 1 else initialAmount) if incremental_amount else initialAmount

                                else:
                                    levelCount += 1
                                    invest += profit

                            if winStreak > maxWinStreak:
                                maxWinStreak = winStreak


                        if c1['close'] > c2['close'] if direction == 'CALL' else c1['close'] < c2['close']:
                            OTMs += 1
                            winStreak = 0
                            lossStreak += 1
                            balance -= invest

                            if show_print:
                                print(f'🔴 loos | Invest: {invest:.2f} | Profit: {-invest:.2f} | Bal: {balance:.2f} | {datetime.fromtimestamp(c1['to'])}')

                            if management_type == 'mg':
                                if levelCount >= level:
                                    levelCount = 0

                                else:
                                    levelCount += 1

                                invest = initialAmount * (2 ** levelCount)
                            
                            elif management_type == 'interest':
                                levelCount = 0
                                invest = (balance * .01 if balance * .01 >= 1 else initialAmount) if incremental_amount else initialAmount

                            if lossStreak > maxLossStreak:
                                maxLossStreak = lossStreak
                            


                        if c1['close'] == c2['close'] if direction == 'CALL' else c1['close'] == c2['close']:
                            ATMs += 1
                            if show_print:
                                print(f'🔵 equal  | {datetime.fromtimestamp(c1['to'])}')

                        if balance > max_balance:
                            max_balance = balance
                            # print(f'New max balance: {max_balance}')

                        if balance < min_balance:
                            min_balance = balance
                            # print(f'Nuevo balance minimo: {min_balance}')

                    # print(f'Operaciones: {len(sin)}')
                    totals = ITMs + OTMs
                    print(f'\nBalance inicial: ${initial_balance} | Balance: ${balance:.2f} | Profit: ${(balance - initial_balance):.2f}\nBalance maximo alcanzado: {max_balance:.2f} | Balance minimo alcanzado: {min_balance:.2f}\nTotals: {ITMs + OTMs + ATMs} | Wins: {ITMs} | Looses: {OTMs} | Empate {ATMs} | Win rate: {f'{(ITMs / totals * 100):.2f}' if totals else 0}%\nMaximas positivas seguidas: {maxWinStreak}\nMaximas negativas seguidas: {maxLossStreak}\n')

        if name == 'user-settings':
            configs = data.get('msg').get('configs')
            print('Configs: ', configs)

            if configs:
                active_features = next((conf for conf in configs if conf['name'] == 'traderoom_gl_grid'), None)
                print("Activos anclados: ", active_features)


        if name == 'candle-generated':
            msg = data.get('msg')
            # print(msg)
            active_id = msg['active_id']
            asset_name = asset_names.get(active_id, '')
            if not asset_name in open_assets:
                open_assets.append(asset_name)            

            candle_at = msg['at'] / 1e9
            if candle_at >= msg.get('to'):
                # print('-- Vela terminada', msg)
                print(open_trade)

                if open_trade and asset_id_trade == active_id:
                    management_type = 'interest'
                    level = 4
                    profit_percent = 100 - commissions[active_id]

                    if open_price > msg['close'] if trade_direction == 'PUT' else open_price < msg['close']:
                        state['ITMs'] += 1
                        state['winStreak'] += 1
                        state['lossStreak'] = 0
                        
                        if state['winStreak'] > state['maxWinStreak']:
                            state['maxWinStreak'] = state['winStreak']

                        if management_type == 'mg':
                            state['levelCount'] = 0
                        
                        elif management_type == 'interest':

                            if state['levelCount'] >= level:
                                state['levelCount'] = 0
                                state['invest'] = state['initialAmount']

                            else:
                                state['levelCount'] += 1
                                state['invest'] += state['invest'] * profit_percent / 100

                        # print('🟢 Operativa positiva')

                    elif open_price < msg['close'] if trade_direction == 'PUT' else open_price > msg['close']:
                        state['OTMs'] += 1
                        state['winStreak'] = 0
                        state['lossStreak'] += 1

                        if state['lossStreak'] > state['maxLossStreak']:
                            state['maxLossStreak'] = state['lossStreak']

                        # print('🔴 Operativa negativa')

                        if management_type == 'mg':
                            if state['levelCount'] >= level:
                                state['levelCount'] = 0

                            else:
                                state['levelCount'] += 1

                            state['invest'] = state['initialAmount'] * (2 ** state['levelCount'])
                        
                        elif management_type == 'interest':
                            state['levelCount'] = 0
                            state['invest'] = state['initialAmount']

                    elif open_price == msg['close'] if trade_direction == 'PUT' else open_price == msg['close']:
                        state['ATMs'] += 1

                        print('🔵 Operativa neutral')

                    print(f'Open: {open_price} | Close: {msg['close']} | {trade_direction}')

                    open_trade = False

                signal = next((s for s in signals if (s['signal_time'] == msg.get('to')) and s['asset_name'] == asset_name), None)

                # signal = utils.detect_signal(all_candles)
                # print('Signal: ', signal)
                if signal and not open_trade:
                    def open_trade_callback(data: dict):
                        global open_trade

                        msg = data.get('msg', {})
                        operation_id = msg.get('id')
                        status = data.get('status', 2000)

                        if status != 2000 and status != 0:
                            open_trade = False
                            print('No se pudo habrir la operacion: ', msg.get('message', 'unknow'))
                        elif operation_id:
                            print('Operacion habierta con id: ', operation_id)
                            open_operation_ids.append(operation_id)
                            # print(msg)

                    profit_percent = 100 - commissions[active_id]
                    functions.send_message(ws, "sendMessage", {"name":"binary-options.open-option","version":"2.0","body":{
                        "user_balance_id":balance_id,
                        "active_id":active_id,
                        "option_type_id":3,
                        "direction": signal['direction'].lower(),
                        "expired":utils.get_expiration_time(),
                        "refund_value":0,
                        "price": state['invest'],
                        "value":msg.get('close'),
                        "profit_percent":profit_percent
                    }}, callback=open_trade_callback)

                    signal_price = msg.get('close')
                    signal_time = int(time.time() * 1000)

                    open_trade = True
                    asset_id_trade = active_id

        if name == 'position-changed':
            msg = data.get('msg', {})
            external_id = msg.get('external_id')
            # print(data)

            status = msg.get('status')
            active_id = msg.get('active_id', 0)
            invest = msg.get('invest', 0)
            pnl = msg.get('pnl', 0)
            raw_info = msg['raw_event']['binary_options_option_changed1']
            direction = raw_info['direction']
            result = raw_info['result']

             # Para actualizar el valor del precio de entrada de la operacion y calcular el resultado de la operacion mas rapido sin esperar respuesta del servidor
            if status == 'open':
                open_price = msg['open_quote']
                print(f'open_quote: {open_price}')
                trade_direction = direction.upper()

            if not (external_id in open_operation_ids):
                return

            if (not active_id) or not direction:
                return

            asset_name = asset_names[active_id]

            direction_str = 'CALL ⬆️' if direction == 'call' else 'PUT ⬇️'

            
            if status == 'closed':
                open_price = msg['open_quote']
                close_price = msg['close_quote']

                delay = msg.get('open_time', 0) - signal_time
                print('Times: ', msg.get('open_time', 0), signal_time)
                print(f'\n🚀 RESULTADO DE OPERACIÓN:\n\n📊 {asset_name}  |  {direction_str}  |  {'ITM ✅' if result == 'win' else 'OTM ❌' if result == 'loose' else 'ATM 🔵'}\n💵 Invest: ${invest}  |  Profit: ${pnl:.2f}\n\nPrecio entrada: {open_price} | Precio de entrada por la señal: {signal_price}\nPrecio cierre: {close_price}\nDelay entre señal y apertura: {delay}ms\n')
                payout = msg['raw_event']['binary_options_option_changed1'].get('profit_percent', 100) - 100
                functions.save_operation(
                    asset_name=asset_name, asset_id=active_id, open_price=open_price, close_price=close_price, signal_price=signal_price,
                    open_time=msg.get('open_time', 0), signal_time=signal_time, close_time=msg.get('close_time', 0), invest=invest,
                    payout=payout, result=result, profit=pnl, direction=direction
                )

                management_type = 'interest'
                level = 4
                profit_percent = 100 - commissions[active_id]

                if result == 'win':
                    state['ITMs'] += 1
                    state['winStreak'] += 1
                    state['lossStreak'] = 0
                    
                    if state['winStreak'] > state['maxWinStreak']:
                        state['maxWinStreak'] = state['winStreak']

                    if management_type == 'mg':
                        state['levelCount'] = 0
                    
                    elif management_type == 'interest':
                        if state['levelCount'] >= level:
                            state['levelCount'] = 0
                            state['invest'] = state['initialAmount']

                        else:
                            state['levelCount'] += 1
                            state['invest'] += state['invest'] * profit_percent / 100

                    # print('🟢 Operativa positiva')

                elif result == 'loose':
                    state['OTMs'] += 1
                    state['winStreak'] = 0
                    state['lossStreak'] += 1

                    if state['lossStreak'] > state['maxLossStreak']:
                        state['maxLossStreak'] = state['lossStreak']

                    # print('🔴 Operativa negativa')

                    if management_type == 'mg':
                        if state['levelCount'] >= level:
                            state['levelCount'] = 0

                        else:
                            state['levelCount'] += 1

                        state['invest'] = state['initialAmount'] * (2 ** state['levelCount'])
                    
                    elif management_type == 'interest':
                        state['levelCount'] = 0
                        state['invest'] = state['initialAmount']

                elif result == 'equal':
                    state['ATMs'] += 1

                    print('🔵 Operativa neutral')
                
                state['balance'] += pnl

                functions.save_state(state)

    def on_error(ws, error):
        print(f"Error: {error}")
        print("Traceback:")
        traceback.print_exception(type(error), error, error.__traceback__)

    def on_close(ws, close_status_code, close_msg):
        print("### Conexión Cerrada ###")

    # Configuración del cliente
    # ws = websocket.WebSocketApp(
    #     url='wss://ws.trade.exnova.com/echo/websocket',
    #     on_open=on_open,
    #     on_message=on_message,
    #     on_error=on_error,
    #     on_close=on_close
    # )

    # ws.run_forever()

    while True:
        print("🔄 Conectando...")

        ws = websocket.WebSocketApp(
            url='wss://ws.trade.exnova.com/echo/websocket',
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close
        )

        ws.run_forever(
            ping_interval=5*60,
            ping_timeout=10
        )
        
        print(f"❌ Desconectado. Reintentando en 4s...")

        time.sleep(4)

# --- HILO 2: CONSOLA ---
def consola():
    global ws

    while True:
        text = input("Ingresa señales: ")

        if text.lower() == "exit":
            print("Cerrando entrada de señales...")
            break

        if text.lower() == 'stats':
            total_op = state['ITMs'] + state['OTMs'] + state['ATMs']
            print(f'\nBalance: ${state['balance']:.2f} | Totals: {total_op} | Wins: {state['ITMs']} | Looses: {state['OTMs']} | Empate {state['ATMs']} | Win rate: {(state['ITMs'] / (state['ITMs'] + state['OTMs']) * 100):.2f}%\nMaximas positivas seguidas: {state['maxWinStreak']}\nMaximas negativas seguidas: {state['maxLossStreak']}\n')
            continue

        in_m1 = False
        actual_text = ''
        asset_name = ''
        signal_time = 0
        direction = ''
        signals_count = 0

        # hoy = datetime.now()
        hoy_colombia = datetime.now(ZoneInfo("America/Bogota"))

        def handle_text(text: str):
            nonlocal asset_name
            nonlocal signal_time
            nonlocal direction
            nonlocal signals_count
            
            if in_m1: 
                if text in otc_assets:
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
                    print(f'{signals_count}. Guardando', asset_name, signal_time, direction)
                    signals.append({
                        'asset_name': asset_name,
                        'signal_time': signal_time,
                        'direction': direction
                    })

                    if (not asset_name in open_assets):
                        active_id = otc_assets[asset_name].get('active_id')
                        if otc_assets[asset_name].get('active_id'):
                            functions.send_message(ws, 'subscribeMessage', {"name":"candle-generated","params":{"routingFilters":{"active_id":active_id,"size":60}}})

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

        print(f"[CONSOLE] Señales guardadas: {signals_count}")

# --- ARRANQUE ---
hilo_bot = threading.Thread(target=bot, daemon=True)
hilo_bot.start()

consola()