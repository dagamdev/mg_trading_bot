import csv

with open("operations.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    historial = list(reader)

# print(historial)
levels = [2, 3, 4, 5]
type = 'interest'

for level in levels:
    balance = 100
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

    print(f'{'MG' if type == 'mg' else 'INT'}{level} | balance inicial: ${balance}')
    invest = initialAmount

    for h in historial:
        result = h['result']
        payout = int(h['payout'])
        direction = h['direction']
        signal_price = float(h['signal_price'])
        close_price = float(h['close_price'])

        if balance < invest:
            print('\nCapital insuficiente')
            break

        if result == 'win':
            ITMs += 1
            winStreak += 1
            lossStreak = 0

            profit = invest * (payout / 100)
            balance += profit

            # print(f'🟢 win | Invest: {invest:.3f} | Profit: {profit:.3f}')

            if type == 'mg':
                levelCount = 0
            
            elif type == 'interest':

                if levelCount >= level:
                    levelCount = 0
                    invest = initialAmount

                else:
                    levelCount += 1
                    invest += profit

            if winStreak > maxWinStreak:
                maxWinStreak = winStreak

        
        if result == 'loose':
            OTMs += 1
            winStreak = 0
            lossStreak += 1

            if lossStreak > maxLossStreak:
                maxLossStreak = lossStreak

            # print(f'🔴 loos | Invest: ${invest:.3f} | Profit: ${-invest:.3f}')
            
            if type == 'mg':
                if levelCount >= level:
                    levelCount = 0

                else:
                    levelCount += 1

                invest = initialAmount * (2 ** levelCount)
            
            elif type == 'interest':
                levelCount = 0
                invest = initialAmount

            balance -= invest

        if result == 'equal':
            ATMs += 1
            # print('🔵 equal')

        if balance > max_balance:
            max_balance = balance

        if balance < min_balance:
            min_balance = balance

    # print(f'Operaciones: {len(historial)}')
    print(f'\nBalance: ${balance:.2f} | Balance maximo alcanzado: {max_balance:.2f} | Balance minimo alcanzado: {min_balance:.2f}\nTotals: {ITMs + OTMs + ATMs} | Wins: {ITMs} | Looses: {OTMs} | Empate {ATMs} | Win rate: {(ITMs / (ITMs + OTMs) * 100):.2f}%\nMaximas positivas seguidas: {maxWinStreak}\nMaximas negativas seguidas: {maxLossStreak}')
    print('='*30 + '\n')