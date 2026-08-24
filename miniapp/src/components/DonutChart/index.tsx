import { Text, View } from '@tarojs/components'

import './index.scss'

export interface DonutSlice {
  label: string
  value: number
  color: string
}

const PALETTE = [
  '#2f54eb',
  '#13c2c2',
  '#fa8c16',
  '#eb2f96',
  '#52c41a',
  '#722ed1',
  '#f5222d',
  '#1890ff',
]

interface Props {
  slices: DonutSlice[]
  centerTitle?: string
  centerValue?: string
  animate?: boolean
}

export function donutColors(n: number): string[] {
  return Array.from({ length: n }, (_, i) => PALETTE[i % PALETTE.length])
}

export default function DonutChart({
  slices,
  centerTitle,
  centerValue,
  animate = false,
}: Props) {
  const total = slices.reduce((s, x) => s + Math.max(0, x.value), 0)
  const parts: string[] = []
  let acc = 0
  if (total > 0) {
    slices.forEach((slice) => {
      const pct = (Math.max(0, slice.value) / total) * 100
      const start = acc
      acc += pct
      parts.push(`${slice.color} ${start}% ${acc}%`)
    })
  } else {
    parts.push('#e5e7eb 0% 100%')
  }

  const gradient = `conic-gradient(${parts.join(', ')})`

  return (
    <View className={`donut-wrap ${animate ? 'donut-wrap--animate' : ''}`}>
      <View
        className={`donut-ring ${animate ? 'donut-ring--animate' : ''}`}
        style={{ background: gradient }}
      >
        <View className='donut-hole'>
          {centerTitle ? <Text className='donut-title'>{centerTitle}</Text> : null}
          {centerValue ? <Text className='donut-value'>{centerValue}</Text> : null}
        </View>
      </View>
      <View className='donut-legend'>
        {slices.map((s, i) => {
          const pct = total > 0 ? Math.round((s.value / total) * 100) : 0
          return (
            <View
              className={`legend-row ${animate ? 'legend-row--animate' : ''}`}
              key={s.label}
              style={animate ? { animationDelay: `${0.08 * i + 0.2}s` } : undefined}
            >
              <View className='legend-dot' style={{ background: s.color }} />
              <Text className='legend-label'>{s.label}</Text>
              <Text className='legend-pct'>{pct}%</Text>
            </View>
          )
        })}
      </View>
    </View>
  )
}
