import { PropsWithChildren } from 'react'
import { useLaunch } from '@tarojs/taro'

import { fetchEnums } from '@/services/finpilot'
import { runAuthBoot } from '@/services/authSession'

import './app.scss'

function App({ children }: PropsWithChildren) {
  useLaunch(() => {
    void runAuthBoot()
      .then(() => fetchEnums())
      .catch(() => {
        /* tab pages show LoginGate via useAuthGate */
      })
  })

  return children
}

export default App
