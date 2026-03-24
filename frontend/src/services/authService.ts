import api from './api'

export interface User {
  id: number
  name: string
  email: string
  phone?: string | null
  bio?: string | null
  is_active: boolean
  created_at: string
}

export interface UpdateProfilePayload {
  name?: string
  phone?: string
  bio?: string
  current_password?: string
  new_password?: string
}

const TOKEN_KEY = 'auth_token'
const USER_KEY = 'auth_user'

const authService = {
  async login(email: string, password: string): Promise<void> {
    const params = new URLSearchParams()
    params.append('username', email.trim().toLowerCase())
    params.append('password', password)
    const res = await api.post('/api/auth/token', params, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    localStorage.setItem(TOKEN_KEY, res.data.access_token)
    try {
      const userRes = await api.get<User>('/api/auth/me')
      localStorage.setItem(USER_KEY, JSON.stringify(userRes.data))
    } catch {
      localStorage.setItem(USER_KEY, JSON.stringify({ name: email.split('@')[0], email }))
    }
  },

  async register(email: string, password: string, name?: string): Promise<User> {
    const res = await api.post<User>('/api/auth/register', {
      email: email.trim().toLowerCase(),
      password,
      name: name || email.split('@')[0],
    })
    return res.data
  },

  async updateProfile(payload: UpdateProfilePayload): Promise<User> {
    const res = await api.put<User>('/api/auth/profile', payload)
    localStorage.setItem(USER_KEY, JSON.stringify(res.data))
    return res.data
  },

  async logout(): Promise<void> {
    try { await api.post('/api/auth/logout') } catch { /* ignore */ }
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  },

  getToken(): string | null {
    return localStorage.getItem(TOKEN_KEY)
  },

  getCachedUser(): User | null {
    const raw = localStorage.getItem(USER_KEY)
    return raw ? JSON.parse(raw) : null
  },

  isAuthenticated(): boolean {
    return !!localStorage.getItem(TOKEN_KEY)
  },
}

export default authService
