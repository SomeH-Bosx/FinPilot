import { PropsWithChildren } from 'react'

import LoginGate from '@/components/LoginGate'
import TabPage from '@/components/TabPage'
import { useAuthGate } from '@/hooks/useAuthGate'

interface Props extends PropsWithChildren {
  className?: string
}

/** Tab shell that blocks content until wx.login succeeds (real device). */
export default function AuthTabPage({ className = '', children }: Props) {
  const auth = useAuthGate()

  if (auth.status === 'pending') {
    return (
      <TabPage className={className}>
        <LoginGate message='正在连接服务器…' loading />
      </TabPage>
    )
  }

  if (auth.status === 'error') {
    return (
      <TabPage className={className}>
        <LoginGate message={auth.error || '微信登录失败'} onRetry={auth.retry} />
      </TabPage>
    )
  }

  return <TabPage className={className}>{children}</TabPage>
}
