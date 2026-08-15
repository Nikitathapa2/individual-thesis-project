import { useEffect, useState } from 'react'
import {
  ResponsiveContainer, LineChart, Line, BarChart, Bar,
  PieChart, Pie, Cell, XAxis, YAxis, Tooltip, CartesianGrid, Legend,
} from 'recharts'
import { Newspaper, Flame, Percent, Clock, Loader2 } from 'lucide-react'
import { getNewsStats, getNewsTimeline } from '../api'
import StatCard from '../components/StatCard'
import DataTable from '../components/DataTable'
import { useRegisterExport } from '../lib/export'

const VIOLENCE_COLORS = {
  peaceful: 'var(--chart-3)', minor: 'var(--chart-4)', violent: 'var(--chart-2)',
  unknown: 'var(--text-3)',
}

export default function NewsInsights() {
  const [stats, setStats] = useState(null)
  const [timeline, setTimeline] = useState([])

  useEffect(() => {
    getNewsStats().then(setStats).catch(() => setStats(false))
    getNewsTimeline().then((d) => setTimeline(d.timeline)).catch(() => {})
  }, [])

  useRegisterExport('news-locations', stats ? stats.top_locations : [])

  if (stats === false) return <div className="center">Could not reach the API. Start the backend on port 8000.</div>
  if (!stats) return <div className="center"><Loader2 className="spin" /> Loading news insights…</div>

  return (
    <>
      <header className="page-head">
        <h1 className="page-title">News insights</h1>
        <p className="page-sub">
          Live over <b>{stats.total_articles.toLocaleString()}</b> ingested articles ·
          backend <b>{stats.backend}</b>
          {stats.last_run?.finished_at && ` · last run ${stats.last_run.finished_at.slice(0, 16).replace('T', ' ')} UTC`}
        </p>
      </header>

      <div className="grid grid-4">
        <StatCard icon={Newspaper} label="Articles" value={stats.total_articles.toLocaleString()}
          tint={{ bg: 'var(--surface-2)', fg: 'var(--text-2)' }} foot="Ingested to date" />
        <StatCard icon={Flame} label="Protest" value={stats.protest.toLocaleString()}
          tint={{ bg: 'var(--danger-weak)', fg: 'var(--danger)' }} foot="Classified protest" />
        <StatCard icon={Percent} label="Protest share" value={`${stats.protest_pct}%`}
          tint={{ bg: 'var(--primary-weak)', fg: 'var(--primary)' }} foot="Of all articles" />
        <StatCard icon={Clock} label="Pending" value={stats.pending.toLocaleString()}
          tint={{ bg: 'var(--warning-weak)', fg: 'var(--warning)' }} foot="Awaiting classification" />
      </div>

      <div className="card" style={{ marginTop: 'var(--s5)' }}>
        <h3 className="card-title">Protest vs. total articles per day</h3>
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={timeline} margin={{ left: -10, right: 10 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="day" tick={{ fontSize: 11 }} minTickGap={24} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 11 }} allowDecimals={false} axisLine={false} tickLine={false} />
            <Tooltip />
            <Legend iconType="plainline" />
            <Line type="monotone" dataKey="total" stroke="var(--text-3)" strokeWidth={1.5} dot={false} name="All" />
            <Line type="monotone" dataKey="protest" stroke="var(--chart-2)" strokeWidth={2.4} dot={false} name="Protest" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-2" style={{ marginTop: 'var(--s5)' }}>
        <div className="card">
          <h3 className="card-title">Protest types</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={stats.by_type} layout="vertical" margin={{ left: 30 }}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 11 }} allowDecimals={false} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="protest_type" width={90} tick={{ fontSize: 12 }} axisLine={false} tickLine={false} />
              <Tooltip cursor={{ fill: 'var(--surface-2)' }} />
              <Bar dataKey="count" fill="var(--chart-2)" radius={[0, 5, 5, 0]} barSize={16} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3 className="card-title">Violence level</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie data={stats.by_violence} dataKey="count" nameKey="violence_level"
                cx="50%" cy="50%" innerRadius={54} outerRadius={100} paddingAngle={2} stroke="var(--surface)" strokeWidth={2}>
                {stats.by_violence.map((e) => (
                  <Cell key={e.violence_level} fill={VIOLENCE_COLORS[e.violence_level] || 'var(--text-3)'} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-2" style={{ marginTop: 'var(--s5)' }}>
        <div className="card">
          <h3 className="card-title">Top protest locations</h3>
          <DataTable
            data={stats.top_locations}
            pageSize={8}
            initial={{ key: 'count', dir: 'desc' }}
            empty="No locations yet."
            maxHeight={340}
            columns={[
              { key: 'location', header: 'Location', sortable: true },
              { key: 'count', header: 'Reports', sortable: true, align: 'right', width: 100, cellClass: 'tnum' },
            ]}
          />
        </div>
        <div className="card">
          <h3 className="card-title">Top sources</h3>
          <DataTable
            data={stats.top_sources}
            pageSize={8}
            initial={{ key: 'count', dir: 'desc' }}
            empty="No sources yet."
            maxHeight={340}
            columns={[
              { key: 'source_name', header: 'Source', sortable: true },
              { key: 'count', header: 'Articles', sortable: true, align: 'right', width: 100, cellClass: 'tnum' },
            ]}
          />
        </div>
      </div>
    </>
  )
}
