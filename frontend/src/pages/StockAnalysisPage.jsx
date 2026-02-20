import { useState, useEffect, useRef, useCallback } from 'react'
import { createChart, CrosshairMode } from 'lightweight-charts'
import { getStockAnalysis } from '../services/api'

const PERIODS = [
  { value: '1mo', label: '1个月' },
  { value: '3mo', label: '3个月' },
  { value: '6mo', label: '6个月' },
  { value: '1y', label: '1年' },
  { value: '2y', label: '2年' },
  { value: '5y', label: '5年' },
]

const INDICATOR_GROUPS = {
  ma: { label: '均线 MA', keys: ['sma5', 'sma10', 'sma20', 'sma60'] },
  boll: { label: '布林带 BOLL', keys: ['boll_upper', 'boll_mid', 'boll_lower'] },
}

const SUB_INDICATORS = [
  { value: 'volume', label: '成交量' },
  { value: 'macd', label: 'MACD' },
  { value: 'rsi', label: 'RSI' },
  { value: 'kdj', label: 'KDJ' },
]

const MA_COLORS = {
  sma5: '#e74c3c',
  sma10: '#f39c12',
  sma20: '#3498db',
  sma60: '#9b59b6',
}

export default function StockAnalysisPage() {
  const [symbol, setSymbol] = useState('AAPL')
  const [inputSymbol, setInputSymbol] = useState('AAPL')
  const [period, setPeriod] = useState('6mo')
  const [data, setData] = useState(null)
  const [stockInfo, setStockInfo] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [overlayIndicator, setOverlayIndicator] = useState('ma')
  const [subIndicator, setSubIndicator] = useState('volume')
  const [crosshairData, setCrosshairData] = useState(null)

  const mainChartRef = useRef(null)
  const subChartRef = useRef(null)
  const mainChartInstance = useRef(null)
  const subChartInstance = useRef(null)

  const fetchData = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const result = await getStockAnalysis(symbol, period)
      setData(result.data)
      setStockInfo(result.info)
    } catch (e) {
      setError(e.message || '获取数据失败')
      setData(null)
    } finally {
      setLoading(false)
    }
  }, [symbol, period])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  // Main chart: candlestick + overlays
  useEffect(() => {
    if (!data || !mainChartRef.current) return

    // Clean up previous chart
    if (mainChartInstance.current) {
      mainChartInstance.current.remove()
      mainChartInstance.current = null
    }

    const chart = createChart(mainChartRef.current, {
      width: mainChartRef.current.clientWidth,
      height: 420,
      layout: { background: { color: '#1e1e2e' }, textColor: '#cdd6f4' },
      grid: {
        vertLines: { color: '#313244' },
        horzLines: { color: '#313244' },
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: '#45475a' },
      timeScale: { borderColor: '#45475a', timeVisible: false },
    })
    mainChartInstance.current = chart

    // Candlestick series
    const candleSeries = chart.addCandlestickSeries({
      upColor: '#ef4444',
      downColor: '#22c55e',
      borderUpColor: '#ef4444',
      borderDownColor: '#22c55e',
      wickUpColor: '#ef4444',
      wickDownColor: '#22c55e',
    })
    candleSeries.setData(
      data.map((d) => ({
        time: d.date,
        open: d.open,
        high: d.high,
        low: d.low,
        close: d.close,
      }))
    )

    // Overlay indicators
    if (overlayIndicator === 'ma') {
      Object.entries(MA_COLORS).forEach(([key, color]) => {
        const lineSeries = chart.addLineSeries({
          color,
          lineWidth: 1,
          priceLineVisible: false,
          lastValueVisible: false,
        })
        lineSeries.setData(
          data
            .filter((d) => d[key] != null)
            .map((d) => ({ time: d.date, value: d[key] }))
        )
      })
    } else if (overlayIndicator === 'boll') {
      const bollColors = {
        boll_upper: '#e74c3c',
        boll_mid: '#f39c12',
        boll_lower: '#3498db',
      }
      Object.entries(bollColors).forEach(([key, color]) => {
        const lineSeries = chart.addLineSeries({
          color,
          lineWidth: 1,
          priceLineVisible: false,
          lastValueVisible: false,
        })
        lineSeries.setData(
          data
            .filter((d) => d[key] != null)
            .map((d) => ({ time: d.date, value: d[key] }))
        )
      })
    }

    // Crosshair move handler
    chart.subscribeCrosshairMove((param) => {
      if (!param.time) {
        setCrosshairData(null)
        return
      }
      const item = data.find((d) => d.date === param.time)
      if (item) setCrosshairData(item)
    })

    // Responsive resize
    const handleResize = () => {
      if (mainChartRef.current) {
        chart.applyOptions({ width: mainChartRef.current.clientWidth })
      }
    }
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      chart.remove()
      mainChartInstance.current = null
    }
  }, [data, overlayIndicator])

  // Sub chart: volume / macd / rsi / kdj
  useEffect(() => {
    if (!data || !subChartRef.current) return

    if (subChartInstance.current) {
      subChartInstance.current.remove()
      subChartInstance.current = null
    }

    const chart = createChart(subChartRef.current, {
      width: subChartRef.current.clientWidth,
      height: 180,
      layout: { background: { color: '#1e1e2e' }, textColor: '#cdd6f4' },
      grid: {
        vertLines: { color: '#313244' },
        horzLines: { color: '#313244' },
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: '#45475a' },
      timeScale: { borderColor: '#45475a', timeVisible: false },
    })
    subChartInstance.current = chart

    if (subIndicator === 'volume') {
      const volumeSeries = chart.addHistogramSeries({
        priceFormat: { type: 'volume' },
        priceLineVisible: false,
        lastValueVisible: false,
      })
      volumeSeries.setData(
        data.map((d) => ({
          time: d.date,
          value: d.volume,
          color: d.close >= d.open ? 'rgba(239,68,68,0.5)' : 'rgba(34,197,94,0.5)',
        }))
      )
    } else if (subIndicator === 'macd') {
      const macdLine = chart.addLineSeries({
        color: '#3498db',
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
      })
      macdLine.setData(
        data.filter((d) => d.macd != null).map((d) => ({ time: d.date, value: d.macd }))
      )
      const signalLine = chart.addLineSeries({
        color: '#e74c3c',
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
      })
      signalLine.setData(
        data
          .filter((d) => d.macd_signal != null)
          .map((d) => ({ time: d.date, value: d.macd_signal }))
      )
      const histSeries = chart.addHistogramSeries({
        priceLineVisible: false,
        lastValueVisible: false,
      })
      histSeries.setData(
        data
          .filter((d) => d.macd_hist != null)
          .map((d) => ({
            time: d.date,
            value: d.macd_hist,
            color: d.macd_hist >= 0 ? 'rgba(239,68,68,0.6)' : 'rgba(34,197,94,0.6)',
          }))
      )
    } else if (subIndicator === 'rsi') {
      const rsiLine = chart.addLineSeries({
        color: '#f39c12',
        lineWidth: 1.5,
        priceLineVisible: false,
        lastValueVisible: false,
      })
      rsiLine.setData(
        data.filter((d) => d.rsi != null).map((d) => ({ time: d.date, value: d.rsi }))
      )
      // Overbought / Oversold lines
      const overbought = chart.addLineSeries({
        color: 'rgba(231,76,60,0.4)',
        lineWidth: 1,
        lineStyle: 2,
        priceLineVisible: false,
        lastValueVisible: false,
      })
      overbought.setData(data.map((d) => ({ time: d.date, value: 70 })))
      const oversold = chart.addLineSeries({
        color: 'rgba(46,204,113,0.4)',
        lineWidth: 1,
        lineStyle: 2,
        priceLineVisible: false,
        lastValueVisible: false,
      })
      oversold.setData(data.map((d) => ({ time: d.date, value: 30 })))
    } else if (subIndicator === 'kdj') {
      const kLine = chart.addLineSeries({
        color: '#3498db',
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
      })
      kLine.setData(
        data.filter((d) => d.k != null).map((d) => ({ time: d.date, value: d.k }))
      )
      const dLine = chart.addLineSeries({
        color: '#e74c3c',
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
      })
      dLine.setData(
        data.filter((d) => d.d != null).map((d) => ({ time: d.date, value: d.d }))
      )
      const jLine = chart.addLineSeries({
        color: '#9b59b6',
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
      })
      jLine.setData(
        data.filter((d) => d.j != null).map((d) => ({ time: d.date, value: d.j }))
      )
    }

    const handleResize = () => {
      if (subChartRef.current) {
        chart.applyOptions({ width: subChartRef.current.clientWidth })
      }
    }
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      chart.remove()
      subChartInstance.current = null
    }
  }, [data, subIndicator])

  // Sync time scales between main and sub chart
  useEffect(() => {
    const main = mainChartInstance.current
    const sub = subChartInstance.current
    if (!main || !sub) return

    const mainTimeScale = main.timeScale()
    const subTimeScale = sub.timeScale()

    let syncing = false
    const syncFromMain = (range) => {
      if (syncing) return
      syncing = true
      if (range) subTimeScale.setVisibleLogicalRange(range)
      syncing = false
    }
    const syncFromSub = (range) => {
      if (syncing) return
      syncing = true
      if (range) mainTimeScale.setVisibleLogicalRange(range)
      syncing = false
    }

    mainTimeScale.subscribeVisibleLogicalRangeChange(syncFromMain)
    subTimeScale.subscribeVisibleLogicalRangeChange(syncFromSub)

    return () => {
      mainTimeScale.unsubscribeVisibleLogicalRangeChange(syncFromMain)
      subTimeScale.unsubscribeVisibleLogicalRangeChange(syncFromSub)
    }
  }, [data, overlayIndicator, subIndicator])

  const handleSearch = (e) => {
    e.preventDefault()
    if (inputSymbol.trim()) {
      setSymbol(inputSymbol.trim().toUpperCase())
    }
  }

  const latestData = data && data.length > 0 ? data[data.length - 1] : null
  const prevData = data && data.length > 1 ? data[data.length - 2] : null
  const displayData = crosshairData || latestData
  const priceChange =
    displayData && prevData
      ? crosshairData
        ? null // Don't show change for crosshair
        : displayData.close - prevData.close
      : null
  const priceChangePercent =
    priceChange != null && prevData ? (priceChange / prevData.close) * 100 : null

  return (
    <div className="stock-analysis">
      {/* Search Bar */}
      <div className="card stock-search-card">
        <form onSubmit={handleSearch} className="stock-search-form">
          <div className="stock-search-input-group">
            <input
              type="text"
              value={inputSymbol}
              onChange={(e) => setInputSymbol(e.target.value.toUpperCase())}
              placeholder="输入股票代码，如 AAPL, TSLA, MSFT"
              className="stock-search-input"
            />
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? '加载中...' : '查询'}
            </button>
          </div>
          <div className="period-buttons">
            {PERIODS.map((p) => (
              <button
                key={p.value}
                type="button"
                className={`btn ${period === p.value ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => setPeriod(p.value)}
              >
                {p.label}
              </button>
            ))}
          </div>
        </form>
      </div>

      {error && <div className="card stock-error">{error}</div>}

      {data && (
        <>
          {/* Stock Info Header */}
          <div className="card stock-info-card">
            <div className="stock-info-header">
              <div>
                <h2 className="stock-symbol">{symbol}</h2>
                <span className="stock-name">{stockInfo?.name}</span>
                {stockInfo?.exchange && (
                  <span className="stock-exchange">{stockInfo.exchange}</span>
                )}
              </div>
              {displayData && (
                <div className="stock-price-info">
                  <span className="stock-current-price">
                    {displayData.close?.toFixed(2)}
                  </span>
                  {priceChange != null && (
                    <span
                      className={`stock-price-change ${priceChange >= 0 ? 'up' : 'down'}`}
                    >
                      {priceChange >= 0 ? '+' : ''}
                      {priceChange.toFixed(2)} ({priceChangePercent.toFixed(2)}%)
                    </span>
                  )}
                </div>
              )}
            </div>

            {/* OHLCV Display */}
            {displayData && (
              <div className="stock-ohlcv">
                <div className="ohlcv-item">
                  <span className="ohlcv-label">日期</span>
                  <span className="ohlcv-value">{displayData.date}</span>
                </div>
                <div className="ohlcv-item">
                  <span className="ohlcv-label">开</span>
                  <span className="ohlcv-value">{displayData.open?.toFixed(2)}</span>
                </div>
                <div className="ohlcv-item">
                  <span className="ohlcv-label">高</span>
                  <span className="ohlcv-value">{displayData.high?.toFixed(2)}</span>
                </div>
                <div className="ohlcv-item">
                  <span className="ohlcv-label">低</span>
                  <span className="ohlcv-value">{displayData.low?.toFixed(2)}</span>
                </div>
                <div className="ohlcv-item">
                  <span className="ohlcv-label">收</span>
                  <span className="ohlcv-value">{displayData.close?.toFixed(2)}</span>
                </div>
                <div className="ohlcv-item">
                  <span className="ohlcv-label">量</span>
                  <span className="ohlcv-value">
                    {displayData.volume?.toLocaleString()}
                  </span>
                </div>
              </div>
            )}
          </div>

          {/* Indicator Controls */}
          <div className="card stock-indicator-controls">
            <div className="indicator-group">
              <span className="indicator-label">主图指标:</span>
              {Object.entries(INDICATOR_GROUPS).map(([key, { label }]) => (
                <button
                  key={key}
                  className={`btn btn-sm ${overlayIndicator === key ? 'btn-primary' : 'btn-secondary'}`}
                  onClick={() => setOverlayIndicator(key)}
                >
                  {label}
                </button>
              ))}
              <button
                className={`btn btn-sm ${overlayIndicator === 'none' ? 'btn-primary' : 'btn-secondary'}`}
                onClick={() => setOverlayIndicator('none')}
              >
                无
              </button>
            </div>
            <div className="indicator-group">
              <span className="indicator-label">副图指标:</span>
              {SUB_INDICATORS.map((ind) => (
                <button
                  key={ind.value}
                  className={`btn btn-sm ${subIndicator === ind.value ? 'btn-primary' : 'btn-secondary'}`}
                  onClick={() => setSubIndicator(ind.value)}
                >
                  {ind.label}
                </button>
              ))}
            </div>

            {/* Legend */}
            <div className="indicator-legend">
              {overlayIndicator === 'ma' && (
                <>
                  {Object.entries(MA_COLORS).map(([key, color]) => (
                    <span key={key} className="legend-item">
                      <span className="legend-dot" style={{ background: color }} />
                      {key.toUpperCase()}
                      {displayData && displayData[key] != null && (
                        <span className="legend-value">{displayData[key]?.toFixed(2)}</span>
                      )}
                    </span>
                  ))}
                </>
              )}
              {overlayIndicator === 'boll' && (
                <>
                  <span className="legend-item">
                    <span className="legend-dot" style={{ background: '#e74c3c' }} />
                    上轨
                    {displayData?.boll_upper != null && (
                      <span className="legend-value">{displayData.boll_upper.toFixed(2)}</span>
                    )}
                  </span>
                  <span className="legend-item">
                    <span className="legend-dot" style={{ background: '#f39c12' }} />
                    中轨
                    {displayData?.boll_mid != null && (
                      <span className="legend-value">{displayData.boll_mid.toFixed(2)}</span>
                    )}
                  </span>
                  <span className="legend-item">
                    <span className="legend-dot" style={{ background: '#3498db' }} />
                    下轨
                    {displayData?.boll_lower != null && (
                      <span className="legend-value">{displayData.boll_lower.toFixed(2)}</span>
                    )}
                  </span>
                </>
              )}
              {subIndicator === 'macd' && displayData && (
                <>
                  <span className="legend-item">
                    <span className="legend-dot" style={{ background: '#3498db' }} />
                    MACD {displayData.macd?.toFixed(4)}
                  </span>
                  <span className="legend-item">
                    <span className="legend-dot" style={{ background: '#e74c3c' }} />
                    Signal {displayData.macd_signal?.toFixed(4)}
                  </span>
                  <span className="legend-item">
                    <span
                      className="legend-dot"
                      style={{
                        background:
                          displayData.macd_hist >= 0
                            ? 'rgba(239,68,68,0.6)'
                            : 'rgba(34,197,94,0.6)',
                      }}
                    />
                    Hist {displayData.macd_hist?.toFixed(4)}
                  </span>
                </>
              )}
              {subIndicator === 'rsi' && displayData && (
                <span className="legend-item">
                  <span className="legend-dot" style={{ background: '#f39c12' }} />
                  RSI(14) {displayData.rsi?.toFixed(2)}
                </span>
              )}
              {subIndicator === 'kdj' && displayData && (
                <>
                  <span className="legend-item">
                    <span className="legend-dot" style={{ background: '#3498db' }} />
                    K {displayData.k?.toFixed(2)}
                  </span>
                  <span className="legend-item">
                    <span className="legend-dot" style={{ background: '#e74c3c' }} />
                    D {displayData.d?.toFixed(2)}
                  </span>
                  <span className="legend-item">
                    <span className="legend-dot" style={{ background: '#9b59b6' }} />
                    J {displayData.j?.toFixed(2)}
                  </span>
                </>
              )}
            </div>
          </div>

          {/* Charts */}
          <div className="card stock-chart-card">
            <div ref={mainChartRef} className="stock-chart-main" />
            <div ref={subChartRef} className="stock-chart-sub" />
          </div>
        </>
      )}

      {loading && !data && (
        <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
          加载中...
        </div>
      )}
    </div>
  )
}
