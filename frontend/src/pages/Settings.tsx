import { useState, useEffect } from 'react'
import { configService, AppConfig, MLMetrics } from '../services/configService'
import notificationSettingsService, { NotificationSettings } from '../services/notificationSettingsService'
import { toast } from 'react-toastify'
import { Card, Button, Input, Select, LoadingSpinner, ErrorMessage } from '../components'
import '../styles/Settings.css'

function Settings() {
  const [config, setConfig] = useState<AppConfig | null>(null)
  const [mlMetrics, setMLMetrics] = useState<MLMetrics | null>(null)
  const [notifSettings, setNotifSettings] = useState<NotificationSettings | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [savingNotif, setSavingNotif] = useState(false)
  const [testingEmail, setTestingEmail] = useState(false)
  const [training, setTraining] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'general' | 'notifications' | 'email' | 'ml'>('general')
  const [recipientsInput, setRecipientsInput] = useState('')

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      setLoading(true)
      setError(null)

      const [configData, metricsData, notifData] = await Promise.all([
        configService.getConfig(),
        configService.getMLMetrics(),
        notificationSettingsService.get(),
      ])

      setConfig(configData)
      setMLMetrics(metricsData)
      setNotifSettings(notifData)
      setRecipientsInput(notifData.email_recipients.join(', '))
    } catch (err) {
      console.error(err)
      setError('Failed to load settings. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleSave = async () => {
    if (!config) return

    try {
      setSaving(true)

      // Validate first
      const validation = await configService.validateConfig(config)
      if (!validation.valid) {
        toast.error(`Validation failed: ${validation.errors?.join(', ')}`)
        return
      }

      // Save
      await configService.updateConfig(config)
      toast.success('Settings saved successfully')
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to save settings')
      console.error(error)
    } finally {
      setSaving(false)
    }
  }

  const handleTrainModel = async () => {
    try {
      setTraining(true)
      const result = await configService.trainModel()
      setMLMetrics(result.metrics)
      toast.success(result.message)
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to train model')
      console.error(error)
    } finally {
      setTraining(false)
    }
  }

  const handleSaveNotifSettings = async () => {
    if (!notifSettings) return
    try {
      setSavingNotif(true)
      const updated = {
        ...notifSettings,
        email_recipients: recipientsInput.split(',').map((r: string) => r.trim()).filter(Boolean),
      }
      const result = await notificationSettingsService.update(updated)
      setNotifSettings(result)
      toast.success('Email & alert settings saved')
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to save settings')
    } finally {
      setSavingNotif(false)
    }
  }

  const handleTestEmail = async () => {
    try {
      setTestingEmail(true)
      if (!notifSettings) return
      // Build current form state and pass directly to test endpoint (no need to save first)
      const current = {
        ...notifSettings,
        email_recipients: recipientsInput.split(',').map((r: string) => r.trim()).filter(Boolean),
      }
      // Also save so settings persist
      await notificationSettingsService.update(current)
      const result = await notificationSettingsService.testEmail(current)
      toast.success(result.message)
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Test email failed')
    } finally {
      setTestingEmail(false)
    }
  }

  const handleReset = async () => {
    if (!confirm('Are you sure you want to reset all settings to defaults?')) return
    
    try {
      // Reload from backend (which has defaults)
      await loadData()
      toast.success('Settings reset to defaults')
    } catch (error) {
      toast.error('Failed to reset settings')
      console.error(error)
    }
  }

  if (loading) {
    return <LoadingSpinner fullScreen message="Loading settings..." />
  }

  if (!config) {
    return (
      <div className="settings-page">
        <ErrorMessage
          message="Failed to load configuration"
          type="error"
          onRetry={loadData}
        />
      </div>
    )
  }

  return (
    <div className="settings-page">
      <div className="page-header">
        <div>
          <h1>Settings</h1>
          <p className="page-subtitle">Configure your monitoring preferences and ML model</p>
        </div>
        <div className="header-actions">
          <Button variant="secondary" size="small" onClick={loadData}>
            🔄 Refresh
          </Button>
          <Button variant="primary" size="small" onClick={handleSave} loading={saving}>
            💾 Save Settings
          </Button>
        </div>
      </div>

      {error && (
        <ErrorMessage
          message={error}
          type="error"
          onRetry={loadData}
          onDismiss={() => setError(null)}
        />
      )}

      {/* Tabs */}
      <div className="settings-tabs">
        <button
          className={`tab-btn ${activeTab === 'general' ? 'active' : ''}`}
          onClick={() => setActiveTab('general')}
        >
          ⚙️ General
        </button>
        <button
          className={`tab-btn ${activeTab === 'notifications' ? 'active' : ''}`}
          onClick={() => setActiveTab('notifications')}
        >
          🔔 Notifications
        </button>
        <button
          className={`tab-btn ${activeTab === 'email' ? 'active' : ''}`}
          onClick={() => setActiveTab('email')}
        >
          📧 Email & Alerts
        </button>
        <button
          className={`tab-btn ${activeTab === 'ml' ? 'active' : ''}`}
          onClick={() => setActiveTab('ml')}
        >
          🤖 ML Model
        </button>
      </div>

      {/* General Tab */}
      {activeTab === 'general' && (
        <div className="settings-content">
          <Card className="settings-section">
            <div className="section-header">
              <h2>⚙️ Monitoring Configuration</h2>
              <p>Configure default monitoring behavior</p>
            </div>

            <div className="settings-grid">
              <Select
                label="Default Monitoring Interval"
                value={config.monitoring.default_interval.toString()}
                onChange={(e) => setConfig({
                  ...config,
                  monitoring: { ...config.monitoring, default_interval: parseInt(e.target.value) }
                })}
                options={[
                  { value: '300', label: '5 minutes' },
                  { value: '600', label: '10 minutes' },
                  { value: '1800', label: '30 minutes' },
                  { value: '3600', label: '1 hour' },
                  { value: '7200', label: '2 hours' },
                  { value: '21600', label: '6 hours' },
                  { value: '43200', label: '12 hours' },
                  { value: '86400', label: '24 hours' },
                ]}
                helperText="Default interval for new websites"
              />

              <Input
                label="Max Retry Attempts"
                type="number"
                value={config.monitoring.max_retry_attempts}
                onChange={(e) => setConfig({
                  ...config,
                  monitoring: { ...config.monitoring, max_retry_attempts: parseInt(e.target.value) }
                })}
                helperText="Number of retries on failure"
              />

              <Input
                label="Request Timeout (seconds)"
                type="number"
                value={config.monitoring.request_timeout}
                onChange={(e) => setConfig({
                  ...config,
                  monitoring: { ...config.monitoring, request_timeout: parseInt(e.target.value) }
                })}
                helperText="HTTP request timeout"
              />

              <Input
                label="Retry Backoff Factor"
                type="number"
                step="0.1"
                value={config.monitoring.retry_backoff_factor}
                onChange={(e) => setConfig({
                  ...config,
                  monitoring: { ...config.monitoring, retry_backoff_factor: parseFloat(e.target.value) }
                })}
                helperText="Exponential backoff multiplier"
              />
            </div>
          </Card>

          <Card className="settings-section">
            <div className="section-header">
              <h2>🔍 Feature Extraction</h2>
              <p>Configure change detection parameters</p>
            </div>

            <div className="settings-grid">
              <div className="setting-item full-width">
                <label>
                  Similarity Threshold: {(config.feature_extraction.similarity_threshold * 100).toFixed(0)}%
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={config.feature_extraction.similarity_threshold}
                  onChange={(e) => setConfig({
                    ...config,
                    feature_extraction: { ...config.feature_extraction, similarity_threshold: parseFloat(e.target.value) }
                  })}
                  className="range-input"
                />
                <p className="setting-description">
                  Minimum similarity to consider text as changed
                </p>
              </div>

              <Select
                label="Similarity Method"
                value={config.feature_extraction.similarity_method}
                onChange={(e) => setConfig({
                  ...config,
                  feature_extraction: { ...config.feature_extraction, similarity_method: e.target.value }
                })}
                options={[
                  { value: 'cosine', label: 'Cosine Similarity' },
                  { value: 'jaccard', label: 'Jaccard Similarity' },
                  { value: 'levenshtein', label: 'Levenshtein Distance' },
                ]}
                helperText="Algorithm for text comparison"
              />

              <div className="setting-item full-width">
                <label>Important Keywords (comma-separated)</label>
                <textarea
                  value={config.feature_extraction.keywords.join(', ')}
                  onChange={(e) => setConfig({
                    ...config,
                    feature_extraction: {
                      ...config.feature_extraction,
                      keywords: e.target.value.split(',').map(k => k.trim()).filter(k => k)
                    }
                  })}
                  rows={3}
                  className="textarea-input"
                  placeholder="breaking, urgent, important, critical"
                />
                <p className="setting-description">
                  Keywords that indicate important changes
                </p>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Notifications Tab */}
      {activeTab === 'notifications' && (
        <div className="settings-content">
          <Card className="settings-section">
            <div className="section-header">
              <h2>🔔 Notification Settings</h2>
              <p>Configure how and when you receive alerts</p>
            </div>

            <div className="settings-grid">
              <Input
                label="Batch Window (seconds)"
                type="number"
                value={config.notification.batch_window}
                onChange={(e) => setConfig({
                  ...config,
                  notification: { ...config.notification, batch_window: parseInt(e.target.value) }
                })}
                helperText="Group notifications within this time window"
              />

              <div className="setting-item full-width">
                <label className="toggle-label">
                  <input
                    type="checkbox"
                    checked={config.notification.enable_email}
                    onChange={(e) => setConfig({
                      ...config,
                      notification: { ...config.notification, enable_email: e.target.checked }
                    })}
                  />
                  <span>Enable Email Notifications</span>
                </label>
                <p className="setting-description">
                  Send alerts via email (requires SMTP configuration in backend)
                </p>
              </div>

              <div className="setting-item full-width">
                <label className="toggle-label">
                  <input
                    type="checkbox"
                    checked={config.notification.enable_slack}
                    onChange={(e) => setConfig({
                      ...config,
                      notification: { ...config.notification, enable_slack: e.target.checked }
                    })}
                  />
                  <span>Enable Slack Notifications</span>
                </label>
              </div>

              {config.notification.enable_slack && (
                <Input
                  label="Slack Webhook URL"
                  type="url"
                  value={config.notification.slack_webhook_url || ''}
                  onChange={(e) => setConfig({
                    ...config,
                    notification: { ...config.notification, slack_webhook_url: e.target.value }
                  })}
                  placeholder="https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
                  helperText="Get webhook URL from Slack app settings"
                />
              )}

              <div className="setting-item full-width">
                <label className="toggle-label">
                  <input
                    type="checkbox"
                    checked={config.notification.enable_webhook}
                    onChange={(e) => setConfig({
                      ...config,
                      notification: { ...config.notification, enable_webhook: e.target.checked }
                    })}
                  />
                  <span>Enable Custom Webhook</span>
                </label>
              </div>

              {config.notification.enable_webhook && (
                <Input
                  label="Webhook URL"
                  type="url"
                  value={config.notification.webhook_url || ''}
                  onChange={(e) => setConfig({
                    ...config,
                    notification: { ...config.notification, webhook_url: e.target.value }
                  })}
                  placeholder="https://your-server.com/webhook"
                  helperText="POST requests will be sent to this URL"
                />
              )}
            </div>
          </Card>
        </div>
      )}

      {/* Email & Alerts Tab */}
      {activeTab === 'email' && notifSettings && (
        <div className="settings-content">
          <Card className="settings-section">
            <div className="section-header">
              <h2>📧 Email Notifications</h2>
              <p>Configure SMTP to receive email alerts when changes are detected</p>
            </div>
            <div className="settings-grid">
              <div className="setting-item full-width">
                <label className="toggle-label">
                  <input type="checkbox" checked={notifSettings.email_enabled}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, email_enabled: e.target.checked })} />
                  <span>Enable Email Notifications</span>
                </label>
              </div>
              <Input label="SMTP Host" value={notifSettings.smtp_host}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, smtp_host: e.target.value })}
                placeholder="smtp.gmail.com" helperText="e.g. smtp.gmail.com" />
              <Input label="SMTP Port" type="number" value={notifSettings.smtp_port}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, smtp_port: parseInt(e.target.value) })}
                helperText="Usually 587 (TLS) or 465 (SSL)" />
              <Input label="SMTP Username / Email" value={notifSettings.smtp_user}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, smtp_user: e.target.value })}
                placeholder="you@gmail.com" />
              <Input label="SMTP Password / App Password" type="password" value={notifSettings.smtp_password}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, smtp_password: e.target.value })}
                placeholder="Enter password" helperText="For Gmail, use an App Password" />
              <Input label="From Name" value={notifSettings.smtp_from_name}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, smtp_from_name: e.target.value })}
                placeholder="IntelliNotify" />
              <div className="setting-item full-width">
                <label>Recipients (comma-separated emails)</label>
                <textarea className="textarea-input" rows={2} value={recipientsInput}
                  onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => setRecipientsInput(e.target.value)}
                  placeholder="user@example.com, team@example.com" />
              </div>
              <div className="setting-item full-width">
                <label>Notify for priority levels:</label>
                <div style={{ display: 'flex', gap: '16px', marginTop: '8px' }}>
                  {(['high', 'medium', 'low'] as const).map(level => (
                    <label key={level} className="toggle-label">
                      <input type="checkbox"
                        checked={notifSettings[`notify_${level}` as keyof NotificationSettings] as boolean}
                        onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, [`notify_${level}`]: e.target.checked })} />
                      <span style={{ textTransform: 'capitalize' }}>{level}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          </Card>

          <Card className="settings-section">
            <div className="section-header">
              <h2>💬 Slack Notifications</h2>
              <p>Send alerts to a Slack channel via webhook</p>
            </div>
            <div className="settings-grid">
              <div className="setting-item full-width">
                <label className="toggle-label">
                  <input type="checkbox" checked={notifSettings.slack_enabled}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, slack_enabled: e.target.checked })} />
                  <span>Enable Slack Notifications</span>
                </label>
              </div>
              <Input label="Slack Webhook URL" value={notifSettings.slack_webhook_url}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, slack_webhook_url: e.target.value })}
                placeholder="https://hooks.slack.com/services/..." />
            </div>
          </Card>

          <Card className="settings-section">
            <div className="section-header">
              <h2>🔗 Custom Webhook</h2>
              <p>POST change data to any URL</p>
            </div>
            <div className="settings-grid">
              <div className="setting-item full-width">
                <label className="toggle-label">
                  <input type="checkbox" checked={notifSettings.webhook_enabled}
                    onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, webhook_enabled: e.target.checked })} />
                  <span>Enable Webhook</span>
                </label>
              </div>
              <Input label="Webhook URL" value={notifSettings.webhook_url}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setNotifSettings({ ...notifSettings, webhook_url: e.target.value })}
                placeholder="https://your-server.com/webhook" />
            </div>
          </Card>

          <div className="settings-footer">
            <Button variant="secondary" onClick={handleTestEmail} loading={testingEmail}>
              📨 Send Test Email
            </Button>
            <Button variant="primary" onClick={handleSaveNotifSettings} loading={savingNotif}>
              💾 Save Alert Settings
            </Button>
          </div>
        </div>
      )}

      {/* ML Model Tab */}
      {activeTab === 'ml' && (
        <div className="settings-content">
          <Card className="settings-section">
            <div className="section-header">
              <h2>🤖 ML Model Configuration</h2>
              <p>Configure machine learning classification thresholds</p>
            </div>

            <div className="settings-grid">
              <div className="setting-item full-width">
                <label>
                  High Priority Threshold: {(config.ml.confidence_high_threshold * 100).toFixed(0)}%
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={config.ml.confidence_high_threshold}
                  onChange={(e) => setConfig({
                    ...config,
                    ml: { ...config.ml, confidence_high_threshold: parseFloat(e.target.value) }
                  })}
                  className="range-input"
                />
                <p className="setting-description">
                  Changes with confidence above this will be marked as HIGH priority
                </p>
              </div>

              <div className="setting-item full-width">
                <label>
                  Medium Priority Threshold: {(config.ml.confidence_medium_threshold * 100).toFixed(0)}%
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={config.ml.confidence_medium_threshold}
                  onChange={(e) => setConfig({
                    ...config,
                    ml: { ...config.ml, confidence_medium_threshold: parseFloat(e.target.value) }
                  })}
                  className="range-input"
                />
                <p className="setting-description">
                  Changes with confidence above this will be marked as MEDIUM priority
                </p>
              </div>

              <Input
                label="Minimum Training Samples"
                type="number"
                value={config.ml.min_training_samples}
                onChange={(e) => setConfig({
                  ...config,
                  ml: { ...config.ml, min_training_samples: parseInt(e.target.value) }
                })}
                helperText="Minimum samples required before training"
              />
            </div>
          </Card>

          {mlMetrics && (
            <Card className="settings-section">
              <div className="section-header">
                <h2>📊 Model Performance</h2>
                <p>Current ML model metrics and training status</p>
              </div>

              <div className="metrics-grid">
                <div className="metric-card">
                  <div className="metric-label">Accuracy</div>
                  <div className="metric-value">{(mlMetrics.accuracy * 100).toFixed(1)}%</div>
                  <div className="metric-bar">
                    <div 
                      className="metric-fill" 
                      style={{ width: `${mlMetrics.accuracy * 100}%`, backgroundColor: '#10b981' }}
                    ></div>
                  </div>
                </div>

                <div className="metric-card">
                  <div className="metric-label">Precision</div>
                  <div className="metric-value">{(mlMetrics.precision * 100).toFixed(1)}%</div>
                  <div className="metric-bar">
                    <div 
                      className="metric-fill" 
                      style={{ width: `${mlMetrics.precision * 100}%`, backgroundColor: '#6366f1' }}
                    ></div>
                  </div>
                </div>

                <div className="metric-card">
                  <div className="metric-label">Recall</div>
                  <div className="metric-value">{(mlMetrics.recall * 100).toFixed(1)}%</div>
                  <div className="metric-bar">
                    <div 
                      className="metric-fill" 
                      style={{ width: `${mlMetrics.recall * 100}%`, backgroundColor: '#8b5cf6' }}
                    ></div>
                  </div>
                </div>

                <div className="metric-card">
                  <div className="metric-label">F1 Score</div>
                  <div className="metric-value">{(mlMetrics.f1_score * 100).toFixed(1)}%</div>
                  <div className="metric-bar">
                    <div 
                      className="metric-fill" 
                      style={{ width: `${mlMetrics.f1_score * 100}%`, backgroundColor: '#f59e0b' }}
                    ></div>
                  </div>
                </div>

                <div className="metric-card">
                  <div className="metric-label">Training Samples</div>
                  <div className="metric-value">{mlMetrics.training_samples}</div>
                </div>

                <div className="metric-card">
                  <div className="metric-label">Last Trained</div>
                  <div className="metric-value">
                    {mlMetrics.last_trained 
                      ? new Date(mlMetrics.last_trained).toLocaleString()
                      : 'Never'
                    }
                  </div>
                </div>
              </div>

              <div className="model-actions">
                <Button 
                  variant="primary" 
                  onClick={handleTrainModel}
                  loading={training}
                >
                  🎓 Retrain Model
                </Button>
                <p className="setting-description">
                  Retrain the ML model with latest feedback data. This may take a few minutes.
                </p>
              </div>
            </Card>
          )}
        </div>
      )}

      {/* Footer Actions */}
      <div className="settings-footer">
        <Button variant="secondary" onClick={handleReset}>
          🔄 Reset to Defaults
        </Button>
        <Button variant="primary" onClick={handleSave} loading={saving}>
          💾 Save All Settings
        </Button>
      </div>
    </div>
  )
}

export default Settings
