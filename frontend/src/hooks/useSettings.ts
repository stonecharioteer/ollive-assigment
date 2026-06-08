import { useState, useEffect, useCallback } from 'react'
import { getSettings, saveProviderConfig, deleteProvider } from '../services/api'
import type { ProviderSetting } from '../types'

/**
 * Hook for managing provider settings, including loading, saving, and deleting configurations.
 */
export function useSettings() {
  const [providers, setProviders] = useState<ProviderSetting[]>([])
  const [activeProvider, setActiveProvider] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchSettings = useCallback(async () => {
    setLoading(true)
    try {
      const data = await getSettings()
      setProviders(data.providers)
      setActiveProvider(data.active_provider)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load settings')
    } finally {
      setLoading(false)
    }
  }, [])

  const saveProvider = useCallback(async (config: {
    provider: string
    api_key: string
    base_url?: string
    default_model?: string
    is_active?: boolean
  }) => {
    setLoading(true)
    try {
      await saveProviderConfig(config)
      await fetchSettings()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to save provider')
      throw e
    } finally {
      setLoading(false)
    }
  }, [fetchSettings])

  const removeProvider = useCallback(async (provider: string) => {
    try {
      await deleteProvider(provider)
      await fetchSettings()
    } catch (e) {
      console.error('Delete error:', e)
    }
  }, [fetchSettings])

  useEffect(() => {
    fetchSettings()
  }, [fetchSettings])

  return {
    providers,
    activeProvider,
    loading,
    error,
    refresh: fetchSettings,
    saveProvider,
    removeProvider,
  }
}
