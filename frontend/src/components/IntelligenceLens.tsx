import { useEffect, useRef, type PointerEvent } from 'react'
import { useReducedMotion } from 'motion/react'

const lensArtwork = `<svg viewBox="0 0 500 340" preserveAspectRatio="xMidYMid meet"><defs><radialGradient id="halo"><stop offset="0" stop-color="#ad68fb" stop-opacity=".35"/><stop offset=".48" stop-color="#a24df7" stop-opacity=".18"/><stop offset="1" stop-color="#5e21ad" stop-opacity="0"/></radialGradient><linearGradient id="rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f9d6ff"/><stop offset=".35" stop-color="#a86df5"/><stop offset=".65" stop-color="#493384"/><stop offset="1" stop-color="#a6d9fc"/></linearGradient><radialGradient id="ball" cx="35%" cy="28%" r="80%"><stop offset="0" stop-color="#e1bcff" stop-opacity=".8"/><stop offset=".28" stop-color="#9765db" stop-opacity=".38"/><stop offset=".65" stop-color="#342052" stop-opacity=".78"/><stop offset="1" stop-color="#090716"/></radialGradient><linearGradient id="crystal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff0ff" stop-opacity=".98"/><stop offset=".32" stop-color="#b88bfc" stop-opacity=".76"/><stop offset=".66" stop-color="#6c49ad" stop-opacity=".55"/><stop offset="1" stop-color="#d9c2ff" stop-opacity=".9"/></linearGradient><filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="5" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><ellipse cx="250" cy="170" rx="235" ry="168" fill="url(#halo)"/><g stroke="#bb98ff" fill="none"><circle cx="250" cy="170" r="148" stroke-opacity=".17" stroke-dasharray="1 6" stroke-width="2"/><circle cx="250" cy="170" r="133" stroke-opacity=".25"/><circle cx="250" cy="170" r="111" stroke-opacity=".18"/><path d="M250 13V38M250 302V327M92 170H116M384 170H409" stroke-opacity=".7"/><g id="ticks"></g></g><g transform="translate(250 170) rotate(-23)"><ellipse rx="203" ry="72" fill="none" stroke="url(#rim)" stroke-opacity=".65"/><ellipse rx="177" ry="55" fill="none" stroke="#c5a5fc" stroke-opacity=".37" stroke-dasharray="2 5"/><ellipse rx="153" ry="42" fill="none" stroke="#c5a5fc" stroke-opacity=".25"/><path d="M-192-23 A203 72 0 0 1 -47-70" fill="none" stroke="#ead0ff" stroke-width="2" filter="url(#glow)"/></g><g transform="translate(250 170) rotate(34)"><ellipse rx="188" ry="62" fill="none" stroke="#ceadff" stroke-opacity=".3"/><ellipse rx="170" ry="44" fill="none" stroke="#c2b9ff" stroke-opacity=".2" stroke-dasharray="3 5"/></g><g class="core"><circle cx="250" cy="170" r="103" fill="url(#ball)" stroke="url(#rim)" stroke-width="1.5"/><g id="sphere-grid" stroke="#d5b2ff" fill="none" stroke-opacity=".19"></g><circle cx="250" cy="170" r="100" fill="none" stroke="#f1d5ff" stroke-opacity=".25"/><g transform="translate(250 170)" filter="url(#glow)"><path d="M0-62 57-30 57 30 0 62-57 30-57-30Z" fill="#25183f" stroke="#e8c7ff" stroke-width="1.2"/><path d="M0-62 57-30 0 4-57-30Z" fill="url(#crystal)"/><path d="M0 4 57-30 57 30 0 62Z" fill="#7951b4" fill-opacity=".68"/><path d="M-57-30 0 4 0 62-57 30Z" fill="#bb95f4" fill-opacity=".72"/><path d="M0-62 57-30 57 30 0 62-57 30-57-30ZM-57-30 0 4 57-30M0 4V62M-28-46 28-14 28 46" fill="none" stroke="#f4dfff" stroke-width="1.15"/><circle cx="0" cy="4" r="2.5" fill="#fff"/></g></g><g class="orbit-sweep" fill="none"><path d="M250 37A133 133 0 0 1 381 150" stroke="#e7caff" stroke-width="2.7" stroke-linecap="round" filter="url(#glow)"/><path d="M250 303A133 133 0 0 1 118 181" stroke="#9f88fd" stroke-width="1.6" stroke-linecap="round" opacity=".8"/><circle cx="381" cy="150" r="3" fill="#fff" filter="url(#glow)"/></g><g fill="#f0d5ff" filter="url(#glow)"><circle class="spark" cx="70" cy="223" r="3"/><circle class="spark" cx="400" cy="77" r="3.5"/><circle class="spark" cx="373" cy="270" r="2.5"/><circle class="spark" cx="128" cy="73" r="2"/><circle class="spark" cx="439" cy="189" r="2"/></g><g fill="#a99abb" font-family="monospace" font-size="8" letter-spacing="1"><text x="33" y="154">LENS / 01</text><text x="395" y="163">ENTITY</text><text x="214" y="23">SCOPE</text></g></svg>`

