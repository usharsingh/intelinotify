import api from './api'

export interface NotificationSettings {
  email_enabled: boolean
  smtp_host: string
  smtp_port: number
  smtp_user: string
  smtp_password: string
  smtp_from_name: string
  email_recipients: string[]
  notify_high: boolean
  notify_medium: boolean
  notify_low: boolean
  slack_enabled: boolean
  slack_webhook_url: string
  webhook_enabled: boolean
  webhook_url: string
}

const notificationSettingsService = {
  async get(): Promise<NotificationSettings> {
    const r = await api.get('/api/notification-settings')
    return r.data
  },
  async update(settings: NotificationSettings): Promise<NotificationSettings> {
    const r = await api.put('/api/notification-settings', settings)
    return r.data
  },
  async testEmail(): Promise<{ message: string }> {
    const r = await api.post('/api/notification-settings/test-email')
    return r.data
  },
}

export default notificationSettingsService
