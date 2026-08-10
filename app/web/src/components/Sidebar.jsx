import { BrandLockup } from './Logo'

export default function Sidebar({ nav, active, onSelect }) {
  const groups = [...new Set(nav.map((n) => n.group))]

  return (
    <aside className="sidebar">
      <BrandLockup />

      <nav className="nav" aria-label="Primary">
        {groups.map((group) => (
          <div key={group} className="nav-group">
            <div className="nav-group-label">{group}</div>
            {nav.filter((n) => n.group === group).map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                className={`nav-item ${active === id ? 'active' : ''}`}
                onClick={() => onSelect(id)}
                aria-current={active === id ? 'page' : undefined}
                title={label}
              >
                <Icon size={17} strokeWidth={active === id ? 2.4 : 2} />
                <span>{label}</span>
              </button>
            ))}
          </div>
        ))}
      </nav>

      <div className="nav-foot">
        <span className="dot live" />
        <span>Pipeline live · MuRIL online</span>
      </div>
    </aside>
  )
}
