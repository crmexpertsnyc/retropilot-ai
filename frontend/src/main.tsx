import { StrictMode, Suspense, lazy, useEffect, useState } from 'react'
import type { ComponentType } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import './styles.css'
import { Opening } from './opening/Opening'
import { Layout } from './components/Layout'
import { ToastProvider, useToast } from './components/Toasts'
import { setInputErrorHandler } from './controllers/inputQueue'
import { LiveProvider } from './hooks/useLive'
import { Dashboard } from './pages/Dashboard'
import { introDue } from './services/intro'
import { look } from './services/look'
import { startSurface } from './services/surface'
import { AuthGate } from './components/SignIn'
import { BROWSER_PLAY } from './edition'
import { BrowserPlaySetup } from './components/BrowserPlaySetup'
import { api } from './services/api'
import './services/install'
import { startClicks } from './services/clicks'

/** A page is loaded when it is opened, so a visit holds only the pages it used. */
const page = <K extends string>(load: () => Promise<Record<K, ComponentType>>, name: K) => lazy(() => load().then((m) => ({ default: m[name] })))
const Library = page(() => import('./pages/Library'), 'Library')
const PlaylistsPage = page(() => import('./pages/PlaylistsPage'), 'PlaylistsPage')
const NewsPage = page(() => import('./pages/NewsPage'), 'NewsPage')
const ShopPage = page(() => import('./pages/ShopPage'), 'ShopPage')
const StorePage = page(() => import('./pages/StorePage'), 'StorePage')
const DirectoryPage = page(() => import('./pages/DirectoryPage'), 'DirectoryPage')
const RepairPage = page(() => import('./pages/RepairPage'), 'RepairPage')
const CollectionPage = page(() => import('./pages/CollectionPage'), 'CollectionPage')
const JukeboxPage = page(() => import('./pages/JukeboxPage'), 'JukeboxPage')
const MagazinesPage = page(() => import('./pages/MagazinesPage'), 'MagazinesPage')
const EventsPage = page(() => import('./pages/EventsPage'), 'EventsPage')
const BbsPage = page(() => import('./pages/BbsPage'), 'BbsPage')
const ArcadePage = page(() => import('./arcade/ArcadePage'), 'ArcadePage')
const ToysPage = page(() => import('./toys/ToysPage'), 'ToysPage')
const HandbookPage = page(() => import('./handbook/HandbookPage'), 'HandbookPage')
const BbsTerminal = page(() => import('./pages/BbsTerminal'), 'BbsTerminal')
const TvMode = page(() => import('./pages/TvMode'), 'TvMode')
const NetplayGuest = page(() => import('./pages/NetplayGuest'), 'NetplayGuest')
const CompatPage = page(() => import('./pages/CompatPage'), 'CompatPage')
const GameDetail = page(() => import('./pages/GameDetail'), 'GameDetail')
const ControllerPage = page(() => import('./pages/ControllerPage'), 'ControllerPage')
const MenuPage = page(() => import('./pages/MenuPage'), 'MenuPage')
const StreamPage = page(() => import('./pages/StreamPage'), 'StreamPage')
const DesktopPage = page(() => import('./pages/DesktopPage'), 'DesktopPage')
const DevicesPage = page(() => import('./pages/DevicesPage'), 'DevicesPage')
const FilesPage = page(() => import('./pages/FilesPage'), 'FilesPage')
const OldDisksPage = page(() => import('./pages/OldDisksPage'), 'OldDisksPage')
const CollectPage = page(() => import('./pages/CollectPage'), 'CollectPage')
const SyncPage = page(() => import('./pages/SyncPage'), 'SyncPage')
const FinderPage = page(() => import('./pages/FinderPage'), 'FinderPage')
const StickPage = page(() => import('./pages/StickPage'), 'StickPage')
const TidyPage = page(() => import('./pages/TidyPage'), 'TidyPage')
const YearsPage = page(() => import('./pages/YearsPage'), 'YearsPage')
const GameStudioPage = page(() => import('./pages/GameStudioPage'), 'GameStudioPage')
const OnC64Page = page(() => import('./pages/OnC64Page'), 'OnC64Page')
const WebGamePage = page(() => import('./pages/WebGamePage'), 'WebGamePage')
const StudioPage = page(() => import('./pages/StudioPage'), 'StudioPage')
const WelcomePage = page(() => import('./pages/WelcomePage'), 'WelcomePage')
const SettingsPage = page(() => import('./pages/SettingsPage'), 'SettingsPage')
const Troubleshooting = page(() => import('./pages/Troubleshooting'), 'Troubleshooting')
const Assembly64Page = page(() => import('./pages/Assembly64Page'), 'Assembly64Page')
const CatalogPage = page(() => import('./pages/CatalogPage'), 'CatalogPage')
const SetupWizard = page(() => import('./pages/SetupWizard'), 'SetupWizard')
const StreamView = page(() => import('./pages/StreamView'), 'StreamView')
const PlayPage = page(() => import('./pages/AmigaPage'), 'PlayPage')
const AmigaGamesPage = page(() => import('./pages/AmigaGamesPage'), 'AmigaGamesPage')
const EmulatorPicker = page(() => import('./pages/EmulatorPicker'), 'EmulatorPicker')
const GalleryPage = page(() => import('./pages/GalleryPage'), 'GalleryPage')

