import { Text, View } from '@tarojs/components'

import { BUCKET_COLORS } from '@/config'
import type { BucketRow } from '@/types/api'

import './index.scss'

interface Props {
  bucket: BucketRow
  compact?: boolean
}

const STATUS_META: Record<string, { icon: string; label: string; color: string }> = {
  ok: { icon: '✅', label: '正常', color: '#16a34a' },
  warn: { icon: '⚠️', label: '预警', color: '#d97706' },
  over: { icon: '❌', label: '超支', color: '#dc2626' },
  unset: { icon: '—', label: '未分配', color: '#9ca3af' },
}

/** Soft brand / category fills — not tied to status red/green. */
const SOFT_PALETTE = [
  '#7c9cff', // soft indigo
  '#7dd3c7', // soft teal
  '#f0b27a', // soft apricot
  '#c4b5fd', // soft violet
  '#86efac', // soft mint
  '#fda4af', // soft rose
]

function barColorFor(bucket: string, indexHint = 0): string {
  if (BUCKET_COLORS[bucket]) return soften(BUCKET_COLORS[bucket])
  return SOFT_PALETTE[indexHint % SOFT_PALETTE.length]
}

/** Lighten / mute hex toward a calmer UI fill. */
function soften(hex: string): string {
  const map: Record<string, string> = {
    '#2f54eb': '#7c9cff',
    '#eb2f96': '#f9a8d4',
    '#fa8c16': '#f0b27a',
    '#13c2c2': '#7dd3c7',
    '#52c41a': '#86efac',
  }
  return map[hex.toLowerCase()] || hex
}

export default function BucketProgress({ bucket, compact = false }: Props) {
  const usedPct = Math.round(Math.max(bucket.ratio, 0) * 100)
  const barPct = Math.min(Math.max(bucket.ratio, 0) * 100, 100)
  const meta = STATUS_META[bucket.status] || STATUS_META.unset
  const fill = barColorFor(bucket.bucket)
  const remainingPrimary =
    bucket.remaining < 0
      ? `超支 ¥${Math.abs(bucket.remaining).toFixed(0)}`
      : `剩 ¥${bucket.remaining.toFixed(0)}`
  const remainingSecondary =
    bucket.remaining < 0
      ? `超支 ¥${Math.abs(bucket.remaining).toFixed(2)}`
      : `剩余 ¥${bucket.remaining.toFixed(2)}`

  return (
    <View className={`bucket-progress ${compact ? 'compact' : ''} status-${bucket.status}`}>
      <View className='row'>
        <View className='label-wrap'>
          <Text className='label'>{bucket.label}</Text>
          <Text className='status-badge' style={{ color: meta.color }}>
            {meta.icon} {meta.label}
          </Text>
        </View>
        <View className='meta-wrap'>
          {compact ? (
            <>
              <Text className='meta-primary'>{remainingPrimary}</Text>
              <Text className='meta-secondary'>已用 {usedPct}%</Text>
            </>
          ) : (
            <>
              <Text className='meta-primary'>
                ¥{bucket.spent.toFixed(0)} / ¥{bucket.limit.toFixed(0)}
              </Text>
              <Text className='meta-secondary'>
                {remainingSecondary} · {usedPct}%
              </Text>
            </>
          )}
        </View>
      </View>
      <View className='bar-track'>
        <View
          className='bar-fill'
          style={{ width: `${barPct}%`, backgroundColor: fill }}
        />
      </View>
    </View>
  )
}
