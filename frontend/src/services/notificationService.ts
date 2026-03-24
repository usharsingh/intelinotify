import { api } from './api'

export interface Notification {
  id: number
  change_id: number
  priority_level: string
  message: string
  delivery_status: string
  is_read: boolean
  created_at: string
  sent_at: string | null
}

export const notificationService = {
  async getNotifications(params?: { priority?: string; is_read?: boolean }): Promise<Notification[]> {
    const response = await api.get('/api/notifications', { params })
    return response.data.notifications || []
  },

  async markAsRead(id: number): Promise<Notification> {
    const response = await api.put(`/api/notifications/${id}`, { is_read: true })
    return response.data
  },

  async markAllAsRead(): Promise<void> {
    await api.post('/api/notifications/read-all')
  },

  async deleteNotification(id: number): Promise<void> {
    await api.delete(`/api/notifications/${id}`)
  }
}
