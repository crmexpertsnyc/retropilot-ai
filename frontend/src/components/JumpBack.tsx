import { useState } from 'react'
import { Link } from 'react-router-dom'
import { recent } from '../services/recent'
import { PixelIcon } from './PixelIcon'
import { ICONS, PAGES } from './SideNav'

/** The pages opened last, on Home. */
export function JumpBack() {
  const [pages] = useState(() => recent().flatMap((to) => PAGES.filter((p) => p.to === to)))
  if (pages.length < 2) return null
  return (
    <nav className="jump-back" aria-label="Opened last"><span>Opened last</span>
      {pages.map((p) => <Link key={p.to} className="btn btn-sm" to={p.to}><PixelIcon name={ICONS[p.to] ?? 'star'} size={14} />{p.label}</Link>)}</nav>)
}
