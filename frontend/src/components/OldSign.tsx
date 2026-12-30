import { useLegacy } from '../services/look'

/** A sign that only the old version has (Settings, Look, Interface). */
export const OldSign = ({ s }: { s: string }) => (useLegacy() ? <span aria-hidden>{s} </span> : null)
