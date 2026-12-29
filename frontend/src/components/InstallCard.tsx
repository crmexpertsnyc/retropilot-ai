import { APP_NAME } from '../edition'
import { isApp, useInstall } from '../services/install'
import { Card } from './common'

/** An icon on the desktop and a window of its own, for browsers that can do that. */
export function InstallCard() {
  const install = useInstall()
  return (
    <Card title="An icon on this computer" actions={install && <button className="btn btn-primary btn-sm" onClick={() => void install()}>Install as an app</button>}>
      <p className="small">{isApp() ? `You are using ${APP_NAME} as an app now.`
        : install ? `${APP_NAME} gets an icon in your Start menu and a window of its own, so there is no address to remember.`
          : `Chrome and Edge can give ${APP_NAME} an icon and a window of its own. On the PC it runs on, open http://localhost:${window.location.port || 80} there and look for the install icon at the end of the address bar. If you see none, it may be installed already.`}</p>
    </Card>
  )
}
