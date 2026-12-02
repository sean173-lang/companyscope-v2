import { useEffect, useRef, useState } from 'react'
import { motion, useReducedMotion } from 'motion/react'

const legalJokes = ['Partner asks for a “quick” 40-page memo.', 'Time entry rejected: “0.1 is not a strategy.”', 'Your espresso has been billed as a disbursement.']

export default function SnakeEsqModal({ onClose }: { onClose: () => void }) {
  type Cell = { x: number; y: number }
  type Direction = 'up' | 'down' | 'left' | 'right'
  const size = 14
  const [snake, setSnake] = useState<Cell[]>([{ x: 5, y: 7 }, { x: 4, y: 7 }, { x: 3, y: 7 }])
  const [direction, setDirection] = useState<Direction>('right')
  const directionRef = useRef<Direction>('right')
  const [espresso, setEspresso] = useState<Cell>({ x: 9, y: 5 })
  const [partnerEmail, setPartnerEmail] = useState<Cell>({ x: 10, y: 10 })
  const [billables, setBillables] = useState(0)
  const [gameOver, setGameOver] = useState(false)
  const [paused, setPaused] = useState(false)
  const [ticks, setTicks] = useState(0)
  const [jokeIndex, setJokeIndex] = useState(0)
  const reducedMotion = useReducedMotion()
  const dialogRef = useRef<HTMLElement>(null)
  const closeAction = useRef(onClose)
  closeAction.current = onClose

  function turn(next: Direction) {
    const current = directionRef.current
    const reverses = (current === 'up' && next === 'down') || (current === 'down' && next === 'up') || (current === 'left' && next === 'right') || (current === 'right' && next === 'left')
    if (!reverses) {
      directionRef.current = next
      setDirection(next)
    }
  }

  function restart() {
    setSnake([{ x: 5, y: 7 }, { x: 4, y: 7 }, { x: 3, y: 7 }])
    directionRef.current = 'right'
    setDirection('right')
    setEspresso({ x: 9, y: 5 })
    setPartnerEmail({ x: 10, y: 10 })
    setBillables(0)
    setTicks(0)
    setGameOver(false)
    setPaused(false)
  }

  useEffect(() => {
    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const closeButton = dialogRef.current?.querySelector<HTMLButtonElement>('[data-dialog-close]')
    closeButton?.focus()
    const onKey = (event: KeyboardEvent) => {
      const map: Record<string, Direction> = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' }
      if (map[event.key]) { event.preventDefault(); turn(map[event.key]) }
      if (event.key === 'Escape') { event.preventDefault(); closeAction.current() }
      if (event.key === 'Tab' && dialogRef.current) {
        const focusable = [...dialogRef.current.querySelectorAll<HTMLElement>('button:not([disabled]), [href], [tabindex]:not([tabindex="-1"])')]
        const first = focusable[0]
        const last = focusable[focusable.length - 1]
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
      }
    }
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      previousFocus?.focus()
    }
  }, [])

  useEffect(() => {
    if (ticks > 0 && ticks % 18 === 0) {
      setJokeIndex((current) => {
        const choices = legalJokes.map((_joke, index) => index).filter((index) => index !== current)
        return choices[Math.floor(Math.random() * choices.length)]
      })
    }
  }, [ticks])

  useEffect(() => {
    if (gameOver || paused) return
    const timer = window.setInterval(() => {
      setTicks((current) => current + 1)
      setBillables((current) => current + 0.01)
      setSnake((current) => {
        const head = current[0]
        const vector: Record<Direction, Cell> = {
          up: { x: 0, y: -1 }, down: { x: 0, y: 1 }, left: { x: -1, y: 0 }, right: { x: 1, y: 0 },
        }
        const step = vector[directionRef.current]
        const next = { x: head.x + step.x, y: head.y + step.y }
        const ate = next.x === espresso.x && next.y === espresso.y
        const collisionBody = ate ? current : current.slice(0, -1)
        const hitsSelf = collisionBody.some((cell) => cell.x === next.x && cell.y === next.y)
        if (next.x < 0 || next.y < 0 || next.x >= size || next.y >= size || hitsSelf || (next.x === partnerEmail.x && next.y === partnerEmail.y)) {
          setGameOver(true)
          return current
        }
        if (ate) {
          setBillables((value) => value + 0.2)
          let nextEspresso: Cell
          do { nextEspresso = { x: Math.floor(Math.random() * size), y: Math.floor(Math.random() * size) } }
          while (current.some((cell) => cell.x === nextEspresso.x && cell.y === nextEspresso.y) || (nextEspresso.x === partnerEmail.x && nextEspresso.y === partnerEmail.y))
          setEspresso(nextEspresso)
          let nextPartner: Cell
          do { nextPartner = { x: Math.floor(Math.random() * size), y: Math.floor(Math.random() * size) } }
          while (current.some((cell) => cell.x === nextPartner.x && cell.y === nextPartner.y) || (nextPartner.x === nextEspresso.x && nextPartner.y === nextEspresso.y))
          setPartnerEmail(nextPartner)
        }
        return [next, ...current].slice(0, current.length + (ate ? 1 : 0))
      })
    }, reducedMotion ? 200 : 150)
    return () => window.clearInterval(timer)
  }, [espresso, gameOver, partnerEmail, paused, reducedMotion])
  const career = billables >= 8 ? 'Equity Partner' : billables >= 4 ? 'Senior Associate' : billables >= 1 ? 'Associate' : 'Summer Associate'

  return (
    <div className="snake-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
      <motion.section ref={dialogRef} className="snake-modal" role="dialog" aria-modal="true" aria-labelledby="snake-title" initial={reducedMotion ? false : { opacity: 0, y: 8, scale: 0.985 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ duration: reducedMotion ? 0 : 0.18 }}>
        <div className="snake-header"><div><span className="cs-kicker">OPTIONAL WAITING ROOM MINI-GAME</span><h2 id="snake-title">SNAKE, ESQ. <em>— The Billable Hour</em></h2></div><button className="cs-quiet-button" data-dialog-close onClick={onClose}>Return to research</button></div>
        <p>Collect espresso. Avoid the partner’s urgent emails. Your research continues in the background.</p>
        <div className="snake-score"><span>Billable hours <strong>{billables.toFixed(1)}</strong></span><span>Career <strong>{career}</strong></span><span>Game days <strong>{ticks}</strong></span></div>
        <div className="snake-board" role="img" aria-label="Snake game board. Use the arrow keys or controls below. Collect espresso and avoid the partner email.">
          {Array.from({ length: size * size }, (_, index) => {
            const cell = { x: index % size, y: Math.floor(index / size) }
            const isHead = snake[0]?.x === cell.x && snake[0]?.y === cell.y
            const isSnake = snake.some((point) => point.x === cell.x && point.y === cell.y)
            const isEspresso = espresso.x === cell.x && espresso.y === cell.y
            const isEmail = partnerEmail.x === cell.x && partnerEmail.y === cell.y
            return <span aria-hidden="true" className={`snake-cell${isSnake ? ' filled' : ''}${isHead ? ' snake-head' : ''}${isEspresso ? ' espresso' : ''}${isEmail ? ' partner-email' : ''}`} key={index}>{isEspresso ? '☕' : isEmail ? '!' : ''}</span>
          })}
        </div>
        <div className="snake-joke" aria-live="polite">{gameOver ? 'The partner found a typo in your time entry. The research continues.' : legalJokes[jokeIndex]}</div>
        <div className="snake-controls"><button onClick={() => turn('left')} aria-label="Turn left">←</button><button onClick={() => turn('up')} aria-label="Turn up">↑</button><button onClick={() => turn('down')} aria-label="Turn down">↓</button><button onClick={() => turn('right')} aria-label="Turn right">→</button></div>
        <div className="snake-actions"><button className="cs-quiet-button" onClick={() => setPaused((value) => !value)}>{paused ? 'Resume' : 'Pause'}</button><button className="cs-quiet-button" onClick={restart}>Restart</button></div>
        {paused && <div className="snake-joke" role="status">Paused. The partner is waiting on your time entry.</div>}
        <small>Keyboard arrows or touch controls · game score is temporary and is not saved. Direction: {direction}.</small>
      </motion.section>
    </div>
  )
}
