import { Link } from 'react-router-dom'
import { useConversations } from '../hooks/useConversations'

export default function ConversationsPage() {
  const { conversations, loading, error, removeConversation, resume } = useConversations()

  if (loading) {
    return <div className="p-8 text-center">Loading conversations...</div>
  }

  if (error) {
    return <div className="p-8 text-center text-red-600">Error: {error}</div>
  }

  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold mb-6">Conversations</h1>
      
      {conversations.length === 0 ? (
        <div className="text-center text-gray-500 py-12">
          <p className="text-lg mb-4">No conversations yet</p>
          <Link to="/" className="text-blue-600 hover:underline">
            Start a new conversation
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          {conversations.map(conv => (
            <div
              key={conv.id}
              className="flex items-center justify-between p-4 bg-white rounded-lg border border-gray-200 hover:shadow-md transition-shadow"
            >
              <Link to={`/conversations/${conv.id}`} className="flex-1">
                <h3 className="font-semibold text-gray-800">{conv.title}</h3>
                <div className="flex gap-4 text-sm text-gray-500 mt-1">
                  <span>{conv.provider}</span>
                  <span>{conv.model}</span>
                  <span>{conv.message_count} messages</span>
                  <span className={`capitalize ${
                    conv.status === 'active' ? 'text-green-600' :
                    conv.status === 'cancelled' ? 'text-red-600' :
                    'text-gray-600'
                  }`}>
                    {conv.status}
                  </span>
                </div>
                <p className="text-xs text-gray-400 mt-1">
                  {new Date(conv.updated_at).toLocaleString()}
                </p>
              </Link>
              
              <div className="flex gap-2">
                {conv.status !== 'active' && (
                  <button
                    onClick={() => resume(conv.id)}
                    className="px-3 py-1 text-sm bg-green-100 text-green-700 rounded hover:bg-green-200 transition-colors"
                  >
                    Resume
                  </button>
                )}
                <button
                  onClick={() => removeConversation(conv.id)}
                  className="px-3 py-1 text-sm bg-red-100 text-red-700 rounded hover:bg-red-200 transition-colors"
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
