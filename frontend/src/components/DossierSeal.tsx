import { useRef, type PointerEvent } from 'react'
import { companyInitials } from '../lib/company'

export function DossierSeal({ companyName }: { companyName: string }) {
  const artRef = useRef<HTMLDivElement>(null)
  const reducedMotion = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true
  const ticks = Array.from({ length: 60 }, (_, index) => {
    const angle = index * Math.PI / 30
    const radius = index % 5 === 0 ? 118 : 120
    return <line key={index} x1={225 + radius * Math.cos(angle)} y1={140 + radius * Math.sin(angle)} x2={225 + 124 * Math.cos(angle)} y2={140 + 124 * Math.sin(angle)} strokeOpacity={index % 5 === 0 ? .55 : .22} />
  })

  function movePointer(event: PointerEvent<HTMLDivElement>) {
    if (reducedMotion || event.pointerType === 'touch') return
    const bounds = event.currentTarget.getBoundingClientRect()
    event.currentTarget.style.setProperty('--seal-x', `${((event.clientX - bounds.left) / bounds.width - .5) * 12}px`)
    event.currentTarget.style.setProperty('--seal-y', `${((event.clientY - bounds.top) / bounds.height - .5) * 9}px`)
  }

  function resetPointer() {
    artRef.current?.style.setProperty('--seal-x', '0px')
    artRef.current?.style.setProperty('--seal-y', '0px')
  }

  return <div ref={artRef} className="dossier-seal" onPointerMove={movePointer} onPointerLeave={resetPointer}>
    <span className="dossier-seal-caption">DOSSIER / SIGNATURE SEAL</span>
    <svg viewBox="0 0 450 280" role="img" aria-label="Decorative CompanyScope dossier seal">
      <defs>
        <radialGradient id="dossier-seal-halo"><stop stopColor="#A78BFA" stopOpacity=".23" /><stop offset="1" stopColor="#A78BFA" stopOpacity="0" /></radialGradient>
        <linearGradient id="dossier-seal-rim"><stop stopColor="#F5F0FF" /><stop offset=".5" stopColor="#D8B4FE" /><stop offset="1" stopColor="#A78BFA" /></linearGradient>
        <linearGradient id="dossier-seal-face" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#D8B4FE" stopOpacity=".38" /><stop offset="1" stopColor="#21182F" stopOpacity=".9" /></linearGradient>
        <filter id="dossier-seal-glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
      </defs>
      <ellipse cx="225" cy="140" rx="210" ry="138" fill="url(#dossier-seal-halo)" />
      <g fill="none" stroke="#D8B4FE"><circle cx="225" cy="140" r="113" strokeOpacity=".22" strokeDasharray="1 5" /><circle cx="225" cy="140" r="97" strokeOpacity=".36" /><circle cx="225" cy="140" r="78" strokeOpacity=".3" /><ellipse cx="225" cy="140" rx="188" ry="55" transform="rotate(-22 225 140)" strokeOpacity=".36" /><ellipse cx="225" cy="140" rx="171" ry="53" transform="rotate(31 225 140)" strokeOpacity=".23" />{ticks}</g>
      <g className="dossier-seal-sweep" fill="none"><path d="M225 43 A97 97 0 0 1 320 121" stroke="#F5F0FF" strokeWidth="2" filter="url(#dossier-seal-glow)" /><circle cx="320" cy="121" r="3" fill="#F5F0FF" filter="url(#dossier-seal-glow)" /><path d="M225 237 A97 97 0 0 1 129 154" stroke="#A78BFA" strokeWidth="1.5" /></g>
      <g className="dossier-seal-prism"><path d="M225 62 292 100 292 177 225 217 158 177 158 100Z" fill="#21182F" stroke="url(#dossier-seal-rim)" strokeWidth="1.4" /><path d="M225 62 292 100 225 139 158 100Z" fill="url(#dossier-seal-face)" stroke="#D8B4FE" strokeOpacity=".75" /><path d="M225 139 292 100 292 177 225 217Z" fill="#A78BFA" fillOpacity=".2" stroke="#D8B4FE" strokeOpacity=".5" /><path d="M158 100 225 139 225 217 158 177Z" fill="#D8B4FE" fillOpacity=".12" stroke="#D8B4FE" strokeOpacity=".5" /><path d="M196 117 225 100 254 117V151L225 169 196 151Z" fill="#21182F" stroke="#F5F0FF" strokeWidth="1.4" filter="url(#dossier-seal-glow)" /><text x="225" y="141" textAnchor="middle" dominantBaseline="central" className="dossier-seal-monogram">{companyInitials(companyName)}</text></g>
      <g fill="#D8B4FE" filter="url(#dossier-seal-glow)"><circle cx="69" cy="190" r="2" /><circle cx="365" cy="72" r="2.5" /><circle cx="339" cy="218" r="2" /></g>
    </svg>
    <span className="dossier-seal-note">DECORATIVE BRAND ELEMENT · NOT AN INTELLIGENCE SCORE</span>
  </div>
}
