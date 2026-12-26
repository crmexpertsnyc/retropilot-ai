/// <reference types="vite/client" />
/**
 * Which edition this web UI was built for. The normal build sets nothing. The Windows installer build
 * (packaging/windows/build.ps1) sets VITE_APP_NAME and VITE_BROWSER_PLAY=off: that edition ships without the
 * emulator. A person can add it there with one button (BrowserPlaySetup); the server then marks the page
 * (backend/app/main.py). Until then "Play in browser" opens that button, and lesser mentions are hidden.
 */
const env = import.meta.env as Record<string, string | undefined>

export const APP_NAME = env.VITE_APP_NAME || 'RetroPilot AI'
export const CUSTOM_NAME = !!env.VITE_APP_NAME
/** This build has no emulator inside, so it is added (and can be removed) by a person. */
export const BROWSER_PLAY_OPTIONAL = env.VITE_BROWSER_PLAY === 'off'
export const BROWSER_PLAY = !BROWSER_PLAY_OPTIONAL || !!(window as { browserPlayAdded?: boolean }).browserPlayAdded
