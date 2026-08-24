import { Text, View } from '@tarojs/components'

import { formatMoney, formatTimeLabel } from '@/services/api'
import type { Transaction } from '@/types/api'

import './index.scss'

interface Props {
  tx: Transaction
  onClick?: () => void
}

export default function TxListItem({ tx, onClick }: Props) {
  return (
    <View
      className={`tx-item ${onClick ? 'clickable' : ''}`}
      hoverClass={onClick ? 'tx-item-hover' : undefined}
      onClick={onClick}
    >
      <View className='left'>
        <View className='tags'>
          <Text className='tag bucket'>{tx.bucket_label}</Text>
          <Text className='tag account'>{tx.account_label}</Text>
        </View>
        <Text className='merchant'>{tx.merchant || tx.note || '消费'}</Text>
        <Text className='time'>{formatTimeLabel(tx.occurred_at)}</Text>
      </View>
      <View className='right'>
        <Text className='amount'>-{formatMoney(tx.amount)}</Text>
        <Text className={`approval ${tx.approval_status}`}>{tx.approval_status}</Text>
      </View>
    </View>
  )
}
