import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  Activity,
  Bell,
  LineChart as LineChartIcon,
  Plus,
  RefreshCcw,
  ShieldAlert,
  Trash2,
} from 'lucide-react';
import {
  Area,
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import './styles.css';

const API_BASE = '/api';

type WatchlistItem = {
  symbol: string;
  name: string;
  added_at: string;
};

type Quote = {
  symbol: string;
  name: string;
  price: number;
  change_pct: number;
  change_amount: number;
  volume: number;
  amount: number;
  high: number;
  low: number;
  open: number;
  previous_close: number;
  updated_at: string;
  source: string;
};

type IndicatorPoint = {
  date: string;
  close: number;
  volume: number;
  ma5?: number | null;
  ma10?: number | null;
  ma20?: number | null;
  macd?: number | null;
  rsi?: number | null;
};

type StrategyCondition = {
  metric: string;
  operator: string;
  value: number;
};

type Strategy = {
  id: number;
  name: string;
  symbol: string;
  enabled: boolean;
  joiner: 'AND' | 'OR';
  conditions: StrategyCondition[];
  created_at: string;
};

type Alert = {
  id: number;
  strategy_id: number;
  strategy_name: string;
  symbol: string;
  name: string;
  message: string;
  created_at: string;
  acknowledged: boolean;
};

const metrics = [
  ['price', '现价'],
  ['change_pct', '涨跌幅%'],
  ['volume', '成交量'],
  ['ma5', 'MA5'],
  ['ma10', 'MA10'],
  ['ma20', 'MA20'],
  ['macd', 'MACD'],
  ['rsi', 'RSI'],
];

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!res.ok) {
    throw new Error(await res.text());
  }
  return res.json();
}

function formatNumber(value: number, digits = 2) {
  return new Intl.NumberFormat('zh-CN', { maximumFractionDigits: digits }).format(value);
}

