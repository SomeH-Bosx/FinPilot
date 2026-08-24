import { useEffect, useState } from 'react'

import {
  getAuthState,
  retryAuthBoot,
  runAuthBoot,
  subscribeAuth,
  type AuthStatus,
} from '@/services/authSession'

export function useAuthGate() {
  const [snapshot, setSnapshot] = useState(getAuthState)

  useEffect(() => {
    void runAuthBoot()
    return subscribeAuth(() => setSnapshot(getAuthState()))
  }, [])

  const status: AuthStatus = snapshot.status
  const error = snapshot.error

  return {
    status,
    error,
    ready: status === 'ready',
    retry: () => void retryAuthBoot(),
  }
}
