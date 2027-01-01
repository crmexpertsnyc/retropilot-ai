export type RightsTag = 'owned' | 'freeware' | 'buy' | 'link'
export interface Rights {
  tag: RightsTag; label: string; why: string | null; auto: boolean
  proof: { url?: string | null; quote?: string; holder?: string; checked?: string; file?: string } | null
}
export const RIGHTS: Record<RightsTag, { label: string; tip: string }> = {
  owned: { label: 'Owned by me', tip: 'Your own copy.' },
  freeware: { label: 'Freeware/licensed', tip: 'The rights holder allows it. The proof is kept with the game.' },
  buy: { label: 'Buy', tip: 'It is for sale at its maker or publisher.' },
  link: { label: 'Link only', tip: 'The rights are not known, so the app only links to it.' },
}
export const PLATFORMS = { c64: 'Commodore 64', amiga: 'Amiga' } as const
export type Platform = keyof typeof PLATFORMS
export const isRights = (v: string | null): v is RightsTag => !!v && Object.hasOwn(RIGHTS, v)
export const isPlatform = (v: string | null): v is Platform => !!v && Object.hasOwn(PLATFORMS, v)

export interface AmigaItem {
  id: string; source: 'coffer' | 'itch' | 'shops'; title: string; url: string; image: string | null; maker: string; text: string
  year: number | null; price: number | null; currency: string | null; published: string | null; rights: Rights; gameId: number | null
}
export interface AmigaList { items: AmigaItem[]; sources: Record<string, string>; checkedAt: string | null; error: string | null; loading: boolean }

export function filterAmiga(items: AmigaItem[], f: { q: string; source: string; rights: string }): AmigaItem[] {
  const words = f.q.toLowerCase().split(/\s+/).filter(Boolean)
  return items.filter((i) => (!f.source || i.source === f.source) && (!f.rights || i.rights.tag === f.rights)
    && words.every((w) => `${i.title} ${i.maker}`.toLowerCase().includes(w)))
}
/** What the button on a title does. Only proven freeware is downloaded by the app itself. */
export function wayToGet(i: Pick<AmigaItem, 'gameId' | 'rights' | 'url'>): 'play' | 'add' | 'itch' | 'buy' | 'open' {
  if (i.gameId) return 'play'
  if (i.rights.tag === 'freeware') return 'add'
  if (i.rights.tag === 'buy') return 'buy'
  return /^https:\/\/[a-z0-9-]+\.itch\.io\//i.test(i.url) ? 'itch' : 'open'
}