export function IntelligenceLens({ savedCount }: { savedCount: number }) {
  const lensRef = useRef<HTMLDivElement>(null)
  const reducedMotion = useReducedMotion()

  useEffect(() => {
    const host = lensRef.current
    if (!host) return
    const svg = host.querySelector('svg')
    const ticks = svg?.querySelector('#ticks')
    const sphereGrid = svg?.querySelector('#sphere-grid')
    if (!svg || !ticks || !sphereGrid || ticks.childElementCount) return
    const namespace = 'http://www.w3.org/2000/svg'
    for (let index = 0; index < 80; index += 1) {
      const angle = index * Math.PI / 40
      const radius = index % 5 === 0 ? 141 : 144
      const line = document.createElementNS(namespace, 'line')
      line.setAttribute('x1', String(250 + Math.cos(angle) * radius))
      line.setAttribute('y1', String(170 + Math.sin(angle) * radius))
      line.setAttribute('x2', String(250 + Math.cos(angle) * 148))
      line.setAttribute('y2', String(170 + Math.sin(angle) * 148))
      line.setAttribute('stroke-opacity', index % 5 === 0 ? '.6' : '.19')
      ticks.append(line)
    }
    for (const radius of [25, 50, 75]) {
      for (const vertical of [false, true]) {
        const ellipse = document.createElementNS(namespace, 'ellipse')
        ellipse.setAttribute('cx', '250')
        ellipse.setAttribute('cy', '170')
        ellipse.setAttribute('rx', vertical ? '103' : String(radius))
        ellipse.setAttribute('ry', vertical ? String(radius) : '103')
        sphereGrid.append(ellipse)
      }
    }
  }, [])

  function moveLens(event: PointerEvent<HTMLDivElement>) {
    if (reducedMotion) return
    const bounds = event.currentTarget.getBoundingClientRect()
    event.currentTarget.style.setProperty('--px', `${((event.clientX - bounds.left) / bounds.width - .5) * 16}px`)
    event.currentTarget.style.setProperty('--py', `${((event.clientY - bounds.top) / bounds.height - .5) * 12}px`)
  }

  function resetLens(event: PointerEvent<HTMLDivElement>) {
    event.currentTarget.style.setProperty('--px', '0px')
    event.currentTarget.style.setProperty('--py', '0px')
  }

  return <div ref={lensRef} className="lens" role="img" aria-label="Decorative Intelligence Lens illustration. It does not indicate active research." onPointerMove={moveLens} onPointerLeave={resetLens}>
    <div className="lens-art" dangerouslySetInnerHTML={{ __html: lensArtwork }} />
    <div className="lens-label">SIGNATURE / <b>INTELLIGENCE LENS</b><br />Illustrative visual</div>
    <div className="lens-tag"><b>{String(savedCount).padStart(2, '0')}</b><span>Saved dossiers<small>Workspace archive</small></span></div>
    <div className="lens-foot">CORPORATE INTELLIGENCE / 002</div>
  </div>
}
