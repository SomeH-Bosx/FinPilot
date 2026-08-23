import { PropsWithChildren } from 'react'
import { useLaunch } from '@tarojs/taro'

import { fetchEnums } from '@/services/finpilot'

import './app.scss'

function App({ children }: PropsWithChildren) {
  useLaunch(() => {
    fetchEnums().catch(() => {
      // enums are optional at boot; pages will retry
    })
  })

  return children
}

export default App
