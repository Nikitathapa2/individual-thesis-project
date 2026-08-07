import { useEffect, useState } from 'react'
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
} from 'recharts'
import { Heart, Loader2, ThumbsUp } from 'lucide-react'

import { getVideos, getComments } from '../api'
import { useRegisterExport } from '../lib/export'

export default function Insights() {
  const [videos, setVideos] = useState(null)
  const [liked, setLiked] = useState(null)

  useEffect(() => {
    getVideos().then((d) => setVideos(d.videos)).catch(() => setVideos([]))
    getComments('protest', '', 'likes').then((d) => setLiked(d.comments.slice(0, 12)))
      .catch(() => setLiked([]))
  }, [])

  useRegisterExport('top-videos', videos || [])

  return (
    <>
      <header className="page-head">
        <h1 className="page-title">Insights</h1>
        <p className="page-sub">Which videos drew the most protest discussion, and the highest-engagement protest voices.</p>
      </header>

      <div className="card">
        <h3 className="card-title">Top videos by protest comments</h3>
        {!videos ? <Loading /> : (
          <ResponsiveContainer width="100%" height={420}>
            <BarChart data={videos} layout="vertical" margin={{ left: 20, right: 20 }}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="title" width={260} tick={{ fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip cursor={{ fill: 'var(--surface-2)' }} />
              <Bar dataKey="protest" fill="var(--chart-2)" radius={[0, 5, 5, 0]} barSize={15} name="Protest comments" />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="card">
        <h3 className="card-title"><Heart size={16} /> Most-liked protest comments</h3>
        {!liked ? <Loading /> : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--s2)' }}>
            {liked.map((c, i) => (
              <div key={i} className="comment-item">
                <div className="comment-item-text">{c.text}</div>
                <span className="badge badge-non no-dot" style={{ whiteSpace: 'nowrap', flexShrink: 0 }}>
                  <ThumbsUp size={11} /> {(c.like_count ?? 0).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  )
}

const Loading = () => <div className="center"><Loader2 className="spin" /> Loading…</div>
