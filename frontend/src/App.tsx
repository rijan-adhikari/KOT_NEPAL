import { useEffect, useMemo, useState } from 'react'

type TicketStatus = 'new' | 'accepted' | 'preparing' | 'ready' | 'served' | 'cancelled'
type Ticket = { id: string; ticket_number: string; status: TicketStatus; order_number: string; table_label?: string; station: string; created_at: string; items: { name: string; quantity: number; notes?: string }[] }

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const RESTAURANT_ID = import.meta.env.VITE_RESTAURANT_ID || ''

const nextStatus: Partial<Record<TicketStatus, TicketStatus>> = {
  new: 'accepted', accepted: 'preparing', preparing: 'ready', ready: 'served',
}

export default function App() {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [station, setStation] = useState('all')
  const [connection, setConnection] = useState<'connecting' | 'live' | 'offline'>('connecting')
  const [error, setError] = useState('')

  async function load() {
    if (!RESTAURANT_ID) { setError('Set VITE_RESTAURANT_ID to the restaurant ID created in the API.'); setConnection('offline'); return }
    try {
      const response = await fetch(`${API}/api/restaurants/${RESTAURANT_ID}/kots`)
      if (!response.ok) throw new Error(`API returned ${response.status}`)
      setTickets(await response.json())
      setError('')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not reach KOT_NEPAL API')
      setConnection('offline')
    }
  }

  useEffect(() => {
    void load()
    if (!RESTAURANT_ID) return
    const wsUrl = API.replace(/^http/, 'ws') + `/ws/${RESTAURANT_ID}`
    const socket = new WebSocket(wsUrl)
    socket.onopen = () => setConnection('live')
    socket.onmessage = () => { void load() }
    socket.onclose = () => setConnection('offline')
    socket.onerror = () => setConnection('offline')
    const poll = window.setInterval(() => { void load() }, 15000)
    return () => { socket.close(); window.clearInterval(poll) }
  }, [])

  async function advance(ticket: Ticket) {
    const status = nextStatus[ticket.status]
    if (!status) return
    const response = await fetch(`${API}/api/kots/${ticket.id}/status`, {
      method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status }),
    })
    if (!response.ok) { setError('Could not update ticket status.'); return }
    await load()
  }

  const visible = useMemo(() => tickets.filter(t => station === 'all' || t.station === station).filter(t => !['served', 'cancelled'].includes(t.status)), [tickets, station])
  const stations = useMemo(() => ['all', ...new Set(tickets.map(t => t.station))], [tickets])

  return <main className="shell">
    <header className="topbar">
      <div className="brand"><span className="brand-mark">K</span><div><strong>KOT NEPAL</strong><small>KITCHEN OPERATIONS</small></div></div>
      <div className="connection"><i className={connection} />{connection === 'live' ? 'LIVE UPDATES' : connection === 'connecting' ? 'CONNECTING' : 'API OFFLINE'}</div>
    </header>
    <section className="heading"><div><p className="eyebrow">RESTAURANT OPERATIONS</p><h1>Kitchen display</h1><p className="sub">Incoming tickets, organized by preparation station.</p></div><button className="refresh" onClick={() => void load()}>↻ Refresh</button></section>
    <nav className="filters">{stations.map(s => <button key={s} className={station === s ? 'active' : ''} onClick={() => setStation(s)}>{s === 'all' ? 'All stations' : s}</button>)}</nav>
    {error && <div className="notice">{error}</div>}
    <section className="tickets">
      {visible.length === 0 ? <div className="empty"><div className="empty-icon">▤</div><h2>No active tickets</h2><p>New kitchen orders will appear here automatically.</p></div> : visible.map(ticket =>
        <article className={`ticket ${ticket.status}`} key={ticket.id}>
          <div className="ticket-head"><div><span className="ticket-no">{ticket.ticket_number}</span><h2>{ticket.table_label || 'Counter'} <small>· {ticket.order_number}</small></h2></div><span className={`status ${ticket.status}`}>{ticket.status}</span></div>
          <div className="station-label">{ticket.station}</div>
          <ul>{ticket.items.map((item, i) => <li key={i}><b>{item.quantity}×</b><span>{item.name}{item.notes && <small>{item.notes}</small>}</span></li>)}</ul>
          <button className="advance" disabled={!nextStatus[ticket.status]} onClick={() => void advance(ticket)}>{ticket.status === 'new' ? 'Accept ticket' : ticket.status === 'accepted' ? 'Start preparing' : ticket.status === 'preparing' ? 'Mark ready' : 'Mark served'} <span>→</span></button>
        </article>
      )}
    </section>
    <footer>LAN-FIRST · BUILT FOR RESTAURANTS IN NEPAL <span>v0.1 foundation</span></footer>
  </main>
}