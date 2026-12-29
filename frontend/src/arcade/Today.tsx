import { Link } from 'react-router-dom'
import { Card } from '../components/common'
import { GAMES } from './games'
import { kept } from './kept'
import { dailyOf, dayOf, streakOf } from './medals'
import { Still } from './Still'

export const days = (n: number) => `${n} ${n === 1 ? 'day' : 'days'} in a row`

/** The game of the day, on Home and in the arcade. */
export function TodaysGame() {
  const day = dayOf(), { id, goal } = dailyOf(day), game = GAMES.find((g) => g.id === id)!, { daily } = kept(), won = daily.won === day, streak = streakOf(daily, day)
  return (
    <Card title="Game of the day" actions={streak > 0 ? <span className="muted small">{days(streak)}</span> : undefined}>
      <div className="today">
        <Link to="/arcade?daily=1" tabIndex={-1} aria-hidden><Still game={game} /></Link>
        <div><strong>{game.name}</strong><p>{won ? `Done: ${daily.best} points. A new game comes tomorrow.` : `Reach ${goal} points today.${daily.day === day && daily.best ? ` So far: ${daily.best}.` : ''}`}</p>
          <Link className={`btn ${won ? '' : 'btn-primary'}`} to="/arcade?daily=1">{won ? 'Play again' : 'Play'}</Link></div>
      </div>
    </Card>)
}
