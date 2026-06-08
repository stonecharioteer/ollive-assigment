import { useState, useEffect, useCallback } from 'react'
import { getConversations, deleteConversation, resumeConversation } from '../services/api'
import type { Conversation } from '../types'

/**
 * Hook for managing the conversation list, loading, deletion, and resume operations.
 */
export function useConversations() {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchConversations = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await getConversations()
      setConversations(data.conversations)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load conversations')
    } finally {
      setLoading(false)
    }
  }, [])

  const removeConversation = useCallback(async (id: string) => {
    try {
      await deleteConversation(id)
      setConversations(prev => prev.filter(c => c.id !== id))
    } catch (e) {
      console.error('Delete error:', e)
    }
  }, [])

  const resume = useCallback(async (id: string) => {
    try {
      await resumeConversation(id)
      await fetchConversations()
    } catch (e) {
      console.error('Resume error:', e)
    }
  }, [fetchConversations])

  useEffect(() => {
    fetchConversations()
  }, [fetchConversations])

  return {
    conversations,
    loading,
    error,
    refresh: fetchConversations,
    removeConversation,
    resume,
  }
}
