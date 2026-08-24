import { Text, View } from '@tarojs/components'

import './index.scss'

interface Props {
  message: string
  loading?: boolean
  onRetry?: () => void
}

export default function LoginGate({ message, loading = false, onRetry }: Props) {
  return (
    <View className='login-gate'>
      <View className='login-gate-card'>
        <Text className='login-gate-title'>FinPilot</Text>
        <Text className='login-gate-msg'>{loading ? '微信登录中…' : message}</Text>
        {!loading && onRetry ? (
          <View className='login-gate-btn' onClick={onRetry}>
            重新登录
          </View>
        ) : null}
        <Text className='login-gate-hint muted'>
          真机调试需在后端配置 WECHAT_APP_ID / WECHAT_APP_SECRET
        </Text>
      </View>
    </View>
  )
}
