import { Text, View } from '@tarojs/components'

import './index.scss'

export default function AnalysisPage() {
  return (
    <View className='page analysis'>
      <View className='card'>
        <Text className='section-title'>月度预算分析</Text>
        <Text className='muted'>
          Day4 将接入规则聚合 + LLM 三结论。当前可先完成首页记账与流水查看。
        </Text>
      </View>
    </View>
  )
}
