import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Card } from '../components/common'
import { QUESTIONS, questionOf, shuffled } from './facts'
import type { Question } from './facts'
import './handbook.css'

const today = () => Math.floor((Date.now() - new Date().getTimezoneOffset() * 60000) / 86400000)

export function Ask({ q, seed, onAnswer }: { q: Question; seed: number; onAnswer?: (right: boolean) => void }) {
  const [said, setSaid] = useState<string | null>(null)
  return (
    <div className="quiz">
      <p className="quiz-ask">{q.ask}</p>
      <div className="quiz-answers">{shuffled(q, seed).map((a) => {
        const right = a === q.answers[0]
        return <button key={a} className={`btn ${said && right ? 'quiz-right' : said === a ? 'quiz-wrong' : ''}`} disabled={!!said} onClick={() => { setSaid(a); onAnswer?.(right) }}>
          {a}{said && right ? ' ✓' : said === a ? ' ✗' : ''}</button>
      })}</div>
      <p role="status" className="quiz-why">{said && <><strong>{said === q.answers[0] ? 'Right.' : `No, it's “${q.answers[0]}”.`}</strong> {q.why}</>}</p>
    </div>
  )
}

/** Ten questions, a new mix each time. */
export function Quiz() {
  const [round, setRound] = useState(() => Math.floor(Math.random() * 1000))
  const [at, setAt] = useState(0)
  const [points, setPoints] = useState(0)
  const [said, setSaid] = useState(false)
  const list = Array.from({ length: 10 }, (_, i) => QUESTIONS[(round + i * 7) % QUESTIONS.length])
  if (at >= list.length) return (
    <Card title="Quiz"><p className="quiz-ask">{points} of {list.length} right.{points === list.length ? ' You know your C64.' : ''}</p>
      <button className="btn btn-primary" onClick={() => { setRound(round + 3); setAt(0); setPoints(0); setSaid(false) }}>Play again</button></Card>)
  return (
    <Card title="Quiz" actions={<span className="muted small">Question {at + 1} of {list.length}, {points} right</span>}>
      <Ask key={`${round}-${at}`} q={list[at]} seed={round + at} onAnswer={(right) => { setSaid(true); if (right) setPoints(points + 1) }} />
      <button className="btn" disabled={!said} onClick={() => { setAt(at + 1); setSaid(false) }}>{at + 1 < list.length ? 'Next question' : 'Show the result'}</button>
    </Card>)
}

/** On Home: a question a day, and the places to play and tinker. */
export function SomethingToDo() {
  return (
    <Card title="Something to do" className="home-fun">
      <div className="fun">
        <div><h3>Question of the day</h3><Ask q={questionOf(today())} seed={today()} /></div>
        <ul>
          <li><Link to="/arcade">Arcade</Link><span className="muted small">Eight small games, and Super CRM Brothers</span></li>
          <li><Link to="/toys">Toy box</Link><span className="muted small">Make a tune, a PETSCII picture, a title or a maze</span></li>
          <li><Link to="/handbook">C64 handbook</Link><span className="muted small">Commands, keys, colours, history and a quiz</span></li>
          <li><Link to="/game-studio">Game Studio</Link><span className="muted small">Make a game for the real C64</span></li>
        </ul>
      </div>
    </Card>
  )
}
