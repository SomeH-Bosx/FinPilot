import { useCallback, useEffect } from 'react'
import Taro, { useDidShow, usePullDownRefresh } from '@tarojs/taro'

export const DATA_CHANGED_EVENT = 'finpilot:data-changed'

export function emitDataChanged() {
  Taro.eventCenter.trigger(DATA_CHANGED_EVENT)
}

/** Tab page: refresh on show, pull-down, and after data mutations. */
export function useTabRefresh(load: () => void | Promise<void>) {
  const reload = useCallback(async () => {
    await load()
  }, [load])

  useDidShow(() => {
    void reload()
  })

  usePullDownRefresh(() => {
    void reload().finally(() => Taro.stopPullDownRefresh())
  })

  useEffect(() => {
    Taro.eventCenter.on(DATA_CHANGED_EVENT, reload)
    return () => {
      Taro.eventCenter.off(DATA_CHANGED_EVENT, reload)
    }
  }, [reload])
}
