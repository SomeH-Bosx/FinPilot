import { PropsWithChildren } from 'react'
import { useLaunch } from '@tarojs/taro'

import { ensureLogin } from '@/services/auth'
import { fetchEnums } from '@/services/finpilot'

import './app.scss'

function App({ children }: PropsWithChildren) {
  useLaunch(() => {
    ensureLogin()
      .then(() => fetchEnums())
      .catch(() => {
        // pages will surface errors; login retried on next API 401
      })
  })

  return children
}

export default App