// After an update the page files have new names: a tab that is still open then loads the new version, once.
window.addEventListener('vite:preloadError', (e) => {
  try {
    if (Date.now() - Number(sessionStorage.getItem('c64.reloaded') || 0) < 20000) return
    sessionStorage.setItem('c64.reloaded', String(Date.now()))
  } catch { return }
  e.preventDefault()
  window.location.reload()
})

function FirstRunGate({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<'loading' | 'setup' | 'ready'>('loading')
  const location = useLocation()
  useEffect(() => {
    api.health()
      .then((h) => setState(h.setupComplete || h.simulated && h.connected ? 'ready' : 'setup'))
      .catch(() => setState('ready'))
  }, [])
  if (state === 'loading') return null
  if (state === 'setup' && !['/setup', '/welcome'].includes(location.pathname)) return <Navigate to={introDue() ? '/welcome' : '/setup'} replace />
  return <>{children}</>
}

/** Home, or on the first page of a visit: the introduction (once per device) or the page chosen in Settings, Look. */
function Front() {
  const [to] = useState(() => {
    if (introDue()) return '/welcome'
    try {
      if (sessionStorage.getItem('c64.started')) return '/'
      sessionStorage.setItem('c64.started', '1')
    } catch { return '/' }
    return look().start
  })
  return to === '/' ? <Dashboard /> : <Navigate to={to} replace />
}

function InputErrors() {
  const toast = useToast()
  useEffect(() => setInputErrorHandler((m) => toast(m, 'error')), [toast])
  return null
}

void startSurface().then(() => createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Opening />
    <ToastProvider>
      <AuthGate>
      <LiveProvider>
        <InputErrors />
        <BrowserRouter>
          <FirstRunGate>
            <Suspense fallback={null}>
            <Routes>
              <Route path="/welcome" element={<WelcomePage />} />
              <Route path="/setup" element={<SetupWizard />} />
              <Route path="/stream-view" element={<StreamView />} />
              <Route path="/desktop" element={<DesktopPage />} />
              <Route path="/tv" element={<TvMode />} />
              <Route path="/netplay/:code" element={<NetplayGuest />} />
              <Route element={<Layout />}>
                <Route index element={<Front />} />
                <Route path="library" element={<Library />} />
                <Route path="arcade" element={<ArcadePage />} />
                <Route path="toys" element={<ToysPage />} />
                <Route path="handbook" element={<HandbookPage />} />
                <Route path="catalog" element={<CatalogPage />} />
                <Route path="emulate" element={BROWSER_PLAY ? <EmulatorPicker /> : <BrowserPlaySetup />} />
                <Route path="emulate/:id" element={<PlayPage />} />
                <Route path="gallery" element={<GalleryPage />} />
                <Route path="games/:id" element={<GameDetail />} />
                <Route path="playlists" element={<PlaylistsPage />} />
                <Route path="news" element={<NewsPage />} />
                <Route path="shop" element={<ShopPage />} />
                <Route path="amiga-games" element={<AmigaGamesPage />} />
                <Route path="store" element={<StorePage />} />
                <Route path="directory" element={<DirectoryPage />} />
                <Route path="repair" element={<RepairPage />} />
                <Route path="collection" element={<CollectionPage />} />
                <Route path="jukebox" element={<JukeboxPage />} />
                <Route path="magazines" element={<MagazinesPage />} />
                <Route path="events" element={<EventsPage />} />
                <Route path="bbs" element={<BbsPage />} />
                <Route path="bbs/:id/terminal" element={<BbsTerminal />} />
                <Route path="compatibility" element={<CompatPage />} />
                <Route path="playlists/:id" element={<PlaylistsPage />} />
                <Route path="controller" element={<ControllerPage />} />
                <Route path="menu" element={<MenuPage />} />
                <Route path="stream" element={<StreamPage />} />
                <Route path="devices" element={<DevicesPage />} />
                <Route path="files" element={<FilesPage />} />
                <Route path="files/old-disks" element={<OldDisksPage />} />
                <Route path="downloads" element={<CollectPage />} />
                <Route path="sync" element={<SyncPage />} />
                <Route path="on-this-pc" element={<FinderPage />} />
                <Route path="stick" element={<StickPage />} />
                <Route path="tidy" element={<TidyPage />} />
                <Route path="years" element={<YearsPage />} />
                <Route path="studio" element={<StudioPage />} />
                <Route path="game-studio" element={<GameStudioPage />} />
                <Route path="game-studio/web/:id" element={<WebGamePage />} />
                <Route path="play-on-c64/:id" element={<OnC64Page />} />
                <Route path="settings" element={<SettingsPage />} />
                <Route path="troubleshooting" element={<Troubleshooting />} />
                <Route path="assembly64" element={<Assembly64Page />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Route>
            </Routes>
            </Suspense>
          </FirstRunGate>
        </BrowserRouter>
      </LiveProvider>
      </AuthGate>
    </ToastProvider>
  </StrictMode>,
))

startClicks()

// Installable as an app (needs a secure address: https or localhost). The worker caches nothing.
if ('serviceWorker' in navigator && window.isSecureContext && location.port !== '5173') { // not on the Vite dev server
  window.addEventListener('load', () => { navigator.serviceWorker.register('/sw.js').catch(() => {}) })
}
