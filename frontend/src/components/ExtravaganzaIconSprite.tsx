export function ExtravaganzaIconSprite() {
  return <svg className="xg-svg-defs" width="0" height="0" style={{ position: 'absolute' }} aria-hidden="true" focusable="false"><defs>
    <symbol id="logo" viewBox="0 0 32 32"><path d="M16 3 28 10v12L16 29 4 22V10zM4 10l12 7 12-7M16 17v12M10 6.5l12 7v12" /></symbol>
    <symbol id="home" viewBox="0 0 24 24"><rect x="3" y="3" width="8" height="8" rx="2" /><rect x="13" y="3" width="8" height="8" rx="2" /><rect x="3" y="13" width="8" height="8" rx="2" /><rect x="13" y="13" width="8" height="8" rx="2" /></symbol>
    <symbol id="folder" viewBox="0 0 24 24"><path d="M3 7h7l2 3h9v10H3zM3 7V4h7l2 3h9" /></symbol>
    <symbol id="chart" viewBox="0 0 24 24"><path d="M3 3v18h18M7 16v-4m5 4V8m5 8V5" /></symbol>
    <symbol id="plug" viewBox="0 0 24 24"><path d="M8 3v5m8-5v5M5 8h14v4a7 7 0 0 1-14 0zM12 19v3" /></symbol>
    <symbol id="game" viewBox="0 0 24 24"><path d="M6 7h12c2 0 4 5 4 8s-2 4-4 2l-3-3H9l-3 3c-2 2-4 1-4-2s2-8 4-8zM7 9v5M4.5 11.5h5m7-1h.01m3 2h.01" /></symbol>
    <symbol id="icon-search" viewBox="0 0 24 24"><circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 5 5" /></symbol>
    <symbol id="arrow" viewBox="0 0 24 24"><path d="M4 12h15m-6-6 6 6-6 6" /></symbol>
    <symbol id="external" viewBox="0 0 24 24"><path d="M8 5h11v11M19 5 5 19" /></symbol>
    <symbol id="clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l4 2" /></symbol>
    <symbol id="check" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" /><path d="m8 12 3 3 5-6" /></symbol>
    <symbol id="shield" viewBox="0 0 24 24"><path d="m12 3 8 3v6c0 4-4 7-8 9-4-2-8-5-8-9V6zM9 12l2 2 4-4" /></symbol>
    <symbol id="icon-close" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18" /></symbol>
  </defs></svg>
}

export function ExtravaganzaIcon({ name, className = 'icon' }: { name: string; className?: string }) {
  return <svg className={className} aria-hidden="true" focusable="false"><use href={`#${name}`} /></svg>
}
