import { useState, useEffect, useCallback } from 'react'
import { getMetrics, getLatency, getErrors, getProviderComparison } from '../services/api'
import type { Metrics, LatencyDataPoint, ErrorBreakdown, ProviderComparison } from '../types'

/**
 * Hook for fetching and polling dashboard metrics, latency, errors, and provider comparisons.
 */
export function useDashboard() {
  const [metrics, setMetrics] = useState<Metrics | null>(null)
  const [latencyData, setLatencyData] = useState<LatencyDataPoint[]>([])
  const [errors, setErrors] = useState<ErrorBreakdown[]>([])
  const [providers, setProviders] = useState<ProviderComparison[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchDashboard = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [metricsData, latency, errorsData, providersData] = await Promise.all([
        getMetrics(),
        getLatency(),
        getErrors(),
        getProviderComparison(),
      ])
      
      setMetrics(metricsData)
      setLatencyData(latency.data)
      setErrors(errorsData.error_breakdown)
      setProviders(providersData.providers)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load dashboard')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchDashboard()
    const interval = setInterval(fetchDashboard, 30000)
    return () => clearInterval(interval)
  }, [fetchDashboard])

  return {
    metrics,
    latencyData,
    errors,
    providers,
    loading,
    error,
    refresh: fetchDashboard,
  }
}
