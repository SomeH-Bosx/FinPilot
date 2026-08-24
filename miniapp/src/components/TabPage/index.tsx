import { PropsWithChildren } from 'react'
import { View } from '@tarojs/components'

import AppNavBar, { useNavBarLayout } from '@/components/AppNavBar'

interface Props extends PropsWithChildren {
  className?: string
}

/** Tab page shell: custom bold nav title + safe top padding. */
export default function TabPage({ className = '', children }: Props) {
  const { totalHeight } = useNavBarLayout()

  return (
    <View className='tab-page-shell'>
      <AppNavBar />
      <View
        className={`tab-page-body ${className}`.trim()}
        style={{ paddingTop: `${totalHeight}px` }}
      >
        {children}
      </View>
    </View>
  )
}
