import { api } from './api'

export interface Website {
  id: number
  url: string
  monitoring_interval: number
  is_active: boolean
  created_at: string
  last_checked_at: string | null
}

export interface WebsiteCreate {
  url: string
  monitoring_interval: number
}

export interface WebsiteUpdate {
  monitoring_interval?: number
  is_active?: boolean
}

export const websiteService = {
  async getAll(skip = 0, limit = 100, activeOnly = false): Promise<{ websites: Website[]; total: number }> {
    const response = await api.get('/api/websites', {
      params: { skip, limit, active_only: activeOnly },
    })
    return response.data
  },

  async getById(id: number): Promise<Website> {
    const response = await api.get(`/api/websites/${id}`)
    return response.data
  },

  async create(data: WebsiteCreate): Promise<Website> {
    const response = await api.post('/api/websites', data)
    return response.data
  },

  async update(id: number, data: WebsiteUpdate): Promise<Website> {
    const response = await api.put(`/api/websites/${id}`, data)
    return response.data
  },

  async delete(id: number): Promise<void> {
    await api.delete(`/api/websites/${id}`)
  },

  async triggerCheck(id: number): Promise<void> {
    await api.post(`/api/websites/${id}/check`)
  },
}
