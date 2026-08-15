import { useEffect, useState } from 'react'
import { MapContainer, TileLayer, CircleMarker, Tooltip, Popup } from 'react-leaflet'
import { Loader2, MapPin } from 'lucide-react'
import 'leaflet/dist/leaflet.css'
import { getNewsMap, getNewsEvents } from '../api'
import DataTable from '../components/DataTable'
import { useRegisterExport } from '../lib/export'

const NEPAL_CENTER = [28.02, 84.12]

// marker radius scales with how many protest articles hit that location
const radiusFor = (count) => Math.min(8 + count * 2, 26)

export default function ProtestMap() {
  const [points, setPoints] = useState(null)
  const [events, setEvents] = useState([])

  useEffect(() => {
    getNewsMap().then((d) => setPoints(d.points)).catch(() => setPoints([]))
    getNewsEvents(150).then((d) => setEvents(d.events)).catch(() => {})
  }, [])

  useRegisterExport('protest-events', events.map((e) => ({
    date: e.event?.event_date || '',
    location: e.event?.location || '',
    type: e.event?.protest_type || '',
    violence: e.event?.violence_level || '',
    issue: e.event?.main_issue || '',
    headline: e.title,
    url: e.url,
  })))

  if (points === null) return <div className="center"><Loader2 className="spin" /> Loading map…</div>

  return (
    <>
      <header className="page-head">
        <h1 className="page-title">Protest map</h1>
        <p className="page-sub">
          Protest events geocoded from the Nepal gazetteer. Marker size = number of reports;
          red = at least one violent report.
        </p>
      </header>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <MapContainer center={NEPAL_CENTER} zoom={7} style={{ height: 460, width: '100%' }}>
          <TileLayer
            attribution='&copy; OpenStreetMap contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          {points.map((p, i) => (
            <CircleMarker key={i} center={[p.latitude, p.longitude]}
              radius={radiusFor(p.count)}
              pathOptions={{
                color: p.violent > 0 ? '#dc2626' : '#2563eb',
                fillColor: p.violent > 0 ? '#dc2626' : '#2563eb',
                fillOpacity: 0.4, weight: 1.5,
              }}>
              <Tooltip>{p.location}: {p.count} report(s)</Tooltip>
              <Popup>
                <b>{p.location}</b><br />
                {p.count} protest report(s)<br />
                {p.violent > 0 ? `${p.violent} violent` : 'no violence reported'}
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>
      </div>

      <div className="card" style={{ marginTop: 'var(--s5)' }}>
        <h3 className="card-title"><MapPin size={16} /> Recent protest events</h3>
        <DataTable
          data={events}
          pageSize={10}
          empty="No protest events extracted yet."
          columns={[
            { key: 'date', header: 'Date', sortable: true, width: 110, sortValue: (e) => e.event?.event_date, render: (e) => e.event?.event_date || '—' },
            { key: 'location', header: 'Location', sortable: true, width: 140, sortValue: (e) => e.event?.location, render: (e) => e.event?.location || '—' },
            { key: 'type', header: 'Type', width: 130, render: (e) => e.event?.protest_type || '—' },
            {
              key: 'violence', header: 'Violence', width: 120,
              render: (e) => (e.event?.violence_level && e.event.violence_level !== 'unknown'
                ? <span className={`tag tag-${e.event.violence_level}`}>{e.event.violence_level}</span>
                : '—'),
            },
            { key: 'issue', header: 'Issue', width: 140, render: (e) => e.event?.main_issue || '—' },
            {
              key: 'headline', header: 'Headline', cellClass: 'cell-text',
              render: (e) => <a href={e.url} target="_blank" rel="noreferrer">{e.title}</a>,
            },
          ]}
        />
      </div>
    </>
  )
}
