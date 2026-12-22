import { useEffect, useMemo, useState } from 'react';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, AreaChart, Area } from 'recharts';
import { api, setTokens, clearTokens } from './api';

type View = 'dashboard' | 'portfolio' | 'history' | 'trends';

function fmt(n: any, d = 2) {
  if (n === null || n === undefined || Number.isNaN(Number(n))) return '-';
  return Number(n).toFixed(d);
}

export default function App() {
  const [user, setUser] = useState<any>(null);
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('demo@example.com');
  const [password, setPassword] = useState('Demo123!');
  const [fullName, setFullName] = useState('Demo User');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [view, setView] = useState<View>('dashboard');

  const [symbol, setSymbol] = useState('AAPL');
  const [quote, setQuote] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [prediction, setPrediction] = useState<any>(null);
  const [predictions, setPredictions] = useState<any[]>([]);
  const [trends, setTrends] = useState<any>(null);
  const [portfolio, setPortfolio] = useState<any[]>([]);
  const [pfSymbol, setPfSymbol] = useState('AAPL');
  const [pfQty, setPfQty] = useState('1');
  const [pfBuy, setPfBuy] = useState('100');
  const [search, setSearch] = useState('AAPL');
  const [searchResults, setSearchResults] = useState<any[]>([]);

  async function bootstrap() {
    try {
      const me = await api.me();
      setUser(me);
    } catch {
      setUser(null);
    }
  }
  useEffect(() => { bootstrap(); }, []);

  async function handleAuth(e: React.FormEvent) {
    e.preventDefault();
    setError(''); setLoading(true);
    try {
      if (authMode === 'register') {
        await api.register({ email, password, full_name: fullName });
      }
      const tokens = await api.login({ email, password });
      setTokens(tokens);
      const me = await api.me();
      setUser(me);
      await loadDashboard('AAPL');
    } catch (err: any) {
      setError(err.message || 'Auth failed');
    } finally { setLoading(false); }
  }

  async function loadDashboard(sym: string) {
    const s = sym.toUpperCase().trim();
    setSymbol(s);
    setLoading(true); setError('');
    try {
      const [q, h, t, p, pf] = await Promise.all([
        api.getStock(s),
        api.getHistory(s),
        api.marketTrends(),
        api.predictions(),
        api.portfolio(),
      ]);
      setQuote(q);
      setHistory((h.items || []).map((x: any) => ({ ...x, time: new Date(x.timestamp).toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'}) })));
      setTrends(t);
      setPredictions(p || []);
      setPortfolio(pf || []);
    } catch (err: any) {
      setError(err.message);
    } finally { setLoading(false); }
  }

  async function runPrediction() {
    setLoading(true); setError('');
    try {
      const r = await api.predict(symbol, 60);
      setPrediction(r);
      const p = await api.predictions();
      setPredictions(p || []);
    } catch (err: any) { setError(err.message); }
    finally { setLoading(false); }
  }

  async function doSearch() {
    try { const r = await api.searchStocks(search); setSearchResults(r.items || []); } catch (e: any) { setError(e.message); }
  }
  async function addPortfolio(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api.addPortfolio({ symbol: pfSymbol.toUpperCase(), quantity: Number(pfQty), avg_buy_price: Number(pfBuy) });
      setPortfolio(await api.portfolio());
    } catch (e: any) { setError(e.message); }
  }
  async function removePortfolio(id: number) {
    await api.deletePortfolio(id);
    setPortfolio(await api.portfolio());
  }
  function logout() { clearTokens(); setUser(null); setPrediction(null); }

  useEffect(() => { if (user) loadDashboard('AAPL'); }, [user]);

  const chartData = useMemo(() => {
    const base = history.map(h => ({ time: h.time, price: h.close }));
    if (prediction && base.length) {
      // append predicted point
      const last = base[base.length - 1];
      return [...base, { time: '+1h', price: prediction.predicted_price, predicted: prediction.predicted_price, actual: last.price }];
    }
    return base;
  }, [history, prediction]);

  if (!user) {
    return (
      <div className="auth-shell">
        <div className="auth-card">
          <div className="brand">📈 StockPredict <span>Enterprise</span></div>
          <p className="muted">AI-powered 1-hour stock movement predictions with confidence, risk, and signals.</p>
          <div className="tabs">
            <button className={authMode==='login'?'active':''} onClick={()=>setAuthMode('login')}>Login</button>
            <button className={authMode==='register'?'active':''} onClick={()=>setAuthMode('register')}>Register</button>
          </div>
          <form onSubmit={handleAuth} className="form">
            {authMode==='register' && <label>Full name<input value={fullName} onChange={e=>setFullName(e.target.value)} required /></label>}
            <label>Email<input type="email" value={email} onChange={e=>setEmail(e.target.value)} required /></label>
            <label>Password<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required /></label>
            {error && <div className="error">{error}</div>}
            <button className="primary" disabled={loading}>{loading ? 'Please wait...' : (authMode==='login' ? 'Login' : 'Create account')}</button>
          </form>
          <p className="muted small">Demo: register a new account or use any credentials you create. First registered user becomes admin.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">📈 StockPredict <span>Enterprise</span></div>
        <nav>
          {(['dashboard','portfolio','history','trends'] as View[]).map(v => (
            <button key={v} className={view===v?'nav active':'nav'} onClick={()=>setView(v)}>{v[0].toUpperCase()+v.slice(1)}</button>
          ))}
        </nav>
        <div className="sidebar-foot">
          <div className="userbox">
            <div className="avatar">{(user.full_name||user.email)[0].toUpperCase()}</div>
            <div><div className="user-name">{user.full_name || 'User'}</div><div className="muted small">{user.email}</div></div>
          </div>
          <button className="nav" onClick={logout}>Logout</button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h1>Market Intelligence Dashboard</h1>
            <p className="muted">Real-time quotes, ML predictions, and portfolio insights.</p>
          </div>
          <div className="searchbar">
            <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search symbol (AAPL, TSLA...)" />
            <button onClick={doSearch}>Search</button>
            <button className="primary" onClick={()=>loadDashboard(search)}>Load</button>
          </div>
        </header>

        {error && <div className="error banner">{error}</div>}
        {searchResults.length > 0 && (
          <div className="card search-results">
            {searchResults.map((r:any)=>(
              <button key={r.symbol} className="pill" onClick={()=>{ setSearch(r.symbol); setSearchResults([]); loadDashboard(r.symbol); }}>
                <strong>{r.symbol}</strong> <span className="muted">{r.name}</span>
              </button>
            ))}
          </div>
        )}

        {view === 'dashboard' && (
          <>
            <section className="grid stats">
              <div className="card stat">
                <div className="label">Symbol</div>
                <div className="value">{quote?.symbol || symbol}</div>
                <div className="muted small">{quote?.name || '—'}</div>
              </div>
              <div className="card stat">
                <div className="label">Current Price</div>
                <div className="value">{quote ? `${quote.currency === 'INR' ? '₹' : '$'}${fmt(quote.current_price)}` : '—'}</div>
                <div className={quote?.change >= 0 ? 'up small':'down small'}>
                  {quote ? `${quote.change >= 0 ? '▲' : '▼'} ${fmt(quote.change)} (${fmt(quote.change_percent)}%)` : '—'}
                </div>
              </div>
              <div className="card stat">
                <div className="label">Predicted (1h)</div>
                <div className="value">{prediction ? `$${fmt(prediction.predicted_price)}` : '—'}</div>
                <div className="muted small">{prediction ? `${prediction.trend} / ${prediction.signal}` : 'Run prediction'}</div>
              </div>
              <div className="card stat">
                <div className="label">Confidence / Risk</div>
                <div className="value">{prediction ? `${fmt(prediction.confidence_score,1)}%` : '—'}</div>
                <div className="muted small">{prediction ? `Risk ${fmt(prediction.risk_score,1)} / 100` : '—'}</div>
              </div>
            </section>

            <section className="grid two">
              <div className="card">
                <div className="card-head">
                  <div><h2>Price & Prediction</h2><p className="muted small">Intraday history and 1-hour projected price.</p></div>
                  <button className="primary" onClick={runPrediction} disabled={loading}>{loading?'Working...':'Predict 1 Hour'}</button>
                </div>
                <div style={{width:'100%', height:340}}>
                  <ResponsiveContainer>
                    <AreaChart data={chartData}>
                      <defs>
                        <linearGradient id="g1" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#4f8cff" stopOpacity={0.5}/>
                          <stop offset="100%" stopColor="#4f8cff" stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#24304a" />
                      <XAxis dataKey="time" stroke="#8aa0c2" minTickGap={30} />
                      <YAxis stroke="#8aa0c2" domain={['auto','auto']} />
                      <Tooltip contentStyle={{background:'#121a2b', border:'1px solid #24304a', color:'#e8eefc'}} />
                      <Area type="monotone" dataKey="price" stroke="#4f8cff" fill="url(#g1)" strokeWidth={2} dot={false} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
                {prediction && (
                  <div className="prediction-box">
                    <div><span className="label">Signal</span><div className={`badge ${prediction.signal.toLowerCase()}`}>{prediction.signal}</div></div>
                    <div><span className="label">Trend</span><div>{prediction.trend}</div></div>
                    <div><span className="label">Model</span><div className="muted small">{prediction.model_version}</div></div>
                    <div style={{gridColumn:'1 / -1'}}><span className="label">Explanation</span><div className="muted small">{prediction.explanation}</div></div>
                  </div>
                )}
              </div>

              <div className="card">
                <div className="card-head"><div><h2>Technical Indicators</h2><p className="muted small">Signals feeding the ensemble model.</p></div></div>
                <div className="indicators">
                  {quote?.indicators && Object.entries(quote.indicators).map(([k,v]) => (
                    <div className="indicator" key={k}><span>{k.replace(/_/g,' ')}</span><strong>{String(v)}</strong></div>
                  ))}
                </div>
              </div>
            </section>
          </>
        )}

        {view === 'portfolio' && (
          <section className="grid two">
            <div className="card">
              <div className="card-head"><div><h2>Portfolio</h2><p className="muted small">Track holdings and P/L.</p></div></div>
              <table className="table">
                <thead><tr><th>Symbol</th><th>Qty</th><th>Avg Buy</th><th>Current</th><th>P/L</th><th></th></tr></thead>
                <tbody>
                  {portfolio.map((p:any)=>(
                    <tr key={p.id}>
                      <td><strong>{p.symbol}</strong></td><td>{fmt(p.quantity,4)}</td><td>{fmt(p.avg_buy_price)}</td><td>{fmt(p.current_price)}</td>
                      <td className={p.pnl>=0?'up':'down'}>{fmt(p.pnl)} ({fmt(p.pnl_percent)}%)</td>
                      <td><button className="link" onClick={()=>removePortfolio(p.id)}>Remove</button></td>
                    </tr>
                  ))}
                  {portfolio.length===0 && <tr><td colSpan={6} className="muted">No holdings yet.</td></tr>}
                </tbody>
              </table>
            </div>
            <div className="card">
              <div className="card-head"><div><h2>Add Holding</h2><p className="muted small">Add or merge a position.</p></div></div>
              <form onSubmit={addPortfolio} className="form">
                <label>Symbol<input value={pfSymbol} onChange={e=>setPfSymbol(e.target.value)} /></label>
                <label>Quantity<input type="number" step="any" value={pfQty} onChange={e=>setPfQty(e.target.value)} /></label>
                <label>Avg buy price<input type="number" step="any" value={pfBuy} onChange={e=>setPfBuy(e.target.value)} /></label>
                <button className="primary">Save Holding</button>
              </form>
            </div>
          </section>
        )}

        {view === 'history' && (
          <section className="card">
            <div className="card-head"><div><h2>Prediction History</h2><p className="muted small">Your recent model predictions.</p></div></div>
            <table className="table">
              <thead><tr><th>Time</th><th>Symbol</th><th>Current</th><th>Predicted</th><th>Trend</th><th>Signal</th><th>Confidence</th><th>Risk</th></tr></thead>
              <tbody>
                {predictions.map((p:any)=>(
                  <tr key={p.id}>
                    <td className="muted small">{new Date(p.created_at).toLocaleString()}</td>
                    <td><strong>{p.symbol}</strong></td>
                    <td>{fmt(p.current_price)}</td><td>{fmt(p.predicted_price)}</td>
                    <td>{p.trend}</td><td><span className={`badge ${p.signal.toLowerCase()}`}>{p.signal}</span></td>
                    <td>{fmt(p.confidence_score,1)}%</td><td>{fmt(p.risk_score,1)}</td>
                  </tr>
                ))}
                {predictions.length===0 && <tr><td colSpan={8} className="muted">No predictions yet. Run one from Dashboard.</td></tr>}
              </tbody>
            </table>
          </section>
        )}

        {view === 'trends' && (
          <section className="grid two">
            <div className="card">
              <div className="card-head"><div><h2>Market Trends</h2><p className="muted small">Tracked symbols snapshot.</p></div></div>
              <table className="table">
                <thead><tr><th>Symbol</th><th>Name</th><th>Price</th><th>Change</th><th>Trend</th></tr></thead>
                <tbody>
                  {(trends?.items||[]).map((t:any)=>(
                    <tr key={t.symbol}><td><strong>{t.symbol}</strong></td><td className="muted small">{t.name}</td><td>{fmt(t.price)}</td>
                    <td className={t.change_percent>=0?'up':'down'}>{fmt(t.change_percent)}%</td><td>{t.trend}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="card">
              <div className="card-head"><div><h2>Top Movers</h2><p className="muted small">Gainers and losers.</p></div></div>
              <div className="movers">
                <div><h3 className="up">Gainers</h3>{(trends?.gainers||[]).map((g:any)=><div key={g.symbol} className="mover"><span>{g.symbol}</span><span className="up">+{fmt(g.change_percent)}%</span></div>)}</div>
                <div><h3 className="down">Losers</h3>{(trends?.losers||[]).map((g:any)=><div key={g.symbol} className="mover"><span>{g.symbol}</span><span className="down">{fmt(g.change_percent)}%</span></div>)}</div>
              </div>
            </div>
          </section>
        )}
      </main>
    </div>
  );
}
