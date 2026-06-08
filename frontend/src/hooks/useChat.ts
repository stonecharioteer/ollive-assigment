import { useState, useCallback, useRef } from 'react'
import { sendMessage, cancelStream, createEventSource } from '../services/api'

interface UseChatReturn {
  messages: Array<{ role: string; content: string }>
  isStreaming: boolean
  sendChatMessage: (message: string, conversationId?: string) => Promise<void>
  cancelCurrentStream: () => Promise<void>
  currentConversationId: string | null
}

/**
 * Hook for managing chat state, sending messages, and handling SSE streams.
 */
export function useChat(): UseChatReturn {
  const [messages, setMessages] = useState<Array<{ role: string; content: string }>>([])
  const [isStreaming, setIsStreaming] = useState(false)
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null)
  const eventSourceRef = useRef<EventSource | null>(null)

  const sendChatMessage = useCallback(async (message: string, conversationId?: string) => {
    try {
      // Add user message immediately
      setMessages(prev => [...prev, { role: 'user', content: message }])
      setIsStreaming(true)

      // Create the chat request
      const response = await sendMessage({
        conversation_id: conversationId,
        message,
      })

      const newConversationId = response.conversation_id
      setCurrentConversationId(newConversationId)

      // Start SSE stream
      const eventSource = createEventSource(newConversationId)
      eventSourceRef.current = eventSource

      let assistantMessage = ''

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          
          if (event.lastEventId === 'token') {
            assistantMessage += data.token
            setMessages(prev => {
              const newMessages = [...prev]
              const lastMessage = newMessages[newMessages.length - 1]
              if (lastMessage && lastMessage.role === 'assistant') {
                lastMessage.content = assistantMessage
              } else {
                newMessages.push({ role: 'assistant', content: assistantMessage })
              }
              return newMessages
            })
          }
        } catch (e) {
          console.error('Failed to parse SSE event:', e)
        }
      }

      eventSource.onerror = (error) => {
        console.error('SSE error:', error)
        setIsStreaming(false)
        eventSource.close()
      }

      eventSource.addEventListener('done', () => {
        setIsStreaming(false)
        eventSource.close()
      })

      eventSource.addEventListener('cancelled', () => {
        setIsStreaming(false)
        eventSource.close()
      })

      eventSource.addEventListener('error', (_event) => {
        setIsStreaming(false)
        eventSource.close()
      })

    } catch (error) {
      console.error('Chat error:', error)
      setIsStreaming(false)
    }
  }, [])

  const cancelCurrentStream = useCallback(async () => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close()
    }
    
    if (currentConversationId) {
      try {
        await cancelStream(currentConversationId)
      } catch (e) {
        console.error('Cancel error:', e)
      }
    }
    
    setIsStreaming(false)
  }, [currentConversationId])

  return {
    messages,
    isStreaming,
    sendChatMessage,
    cancelCurrentStream,
    currentConversationId,
  }
}
