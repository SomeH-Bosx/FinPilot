import { ALLOW_DEV_USER } from '@/config'
import { ensureLogin } from '@/services/auth'

export type AuthStatus = 'pending' | 'ready' | 'error'

interface AuthState {
  status: AuthStatus
  error: string
}

let state: AuthState = {
  status: ALLOW_DEV_USER ? 'ready' : 'pending',
  error: '',
}

let bootPromise: Promise<void> | null = null
const listeners = new Set<() => void>()

function notify() {
  listeners.forEach((fn) => fn())
}

export function getAuthState(): AuthState {
  return state
}

export function subscribeAuth(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

/** App launch: single wx.login → token. Idempotent. */
export function runAuthBoot(): Promise<void> {
  if (bootPromise) return bootPromise

  bootPromise = (async () => {
    if (ALLOW_DEV_USER) {
      state = { status: 'ready', error: '' }
      notify()
      return
    }

    state = { status: 'pending', error: '' }
    notify()

    try {
      await ensureLogin()
      state = { status: 'ready', error: '' }
    } catch (err) {
      state = {
        status: 'error',
        error: err instanceof Error ? err.message : '微信登录失败',
      }
      throw err
    } finally {
      notify()
    }
  })()

  return bootPromise.catch(() => {
    /* error state already set; callers read getAuthState() */
  })
}

export async function waitForAuthReady(): Promise<void> {
  if (state.status === 'ready') return
  await runAuthBoot()
  if (state.status === 'error') {
    throw new Error(state.error || '微信登录失败')
  }
}

export function retryAuthBoot(): Promise<void> {
  bootPromise = null
  state = { status: 'pending', error: '' }
  return runAuthBoot()
}
