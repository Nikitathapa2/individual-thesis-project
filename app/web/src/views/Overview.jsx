import { useEffect, useState } from 'react'
import {
  ResponsiveContainer, LineChart, Line, BarChart, Bar,
  XAxis, YAxis, Tooltip, CartesianGrid, Legend,
} from 'recharts'
import { MessagesSquare, Flame, Percent, Loader2 } from 'lucide-react'
import { getOverview, getKeywords } from '../api'
import StatCard from '../components/StatCard'
import { useRegisterExport } from '../lib/export'

export default function Overview() {
  const [data, setData] = useState(null)
  const [kw, setKw] = useState([])
  const [err, setErr] = useState(false)

  useEffect(() => {
    getOverview().then(setData).catch(() => setErr(true))
    getKeywords().then((d) => setKw(d.keywords.slice(0, 15))).catch(() => {})
  }, [])

  useRegisterExport('keywords', kw)

  if (err) return <Failed />
  if (!data) return <Loading />

  return (
    <>
      <header className="page-head">
        <h1 className="page-title">Overview</h1>
        <p className="page-sub">
          The fine-tuned MuRIL model classified all <b>{data.total.toLocaleString()}</b> cleaned
          comments (trained on a labelled subset of 2,000).
        </p>
      </header>

      <div className="grid grid-3">
        <StatCard icon={MessagesSquare} label="Total comments" value={data.total.toLocaleString()}
          tint={{ bg: 'var(--surface-2)', fg: 'var(--text-2)' }} foot="Cleaned & deduplicated corpus" />
        <StatCard icon={Flame} label="Protest comments" value={data.protest.toLocaleString()}
          tint={{ bg: 'var(--danger-weak)', fg: 'var(--danger)' }} foot="Predicted protest-related" />
        <StatCard icon={Percent} label="Protest share" value={`${data.protest_pct}%`}
          tint={{ bg: 'var(--primary-weak)', fg: 'var(--primary)' }} foot="Of the full corpus" />
      </div>

      <div className="card" style={{ marginTop: 'var(--s5)' }}>
        <h3 className="card-title">Protest-related comments over time</h3>
        <p className="card-hint">Monthly counts. Spikes line up with real protest waves (2020, 2022, 2024).</p>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data.timeline} margin={{ left: -10, right: 10 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="month" tick={{ fontSize: 11 }} minTickGap={24} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip />
            <Legend iconType="plainline" />
            <Line type="monotone" dataKey="total" stroke="var(--text-3)" strokeWidth={1.5} dot={false} name="All comments" />
            <Line type="monotone" dataKey="protest" stroke="var(--chart-2)" strokeWidth={2.4} dot={false} name="Protest" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-2" style={{ marginTop: 'var(--s5)' }}>
        <div className="card">
          <h3 className="card-title">Top protest keywords</h3>
          <ResponsiveContainer width="100%" height={360}>
            <BarChart data={kw} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="word" width={80} tick={{ fontSize: 12 }} axisLine={false} tickLine={false} />
              <Tooltip cursor={{ fill: 'var(--surface-2)' }} />
              <Bar dataKey="count" fill="var(--chart-2)" radius={[0, 5, 5, 0]} barSize={16} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3 className="card-title">Model confidence spread</h3>
          <p className="card-hint">How protest-probability is distributed across all comments.</p>
          <ResponsiveContainer width="100%" height={360}>
            <BarChart data={data.histogram} margin={{ left: -10 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="bucket" tick={{ fontSize: 9 }} interval={0} angle={-30} textAnchor="end" height={50} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip cursor={{ fill: 'var(--surface-2)' }} />
              <Bar dataKey="count" fill="var(--chart-1)" radius={[5, 5, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </>
  )
}

const Loading = () => (
  <div className="center"><Loader2 className="spin" /> Loading overview…</div>
)
const Failed = () => (
  <div className="center">Could not reach the API. Start the backend on port 8000.</div>
)
