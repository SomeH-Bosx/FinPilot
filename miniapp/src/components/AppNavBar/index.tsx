import { useMemo } from 'react'
import { Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

const NAV_BAR_HEIGHT = 44

export function useNavBarLayout() {
  return useMemo(() => {
    const info = Taro.getWindowInfo?.() ?? Taro.getSystemInfoSync()
    const statusBarHeight = info.statusBarHeight ?? 20
    const totalHeight = statusBarHeight + NAV_BAR_HEIGHT
    return { statusBarHeight, navBarHeight: NAV_BAR_HEIGHT, totalHeight }
  }, [])
}

interface Props {
  title?: string
}

export default function AppNavBar({ title = 'FinPilot' }: Props) {
  const { statusBarHeight, navBarHeight, totalHeight } = useNavBarLayout()

  return (
    <View className='app-nav' style={{ height: `${totalHeight}px` }}>
      <View style={{ height: `${statusBarHeight}px` }} />
      <View className='app-nav-inner' style={{ height: `${navBarHeight}px` }}>
        <Text className='app-nav-title'>{title}</Text>
      </View>
    </View>
  )
}
