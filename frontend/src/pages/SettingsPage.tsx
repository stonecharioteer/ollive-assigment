import React, { useState } from 'react'
import { useSettings } from '../hooks/useSettings'

interface SettingsPageProps {
  onProviderConfigured?: () => void
}

export default function SettingsPage({ onProviderConfigured }: SettingsPageProps) {
  const { providers, error, saveProvider, removeProvider } = useSettings()
  
  const [formData, setFormData] = useState({
    provider: 'openrouter',
    api_key: '',
    base_url: '',
    default_model: 'openai/gpt-4o-mini',
    is_active: true,
  })
  
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setSaveError(null)
    
    try {
      await saveProvider({
        provider: formData.provider,
        api_key: formData.api_key,
        base_url: formData.base_url || undefined,
        default_model: formData.default_model || undefined,
        is_active: formData.is_active,
      })
      
      setFormData(prev => ({ ...prev, api_key: '' }))
      onProviderConfigured?.()
    } catch (e) {
      setSaveError(e instanceof Error ? e.message : 'Failed to save provider')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="p-8 max-w-2xl">
      <h1 className="text-2xl font-bold mb-6">Settings</h1>
      
      {/* Existing providers */}
      {providers.length > 0 && (
        <div className="mb-8">
          <h2 className="text-lg font-semibold mb-3">Configured Providers</h2>
          <div className="space-y-2">
            {providers.map(p => (
              <div
                key={p.id}
                className={`p-3 rounded-lg border ${
                  p.is_active ? 'border-green-300 bg-green-50' : 'border-gray-200 bg-gray-50'
                }`}
              >
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-medium capitalize">{p.provider}</span>
                    {p.is_active && (
                      <span className="ml-2 text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded">
                        Active
                      </span>
                    )}
                    <p className="text-sm text-gray-500">{p.default_model}</p>
                  </div>
                  <button
                    onClick={() => removeProvider(p.provider)}
                    className="text-red-600 hover:text-red-800 text-sm"
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Add provider form */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <h2 className="text-lg font-semibold mb-4">Configure Provider</h2>
        
        {error && (
          <div className="mb-4 p-3 bg-red-50 text-red-700 rounded-lg">{error}</div>
        )}
        {saveError && (
          <div className="mb-4 p-3 bg-red-50 text-red-700 rounded-lg">{saveError}</div>
        )}
        
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Provider
            </label>
            <select
              value={formData.provider}
              onChange={e => setFormData(prev => ({ ...prev, provider: e.target.value }))}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="openrouter">OpenRouter</option>
              <option value="openai">OpenAI</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              API Key
            </label>
            <input
              type="password"
              value={formData.api_key}
              onChange={e => setFormData(prev => ({ ...prev, api_key: e.target.value }))}
              placeholder="sk-..."
              className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Base URL (optional)
            </label>
            <input
              type="url"
              value={formData.base_url}
              onChange={e => setFormData(prev => ({ ...prev, base_url: e.target.value }))}
              placeholder="https://api.openai.com/v1"
              className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Default Model
            </label>
            <input
              type="text"
              value={formData.default_model}
              onChange={e => setFormData(prev => ({ ...prev, default_model: e.target.value }))}
              placeholder="openai/gpt-4o-mini"
              className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="flex items-center">
            <input
              type="checkbox"
              id="is_active"
              checked={formData.is_active}
              onChange={e => setFormData(prev => ({ ...prev, is_active: e.target.checked }))}
              className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
            />
            <label htmlFor="is_active" className="ml-2 text-sm text-gray-700">
              Set as active provider
            </label>
          </div>

          <button
            type="submit"
            disabled={saving || !formData.api_key.trim()}
            className="w-full px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {saving ? 'Saving...' : 'Save Provider'}
          </button>
        </form>
      </div>
    </div>
  )
}
