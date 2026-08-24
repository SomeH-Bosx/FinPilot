import { useCallback, useState } from 'react'
import { Input, Switch, Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'

import {
  createBucket,
  deleteBucket,
  fetchEnums,
  listBuckets,
  updateBucket,
} from '@/services/finpilot'
import type { BucketCatalogItem } from '@/types/api'

import './index.scss'

export default function BucketEditPage() {
  const [items, setItems] = useState<BucketCatalogItem[]>([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState(false)
  const [nameZh, setNameZh] = useState('')
  const [keywords, setKeywords] = useState('')
  const [saving, setSaving] = useState(false)
  const [editingCode, setEditingCode] = useState<string | null>(null)
  const [editName, setEditName] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setLoadError(false)
    try {
      const res = await listBuckets(true)
      setItems(res.items || [])
    } catch (err) {
      // Fallback: enums (active only) so list is never blank due to route issues
      try {
        const enums = await fetchEnums()
        setItems(
          (enums.buckets || []).map((b, i) => ({
            code: b.code,
            label: b.label,
            name_zh: b.label,
            sort_order: i + 1,
            is_system: !!b.is_system,
            is_active: b.is_active !== false,
            keywords: [],
          })),
        )
        Taro.showToast({
          title: '仓列表走备用接口加载',
          icon: 'none',
        })
      } catch {
        setLoadError(true)
        setItems([])
        Taro.showToast({
          title: err instanceof Error ? err.message : '加载失败',
          icon: 'none',
        })
      }
    } finally {
      setLoading(false)
    }
  }, [])

  useDidShow(() => {
    load()
  })

  const onCreate = async () => {
    if (!nameZh.trim()) {
      Taro.showToast({ title: '请输入仓名称', icon: 'none' })
      return
    }
    setSaving(true)
    try {
      const kws = keywords
        .split(/[,，、\s]+/)
        .map((s) => s.trim())
        .filter(Boolean)
      await createBucket({
        name_zh: nameZh.trim(),
        keywords: kws.length ? kws : undefined,
      })
      setNameZh('')
      setKeywords('')
      Taro.showToast({ title: '已创建', icon: 'success' })
      await load()
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '创建失败',
        icon: 'none',
      })
    } finally {
      setSaving(false)
    }
  }

  const startRename = (item: BucketCatalogItem) => {
    setEditingCode(item.code)
    setEditName(item.name_zh)
  }

  const saveRename = async () => {
    if (!editingCode || !editName.trim()) {
      Taro.showToast({ title: '名称不能为空', icon: 'none' })
      return
    }
    try {
      await updateBucket(editingCode, { name_zh: editName.trim() })
      setEditingCode(null)
      Taro.showToast({ title: '已更新', icon: 'success' })
      await load()
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '更新失败',
        icon: 'none',
      })
    }
  }

  const onToggleActive = async (item: BucketCatalogItem, active: boolean) => {
    try {
      await updateBucket(item.code, { is_active: active })
      await load()
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '更新失败',
        icon: 'none',
      })
    }
  }

  const onDelete = async (item: BucketCatalogItem) => {
    if (item.is_system) {
      Taro.showToast({ title: '系统仓不可删除', icon: 'none' })
      return
    }
    const conf = await Taro.showModal({
      title: '删除预算仓',
      content: '若已被流水/分仓引用将改为停用，确认继续？',
    })
    if (!conf.confirm) return
    try {
      const result = await deleteBucket(item.code)
      Taro.showToast({
        title: result.action === 'deleted' ? '已删除' : '已停用',
        icon: 'success',
      })
      await load()
    } catch (err) {
      Taro.showToast({
        title: err instanceof Error ? err.message : '操作失败',
        icon: 'none',
      })
    }
  }

  if (loading && !items.length) {
    return (
      <View className='page bucket-edit'>
        <Text className='muted'>加载中…</Text>
      </View>
    )
  }

  return (
    <View className='page bucket-edit'>
      <View className='card'>
        <Text className='section-title'>新建预算仓</Text>
        <Text className='label'>仓名称</Text>
        <Input
          className='field'
          placeholder='例如：交通'
          value={nameZh}
          maxlength={16}
          onInput={(e) => setNameZh(e.detail.value)}
        />
        <Text className='label'>关键词（可选，逗号分隔）</Text>
        <Input
          className='field'
          placeholder='地铁,打车,公交'
          value={keywords}
          maxlength={64}
          onInput={(e) => setKeywords(e.detail.value)}
        />
        <View
          className={`primary-btn ${saving ? 'disabled' : ''}`}
          onClick={() => {
            if (!saving) onCreate()
          }}
        >
          {saving ? '创建中…' : '创建'}
        </View>
      </View>

      <View className='card'>
        <View className='section-head'>
          <Text className='section-title'>仓种类列表</Text>
          <Text className='link' onClick={load}>
            刷新
          </Text>
        </View>
        {loadError && !items.length ? (
          <Text className='empty'>加载失败，请点刷新重试</Text>
        ) : null}
        {items.length ? (
          items.map((item) => (
            <View
              className={`bucket-row ${item.is_active ? '' : 'inactive'}`}
              key={item.code}
            >
              <View className='bucket-main'>
                {editingCode === item.code ? (
                  <View className='rename-row'>
                    <Input
                      className='rename-input'
                      value={editName}
                      maxlength={16}
                      onInput={(e) => setEditName(e.detail.value)}
                    />
                    <Text className='action' onClick={saveRename}>
                      保存
                    </Text>
                    <Text
                      className='action muted-action'
                      onClick={() => setEditingCode(null)}
                    >
                      取消
                    </Text>
                  </View>
                ) : (
                  <>
                    <Text className='bucket-name'>
                      {item.name_zh}
                      {item.is_system ? ' · 系统' : ''}
                      {!item.is_active ? ' · 已停用' : ''}
                    </Text>
                    <Text className='bucket-code'>{item.code}</Text>
                  </>
                )}
              </View>
              {editingCode === item.code ? null : (
                <View className='bucket-actions'>
                  <Text className='action' onClick={() => startRename(item)}>
                    改名
                  </Text>
                  {!item.is_system ? (
                    <Text className='action danger' onClick={() => onDelete(item)}>
                      删除
                    </Text>
                  ) : null}
                  <Switch
                    checked={item.is_active}
                    onChange={(e) => onToggleActive(item, !!e.detail.value)}
                    color='#2f54eb'
                  />
                </View>
              )}
            </View>
          ))
        ) : !loadError ? (
          <Text className='empty'>暂无预算仓</Text>
        ) : null}
      </View>
    </View>
  )
}