function App() {
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [quotes, setQuotes] = useState<Record<string, Quote>>({});
  const [selected, setSelected] = useState('600519');
  const [indicators, setIndicators] = useState<IndicatorPoint[]>([]);
  const [strategies, setStrategies] = useState<Strategy[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [symbolInput, setSymbolInput] = useState('600519');
  const [status, setStatus] = useState('正在加载行情...');
  const [strategyName, setStrategyName] = useState('价格突破提醒');
  const [strategySymbol, setStrategySymbol] = useState('600519');
  const [joiner, setJoiner] = useState<'AND' | 'OR'>('AND');
  const [conditions, setConditions] = useState<StrategyCondition[]>([
    { metric: 'price', operator: '>=', value: 100 },
  ]);

  const selectedQuote = quotes[selected];
  const latestIndicator = indicators[indicators.length - 1];

  async function loadWatchlist() {
    const items = await api<WatchlistItem[]>('/watchlist');
    setWatchlist(items);
    if (!selected && items[0]) setSelected(items[0].symbol);
    items.forEach((item) => {
      loadQuote(item.symbol).catch((error) => {
        setStatus(`行情加载失败：${error instanceof Error ? error.message : String(error)}`);
      });
    });
  }

  async function loadQuote(symbol: string) {
    const quote = await api<Quote>(`/stocks/${symbol}/quote`);
    setQuotes((current) => ({ ...current, [symbol]: quote }));
  }

  async function loadDetail(symbol: string) {
    const [quote, data] = await Promise.all([
      api<Quote>(`/stocks/${symbol}/quote`),
      api<IndicatorPoint[]>(`/indicators/${symbol}?days=120`),
    ]);
    setQuotes((current) => ({ ...current, [symbol]: quote }));
    setIndicators(data);
  }

  async function loadStrategies() {
    setStrategies(await api<Strategy[]>('/strategies'));
  }

  async function loadAlerts() {
    setAlerts(await api<Alert[]>('/alerts'));
  }

  async function refreshAll() {
    try {
      setStatus('正在刷新行情与策略...');
      await loadWatchlist();
      await loadDetail(selected);
      await loadStrategies();
      await loadAlerts();
      setStatus(`已刷新：${new Date().toLocaleTimeString('zh-CN')}`);
    } catch (error) {
      setStatus(`刷新失败：${error instanceof Error ? error.message : String(error)}`);
    }
  }

  async function addStock() {
    if (!symbolInput.trim()) return;
    const item = await api<WatchlistItem>('/watchlist', {
      method: 'POST',
      body: JSON.stringify({ symbol: symbolInput.trim() }),
    });
    setSelected(item.symbol);
    setStrategySymbol(item.symbol);
    setSymbolInput('');
    await refreshAll();
  }

  async function removeStock(symbol: string) {
    await api(`/watchlist/${symbol}`, { method: 'DELETE' });
    if (selected === symbol && watchlist.length > 1) {
      setSelected(watchlist.find((item) => item.symbol !== symbol)?.symbol ?? '');
    }
    await refreshAll();
  }

  async function createStrategy() {
    await api<Strategy>('/strategies', {
      method: 'POST',
      body: JSON.stringify({
        name: strategyName,
        symbol: strategySymbol,
        enabled: true,
        joiner,
        conditions,
      }),
    });
    await loadStrategies();
  }

  async function deleteStrategy(id: number) {
    await api(`/strategies/${id}`, { method: 'DELETE' });
    await loadStrategies();
  }

  async function evaluate() {
    const created = await api<Alert[]>('/strategies/evaluate', { method: 'POST' });
    await loadAlerts();
    setStatus(created.length ? `生成 ${created.length} 条提醒` : '暂无策略触发');
  }

  function updateCondition(index: number, patch: Partial<StrategyCondition>) {
    setConditions((current) =>
      current.map((condition, cursor) => (cursor === index ? { ...condition, ...patch } : condition)),
    );
  }

  useEffect(() => {
    refreshAll();
  }, []);

  useEffect(() => {
    if (selected) {
      loadDetail(selected).catch((error) => setStatus(String(error)));
      setStrategySymbol(selected);
    }
  }, [selected]);

  const chartData = useMemo(
    () =>
      indicators.map((point) => ({
        ...point,
        volumeK: Math.round(point.volume / 1000),
      })),
    [indicators],
  );

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <h1>A 股交易辅助监控</h1>
          <p>自选股行情、技术指标、自定义策略与站内提醒</p>
        </div>
        <button className="iconButton" onClick={refreshAll} title="刷新行情">
          <RefreshCcw size={18} />
          刷新
        </button>
      </header>

      <section className="risk">
        <ShieldAlert size={18} />
        <span>仅作辅助分析，不构成投资建议，不连接交易账户。</span>
      </section>

      <section className="layout">
        <aside className="sidebar">
          <div className="panel">
            <div className="panelHeader">
              <h2>自选股</h2>
              <Activity size={18} />
            </div>
            <div className="addRow">
              <input
                value={symbolInput}
                onChange={(event) => setSymbolInput(event.target.value)}
                placeholder="输入 A 股代码，如 600519"
              />
              <button className="squareButton" onClick={addStock} title="添加股票">
                <Plus size={18} />
              </button>
            </div>
            <div className="watchlist">
              {watchlist.map((item) => {
                const quote = quotes[item.symbol];
                const up = quote && quote.change_pct >= 0;
                return (
                  <button
                    key={item.symbol}
                    className={`stockRow ${selected === item.symbol ? 'selected' : ''}`}
                    onClick={() => setSelected(item.symbol)}
                  >
                    <span>
                      <strong>{item.name}</strong>
                      <small>{item.symbol}</small>
                    </span>
                    <span className={`quoteSummary ${up ? 'up' : 'down'}`}>
                      {quote ? (
                        <>
                          <strong>{formatNumber(quote.price)}</strong>
                          <small>{formatNumber(quote.change_pct)}%</small>
                        </>
                      ) : (
                        '加载中'
                      )}
                    </span>
                    <Trash2
                      size={15}
                      onClick={(event) => {
                        event.stopPropagation();
                        removeStock(item.symbol);
                      }}
                    />
                  </button>
                );
              })}
            </div>
          </div>

          <div className="panel">
            <div className="panelHeader">
              <h2>站内提醒</h2>
              <Bell size={18} />
            </div>
            <button className="fullButton" onClick={evaluate}>
              执行策略扫描
            </button>
            <div className="alerts">
              {alerts.slice(0, 8).map((alert) => (
                <article key={alert.id} className="alertItem">
                  <strong>{alert.strategy_name}</strong>
                  <p>{alert.message}</p>
                  <small>{alert.created_at}</small>
                </article>
              ))}
              {!alerts.length && <p className="empty">暂无提醒</p>}
            </div>
          </div>
        </aside>

        <section className="content">
          <div className="quoteGrid">
            {[
              ['现价', selectedQuote?.price],
              ['涨跌幅', selectedQuote?.change_pct, '%'],
              ['成交量', selectedQuote?.volume],
              ['MA5', latestIndicator?.ma5],
              ['MA10', latestIndicator?.ma10],
              ['MA20', latestIndicator?.ma20],
              ['MACD', latestIndicator?.macd],
              ['RSI', latestIndicator?.rsi],
            ].map(([label, value, suffix]) => (
              <article className="metricCard" key={String(label)}>
                <span>{label}</span>
                <strong>{typeof value === 'number' ? `${formatNumber(value, 4)}${suffix ?? ''}` : '--'}</strong>
              </article>
            ))}
          </div>

          <div className="panel chartPanel">
            <div className="panelHeader">
              <div>
                <h2>{selectedQuote ? `${selectedQuote.name} ${selectedQuote.symbol}` : selected}</h2>
                <p>{selectedQuote ? `数据源：${selectedQuote.source}，更新时间：${selectedQuote.updated_at}` : status}</p>
              </div>
              <LineChartIcon size={20} />
            </div>
            <ResponsiveContainer width="100%" height={360}>
              <ComposedChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" minTickGap={28} />
                <YAxis yAxisId="price" domain={['auto', 'auto']} />
                <YAxis yAxisId="volume" orientation="right" hide />
                <Tooltip />
                <Legend />
                <Area yAxisId="price" type="monotone" dataKey="close" name="收盘价" fill="#dbeafe" stroke="#2563eb" />
                <Line yAxisId="price" type="monotone" dataKey="ma5" name="MA5" stroke="#16a34a" dot={false} />
                <Line yAxisId="price" type="monotone" dataKey="ma20" name="MA20" stroke="#f97316" dot={false} />
                <Bar yAxisId="volume" dataKey="volumeK" name="成交量(K)" fill="#94a3b8" />
              </ComposedChart>
            </ResponsiveContainer>
          </div>

          <section className="twoColumn">
            <div className="panel">
              <div className="panelHeader">
                <h2>策略编辑器</h2>
                <span className="status">{status}</span>
              </div>
              <div className="formGrid">
                <input value={strategyName} onChange={(event) => setStrategyName(event.target.value)} />
                <input value={strategySymbol} onChange={(event) => setStrategySymbol(event.target.value)} />
                <select value={joiner} onChange={(event) => setJoiner(event.target.value as 'AND' | 'OR')}>
                  <option value="AND">全部满足</option>
                  <option value="OR">任一满足</option>
                </select>
              </div>
              {conditions.map((condition, index) => (
                <div className="conditionRow" key={index}>
                  <select
                    value={condition.metric}
                    onChange={(event) => updateCondition(index, { metric: event.target.value })}
                  >
                    {metrics.map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                  <select
                    value={condition.operator}
                    onChange={(event) => updateCondition(index, { operator: event.target.value })}
                  >
                    {['>', '>=', '<', '<=', '==', '!='].map((operator) => (
                      <option key={operator}>{operator}</option>
                    ))}
                  </select>
                  <input
                    type="number"
                    value={condition.value}
                    onChange={(event) => updateCondition(index, { value: Number(event.target.value) })}
                  />
                  <button
                    className="squareButton"
                    onClick={() => setConditions((current) => current.filter((_, cursor) => cursor !== index))}
                    title="删除条件"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              ))}
              <div className="actions">
                <button
                  className="ghostButton"
                  onClick={() => setConditions((current) => [...current, { metric: 'rsi', operator: '<=', value: 30 }])}
                >
                  添加条件
                </button>
                <button className="primaryButton" onClick={createStrategy}>
                  保存策略
                </button>
              </div>
            </div>

            <div className="panel">
              <div className="panelHeader">
                <h2>策略列表</h2>
              </div>
              <div className="strategyList">
                {strategies.map((strategy) => (
                  <article key={strategy.id} className="strategyItem">
                    <div>
                      <strong>{strategy.name}</strong>
                      <p>
                        {strategy.symbol} · {strategy.joiner} ·{' '}
                        {strategy.conditions.map((condition) => `${condition.metric}${condition.operator}${condition.value}`).join(' / ')}
                      </p>
                    </div>
                    <button className="squareButton" onClick={() => deleteStrategy(strategy.id)} title="删除策略">
                      <Trash2 size={16} />
                    </button>
                  </article>
                ))}
                {!strategies.length && <p className="empty">暂无策略，先保存一条规则。</p>}
              </div>
            </div>
          </section>
        </section>
      </section>
    </main>
  );
}

createRoot(document.getElementById('root') as HTMLElement).render(<App />);
