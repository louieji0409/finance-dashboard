"""
Stock technical analysis service.

Fetches stock data via yfinance and computes common technical indicators:
SMA, EMA, RSI, MACD, Bollinger Bands, KDJ (Stochastic).
"""

import numpy as np
import pandas as pd
import yfinance as yf


def fetch_stock_data(symbol: str, period: str = "6mo", interval: str = "1d") -> pd.DataFrame:
    """Fetch OHLCV data from Yahoo Finance."""
    ticker = yf.Ticker(symbol)
    df = ticker.download(period=period, interval=interval)
    if df.empty:
        raise ValueError(f"No data found for symbol: {symbol}")
    # Flatten MultiIndex columns if present
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.reset_index()
    df = df.rename(columns={
        "Date": "date", "Datetime": "date",
        "Open": "open", "High": "high", "Low": "low",
        "Close": "close", "Volume": "volume",
    })
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    return df[["date", "open", "high", "low", "close", "volume"]].copy()


def compute_sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window, min_periods=1).mean()


def compute_ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def compute_macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    ema_fast = compute_ema(series, fast)
    ema_slow = compute_ema(series, slow)
    macd_line = ema_fast - ema_slow
    signal_line = compute_ema(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def compute_bollinger_bands(series: pd.Series, window: int = 20, num_std: float = 2.0):
    sma = compute_sma(series, window)
    std = series.rolling(window=window, min_periods=1).std()
    upper = sma + num_std * std
    lower = sma - num_std * std
    return upper, sma, lower


def compute_kdj(high: pd.Series, low: pd.Series, close: pd.Series,
                n: int = 9, m1: int = 3, m2: int = 3):
    """Compute KDJ (Stochastic) indicator."""
    lowest_low = low.rolling(window=n, min_periods=1).min()
    highest_high = high.rolling(window=n, min_periods=1).max()
    rsv = (close - lowest_low) / (highest_high - lowest_low) * 100
    rsv = rsv.fillna(50)

    k = pd.Series(np.zeros(len(close)), index=close.index)
    d = pd.Series(np.zeros(len(close)), index=close.index)
    k.iloc[0] = 50
    d.iloc[0] = 50
    for i in range(1, len(close)):
        k.iloc[i] = (m1 - 1) / m1 * k.iloc[i - 1] + 1 / m1 * rsv.iloc[i]
        d.iloc[i] = (m2 - 1) / m2 * d.iloc[i - 1] + 1 / m2 * k.iloc[i]
    j = 3 * k - 2 * d
    return k, d, j


def get_stock_analysis(symbol: str, period: str = "6mo", interval: str = "1d") -> dict:
    """
    Main entry point: fetch stock data and compute all indicators.
    Returns a dict ready for JSON serialisation.
    """
    df = fetch_stock_data(symbol, period, interval)
    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)

    # Moving averages
    df["sma5"] = compute_sma(close, 5)
    df["sma10"] = compute_sma(close, 10)
    df["sma20"] = compute_sma(close, 20)
    df["sma60"] = compute_sma(close, 60)
    df["ema12"] = compute_ema(close, 12)
    df["ema26"] = compute_ema(close, 26)

    # RSI
    df["rsi"] = compute_rsi(close)

    # MACD
    macd_line, signal_line, histogram = compute_macd(close)
    df["macd"] = macd_line
    df["macd_signal"] = signal_line
    df["macd_hist"] = histogram

    # Bollinger Bands
    upper, mid, lower = compute_bollinger_bands(close)
    df["boll_upper"] = upper
    df["boll_mid"] = mid
    df["boll_lower"] = lower

    # KDJ
    k, d, j = compute_kdj(high, low, close)
    df["k"] = k
    df["d"] = d
    df["j"] = j

    # Replace NaN / Inf with None for JSON
    df = df.replace([np.inf, -np.inf], np.nan)

    # Round numeric columns
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].round(4)

    records = df.where(df.notna(), None).to_dict(orient="records")

    # Get ticker info for display
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        stock_info = {
            "name": info.get("shortName") or info.get("longName") or symbol,
            "currency": info.get("currency", "USD"),
            "exchange": info.get("exchange", ""),
        }
    except Exception:
        stock_info = {"name": symbol, "currency": "USD", "exchange": ""}

    return {
        "symbol": symbol.upper(),
        "info": stock_info,
        "period": period,
        "interval": interval,
        "data": records,
    }
