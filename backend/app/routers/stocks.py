"""
API router for stock technical analysis.
"""

from fastapi import APIRouter, HTTPException, Query

from app.services.stock_analysis import get_stock_analysis

router = APIRouter()


@router.get("/analyze")
def analyze_stock(
    symbol: str = Query(..., description="Stock ticker symbol, e.g. AAPL"),
    period: str = Query("6mo", description="Data period: 1mo, 3mo, 6mo, 1y, 2y, 5y, max"),
    interval: str = Query("1d", description="Data interval: 1m, 5m, 15m, 1h, 1d, 1wk, 1mo"),
):
    """
    Fetch stock price data and compute technical indicators.
    Returns OHLCV data with SMA, EMA, RSI, MACD, Bollinger Bands, and KDJ.
    """
    try:
        result = get_stock_analysis(symbol, period, interval)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch stock data: {e}")
