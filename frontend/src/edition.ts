/// <reference types="vite/client" />
/**
 * Which edition this web UI was built for. The normal build sets nothing; the Windows installer build
 * (packaging/windows/build.ps1) sets VITE_APP_NAME.
 *
 * Nothing that is published has the emulator inside, because VICE contains the C64's ROMs. A person adds it with one button
 * (BrowserPlaySetup). The server says so in the page (backend/app/main.py): window.browserPlay is 'missing' or 'added'. It is
 * not set when the emulator is part of the build, as on a computer that built the web UI itself. While it is missing,
 * "Play in browser" opens that button, and lesser mentions are hidden.
 */
const env = import.meta.env as Record<string, string | undefined>
const player = typeof window === 'undefined' ? undefined : (window as { browserPlay?: 'missing' | 'added' }).browserPlay

export const APP_NAME = env.VITE_APP_NAME || 'RetroPilot AI'
export const CUSTOM_NAME = !!env.VITE_APP_NAME
/** The emulator isn't inside, so a person adds it and can remove it. */
export const BROWSER_PLAY_OPTIONAL = !!player
export const BROWSER_PLAY = player !== 'missing'
