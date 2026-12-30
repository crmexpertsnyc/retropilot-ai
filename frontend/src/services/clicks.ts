import { beep } from '../arcade/beep'
import { roomy } from '../scene/scene'
import { look } from './look'

/** Settings, Look, Button sounds: a short tick for each button and link. Games and the C64's own pages stay out of it. */
export function startClicks(): void {
  document.addEventListener('click', (e) => {
    if (look().ui === 'legacy' || look().clicks !== 'on' || !roomy(window.location.pathname)) return
    const el = (e.target as Element | null)?.closest?.('button, a[href], summary, select, input[type=checkbox], input[type=radio]')
    if (el && !el.closest('.cabinet')) beep('tick')
  }, true)
}
