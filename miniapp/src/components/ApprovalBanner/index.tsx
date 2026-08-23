import { Text, View } from '@tarojs/components'

import { APPROVAL_COLORS, APPROVAL_LABELS } from '@/config'
import type { ApprovalResult } from '@/types/api'

import './index.scss'

interface Props {
  approval: ApprovalResult
}

export default function ApprovalBanner({ approval }: Props) {
  const color = APPROVAL_COLORS[approval.status] || '#374151'
  const label = APPROVAL_LABELS[approval.status] || approval.status

  return (
    <View className='approval-banner' style={{ borderColor: color }}>
      <View className='head'>
        <Text className='title'>审批结论</Text>
        <Text className='badge' style={{ color, backgroundColor: `${color}18` }}>
          {label}
        </Text>
      </View>
      <Text className='line'>
        仓剩余（前）¥{approval.remaining_before.toFixed(2)}
      </Text>
      <Text className='line'>
        若确认后剩余 ¥{approval.remaining_after_if_posted.toFixed(2)}
      </Text>
      <Text className='reason'>{approval.reason}</Text>
      {approval.suggestion ? (
        <Text className='suggestion'>{approval.suggestion}</Text>
      ) : null}
    </View>
  )
}
