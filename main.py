import requests
import pandas as pd
from ta.trend import SMAIndicator, MACD
from ta.momentum import RSIIndicator, StochasticOscillator, ROCIndicator
from ta.volatility import AverageTrueRange
from ta.volume import OnBalanceVolumeIndicator
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import datetime

# --- TELEGRAM ---
TOKEN = "8297100061:AAGD4vFVN4_rg07otpUc8uSN4cqKgsVWzwo"
CHAT_ID = "2001196743"

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.get(url, params={"chat_id": CHAT_ID, "text": message})

# --- SYMBOLS TO ANALYZE ---
symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]

# --- FETCH DATA FROM BINANCE ---
def get_binance_data(symbol, interval="15m", limit=1000):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    response = requests.get(url)
    data = response.json()
    df = pd.DataFrame(data, columns=[
        'timestamp', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_asset_volume', 'number_of_trades',
        'taker_buy_base_vol', 'taker_buy_quote_vol', 'ignore'
    ])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    df = df[['open', 'high', 'low', 'close', 'volume']].astype(float)
    return df

# --- ANALYZE SYMBOL ---
def analyze_symbol(symbol):
    df = get_binance_data(symbol)

    df['rsi'] = RSIIndicator(df['close'], window=14).rsi()
    df['sma_14'] = SMAIndicator(df['close'], window=14).sma_indicator()
    df['sma_50'] = SMAIndicator(df['close'], window=50).sma_indicator()
    df['macd'] = MACD(df['close']).macd_diff()
    df['stoch_k'] = StochasticOscillator(df['high'], df['low'], df['close']).stoch()
    df['atr'] = AverageTrueRange(df['high'], df['low'], df['close']).average_true_range()
    df['obv'] = OnBalanceVolumeIndicator(df['close'], df['volume']).on_balance_volume()
    df['roc'] = ROCIndicator(df['close']).roc()

    df['future_close'] = df['close'].shift(-1)
    df['target'] = (df['future_close'] > df['close']).astype(int)
    df.dropna(inplace=True)

    features = ['rsi', 'sma_14', 'sma_50', 'macd', 'stoch_k', 'atr', 'obv', 'roc']
    X = df[features]
    y = df['target']

    X_train, X_test, y_train, y_test = train_test_split(X, y, shuffle=False, test_size=0.2)
    model = RandomForestClassifier()
    model.fit(X_train, y_train)

    last = X.iloc[-1]
    rsi_val = last['rsi']
    macd_val = last['macd']

    if 45 < rsi_val < 55 and abs(macd_val) < 0.2:
        return None

    proba = model.predict_proba(last.to_frame().T)[0]
    confidence = round(proba[1] * 100, 2)

    if confidence < 70:
        return None

    prediction = int(proba[1] > 0.5)
    signal = "KUP" if prediction == 1 else "SPRZEDAJ"

    entry
