/**
 * Sentira brand mark — a "signal beacon": a node on the ground emitting
 * concentric arcs. Reads at once as a location pin's ripple and a wave of
 * voices, i.e. discourse + events radiating from a place.
 */
export function LogoMark({ size = 20, color = '#fff' }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <g stroke={color} strokeWidth="2.4" strokeLinecap="round" fill="none">
        <path d="M10 22 A5 5 0 0 1 15 27" opacity="0.5" />
        <path d="M10 17 A10 10 0 0 1 20 27" opacity="0.78" />
        <path d="M10 12 A15 15 0 0 1 25 27" opacity="1" />
      </g>
      <circle cx="10" cy="27" r="2.7" fill={color} />
    </svg>
  )
}

export function BrandLockup() {
  return (
    <div className="brand">
      <div className="brand-mark"><LogoMark size={19} /></div>
      <div className="brand-text">
        <div className="brand-title">Sentira</div>
        <div className="brand-sub">Civic Signal Intelligence</div>
      </div>
    </div>
  )
}
