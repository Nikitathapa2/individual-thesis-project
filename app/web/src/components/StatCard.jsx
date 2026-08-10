import { ArrowUpRight, ArrowDownRight, Minus } from 'lucide-react'

/**
 * Enterprise KPI card: icon top-left, large metric, label, optional trend.
 *   icon   — lucide component
 *   label  — descriptive label
 *   value  — the metric (string/number)
 *   tint   — { bg, fg } for the icon chip
 *   trend  — optional { dir: 'up'|'down'|'flat', value: '12%' }
 *   foot   — optional caption under the value
 */
export default function StatCard({ icon: Icon, label, value, tint, trend, foot }) {
  const TrendIcon = trend?.dir === 'down' ? ArrowDownRight : trend?.dir === 'flat' ? Minus : ArrowUpRight
  return (
    <div className="card stat">
      <div className="stat-top">
        <div className="stat-icon" style={{ background: tint.bg, color: tint.fg }}>
          <Icon size={18} />
        </div>
        {trend && (
          <span className={`stat-trend ${trend.dir}`}>
            <TrendIcon size={13} />{trend.value}
          </span>
        )}
      </div>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {foot && <div className="stat-foot">{foot}</div>}
    </div>
  )
}
