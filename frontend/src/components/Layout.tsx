import { ReactNode, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { toast } from 'react-toastify'
import { useWebSocket } from '../hooks/useWebSocket'
import authService from '../services/authService'
import '../styles/Layout.css'

interface LayoutProps {
  children: ReactNode
}

function Layout({ children }: LayoutProps) {
  const location = useLocation()
  const [wsConnected, setWsConnected] = useState(false)
  const user = authService.getCachedUser()

  const handleLogout = async () => {
    await authService.logout()
    window.location.href = '/login'
  }

  useWebSocket({
    onConnected: () => setWsConnected(true),
    onNewChange: (data) => {
      toast.info(`🔔 New change detected on ${data.url}`, {
        position: 'bottom-right',
        autoClose: 5000,
      })
    },
    onNewNotification: (data) => {
      toast.warning(`⚠️ New notification: ${data.message || 'Check notifications'}`, {
        position: 'bottom-right',
        autoClose: 5000,
      })
    },
  })

  const isActive = (path: string) => {
    return location.pathname === path ? 'active' : ''
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="logo">
            <div className="logo-icon">🔍</div>
            <div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, background: 'linear-gradient(135deg, #818cf8, #a78bfa)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
                IntelliNotify
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', fontWeight: 500, display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
                <span
                  style={{
                    width: 8, height: 8, borderRadius: '50%',
                    background: wsConnected ? '#10b981' : '#6b7280',
                    display: 'inline-block',
                    boxShadow: wsConnected ? '0 0 6px #10b981' : 'none',
                    transition: 'all 0.3s'
                  }}
                />
                {wsConnected ? 'Live' : 'Connecting...'}
              </div>
            </div>
          </div>
        </div>
        
        <nav className="sidebar-nav">
          <div className="nav-section">
            <Link to="/" className={`nav-link ${isActive('/')}`}>
              <span className="nav-icon">📊</span>
              <span>Dashboard</span>
            </Link>
            
            <Link to="/websites" className={`nav-link ${isActive('/websites')}`}>
              <span className="nav-icon">🌐</span>
              <span>Websites</span>
            </Link>
            
            <Link to="/changes" className={`nav-link ${isActive('/changes')}`}>
              <span className="nav-icon">📝</span>
              <span>Changes</span>
            </Link>
            
            <Link to="/notifications" className={`nav-link ${isActive('/notifications')}`}>
              <span className="nav-icon">🔔</span>
              <span>Notifications</span>
            </Link>
            
            <Link to="/settings" className={`nav-link ${isActive('/settings')}`}>
              <span className="nav-icon">⚙️</span>
              <span>Settings</span>
            </Link>
          </div>
        </nav>

        <div className="sidebar-footer">
          <Link to="/profile" className="sidebar-user" title="View profile">
            <span className="sidebar-user-avatar">👤</span>
            <div style={{ minWidth: 0 }}>
              <div className="sidebar-user-name">{user?.name ?? user?.email?.split('@')[0] ?? 'User'}</div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{user?.email ?? ''}</div>
            </div>
          </Link>
          <button className="sidebar-logout" onClick={handleLogout} title="Logout">
            ⏻
          </button>
        </div>
      </aside>

      <main className="main-content">
        <div className="content">
          {children}
        </div>
      </main>
    </div>
  )
}

export default Layout
export { Layout }
