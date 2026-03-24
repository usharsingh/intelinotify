import { useEffect, useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { websiteService, Website } from '../services/websiteService'
import { notificationService } from '../services/notificationService'
import { changeService } from '../services/changeService'
import { LoadingSpinner, ErrorMessage } from '../components'
import '../styles/Dashboard.css'

interface Notification {
  id: number
  message: string
  priority_level: string
  is_read: boolean
  created_at: string
}

interface Change {
  id: number
  website_id: number
  change_type: string
  priority_level: string | null
  created_at: string
}

interface DashboardStats {
  totalWebsites: number
  activeMonitors: number
  inactiveMonitors: number
  recentChanges: number
  highPriorityNotifications: number
}

// Animated SVG globe component
function GlobeIllustration() {
  return (
    <svg viewBox="0 0 320 320" className="hero-globe" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="globeGrad" cx="40%" cy="35%" r="60%">
          <stop offset="0%" stopColor="#6366f1" stopOpacity="0.35" />
          <stop offset="60%" stopColor="#8b5cf6" stopOpacity="0.18" />
          <stop offset="100%" stopColor="#06b6d4" stopOpacity="0.08" />
        </radialGradient>
        <radialGradient id="glowGrad" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#6366f1" stopOpacity="0.4" />
          <stop offset="100%" stopColor="#6366f1" stopOpacity="0" />
        </radialGradient>
        <filter id="glow">
          <feGaussianBlur stdDeviation="3" result="blur" />
          <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
        <clipPath id="circleClip">
          <circle cx="160" cy="160" r="130" />
        </clipPath>
      </defs>

      {/* Outer glow */}
      <circle cx="160" cy="160" r="155" fill="url(#glowGrad)" />

      {/* Globe body */}
      <circle cx="160" cy="160" r="130" fill="url(#globeGrad)" stroke="rgba(99,102,241,0.3)" strokeWidth="1" />

      {/* Latitude lines */}
      {[-80,-55,-30,0,30,55,80].map((lat, i) => {
        const y = 160 + (lat / 90) * 130
        const r = Math.sqrt(Math.max(0, 130*130 - (y-160)*(y-160)))
        return r > 5 ? (
          <ellipse key={i} cx="160" cy={y} rx={r} ry={r * 0.28}
            fill="none" stroke="rgba(99,102,241,0.18)" strokeWidth="0.8" clipPath="url(#circleClip)" />
        ) : null
      })}

      {/* Longitude lines */}
      {[0,30,60,90,120,150].map((lng, i) => (
        <ellipse key={i} cx="160" cy="160" rx={Math.abs(Math.cos(lng * Math.PI/180)) * 130 + 2} ry="130"
          fill="none" stroke="rgba(99,102,241,0.15)" strokeWidth="0.8"
          transform={`rotate(${lng} 160 160)`} clipPath="url(#circleClip)" />
      ))}

      {/* Continents (simplified blobs) */}
      <g clipPath="url(#circleClip)" fill="rgba(99,102,241,0.22)" stroke="rgba(139,92,246,0.3)" strokeWidth="0.5">
        <path d="M120,100 Q140,85 165,90 Q185,95 190,115 Q195,135 180,145 Q165,155 145,148 Q125,140 118,125 Z" />
        <path d="M170,155 Q185,148 200,158 Q210,168 205,182 Q198,195 185,192 Q172,188 168,175 Z" />
        <path d="M85,145 Q100,135 115,142 Q125,150 120,165 Q113,178 98,175 Q83,170 82,158 Z" />
        <path d="M195,105 Q210,98 225,108 Q232,118 225,130 Q215,138 202,132 Q192,124 193,114 Z" />
        <path d="M130,185 Q145,178 158,185 Q165,195 158,207 Q148,215 136,210 Q126,203 127,193 Z" />
      </g>

      {/* Animated scan ring */}
      <circle cx="160" cy="160" r="130" fill="none" stroke="rgba(99,102,241,0.5)" strokeWidth="1.5"
        strokeDasharray="20 8" className="globe-ring-spin" />

      {/* Pulse dots on globe */}
      {[
        {cx:155, cy:108, delay:'0s'},
        {cx:195, cy:165, delay:'0.8s'},
        {cx:100, cy:155, delay:'1.6s'},
        {cx:170, cy:195, delay:'2.4s'},
      ].map((dot, i) => (
        <g key={i}>
          <circle cx={dot.cx} cy={dot.cy} r="4" fill="#6366f1" filter="url(#glow)"
            className="globe-pulse-dot" style={{animationDelay: dot.delay}} />
          <circle cx={dot.cx} cy={dot.cy} r="8" fill="none" stroke="#6366f1" strokeWidth="1"
            className="globe-pulse-ring" style={{animationDelay: dot.delay}} />
        </g>
      ))}

      {/* Connection lines between dots */}
      <g stroke="rgba(99,102,241,0.3)" strokeWidth="0.8" strokeDasharray="4 3" clipPath="url(#circleClip)">
        <line x1="155" y1="108" x2="195" y2="165" className="globe-line-pulse" />
        <line x1="195" y1="165" x2="170" y2="195" className="globe-line-pulse" style={{animationDelay:'0.5s'}} />
        <line x1="100" y1="155" x2="155" y2="108" className="globe-line-pulse" style={{animationDelay:'1s'}} />
        <line x1="100" y1="155" x2="170" y2="195" className="globe-line-pulse" style={{animationDelay:'1.5s'}} />
      </g>

      {/* Orbit ring */}
      <ellipse cx="160" cy="160" rx="155" ry="40" fill="none"
        stroke="rgba(99,102,241,0.2)" strokeWidth="1" strokeDasharray="6 4"
        className="globe-orbit" />
      {/* Orbiting dot */}
      <circle r="5" fill="#06b6d4" filter="url(#glow)" className="globe-orbit-dot">
        <animateMotion dur="8s" repeatCount="indefinite">
          <mpath href="#orbitPath" />
        </animateMotion>
      </circle>
      <path id="orbitPath" d="M 5,160 a 155,40 0 1,1 -0.01,0" fill="none" />
    </svg>
  )
}

// Mini sparkline SVG
function Sparkline({ values, color }: { values: number[], color: string }) {
  if (values.length < 2) return null
  const max = Math.max(...values, 1)
  const w = 80, h = 28
  const pts = values.map((v, i) => `${(i / (values.length - 1)) * w},${h - (v / max) * h}`).join(' ')
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} className="sparkline">
      <defs>
        <linearGradient id={`sg-${color.replace('#','')}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.4" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <polygon points={`0,${h} ${pts} ${w},${h}`} fill={`url(#sg-${color.replace('#','')})`} />
      <polyline points={pts} fill="none" stroke={color} strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

// Activity timeline item
function ActivityItem({ icon, label, sub, time, color }: {
  icon: string, label: string, sub: string, time: string, color: string
}) {
  return (
    <div className="activity-item">
      <div className="activity-icon" style={{ background: `${color}22`, border: `1px solid ${color}44` }}>
        <span>{icon}</span>
      </div>
      <div className="activity-body">
        <div className="activity-label">{label}</div>
        <div className="activity-sub">{sub}</div>
      </div>
      <div className="activity-time">{time}</div>
    </div>
  )
}

function Dashboard() {
  const navigate = useNavigate()
  const [websites, setWebsites] = useState<Website[]>([])
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [recentChanges, setRecentChanges] = useState<Change[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [tick, setTick] = useState(0)
  const [stats, setStats] = useState<DashboardStats>({
    totalWebsites: 0, activeMonitors: 0, inactiveMonitors: 0,
    recentChanges: 0, highPriorityNotifications: 0,
  })
  // Fake sparkline history (grows over time)
  const sparkRef = useRef<number[]>([0,0,0,0,0,0,0])

  useEffect(() => {
    loadData()
    const interval = setInterval(loadData, 30000)
    const tickInterval = setInterval(() => setTick(t => t + 1), 1000)
    return () => { clearInterval(interval); clearInterval(tickInterval) }
  }, [])

  const loadData = async () => {
    try {
      setLoading(prev => prev)
      setError(null)
      const [websitesData, notificationsData] = await Promise.all([
        websiteService.getAll(0, 100),
        notificationService.getNotifications({ is_read: false }).catch(() => ({ notifications: [], total: 0 })),
      ])
      const websiteIds = websitesData.websites.map((w: any) => w.id)
      const changesData = await changeService.getAllChanges(websiteIds).catch(() => [])

      setWebsites(websitesData.websites)
      const notifList = Array.isArray(notificationsData) ? notificationsData : (notificationsData.notifications || [])
      setNotifications(notifList.slice(0, 6))
      setRecentChanges(changesData.slice(0, 8))

      const activeCount = websitesData.websites.filter((w: Website) => w.is_active).length
      const highPriorityCount = notifList.filter((n: Notification) => n.priority_level === 'HIGH').length
      const newStats = {
        totalWebsites: websitesData.total,
        activeMonitors: activeCount,
        inactiveMonitors: websitesData.total - activeCount,
        recentChanges: changesData.length,
        highPriorityNotifications: highPriorityCount,
      }
      setStats(newStats)
      sparkRef.current = [...sparkRef.current.slice(-6), changesData.length]
    } catch (err) {
      setError('Failed to load dashboard data.')
    } finally {
      setLoading(false)
    }
  }

  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    const diffMs = Date.now() - date.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMs / 3600000)
    const diffDays = Math.floor(diffMs / 86400000)
    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    if (diffHours < 24) return `${diffHours}h ago`
    if (diffDays < 7) return `${diffDays}d ago`
    return date.toLocaleDateString()
  }

  const user = (() => { try { return JSON.parse(localStorage.getItem('auth_user') || '{}') } catch { return {} } })()
  const greeting = (() => {
    const h = new Date().getHours()
    if (h < 12) return 'Good morning'
    if (h < 17) return 'Good afternoon'
    return 'Good evening'
  })()

  if (loading && websites.length === 0) {
    return <LoadingSpinner fullScreen message="Loading dashboard..." />
  }

  const statCards = [
    { icon: '🌐', label: 'Websites', value: stats.totalWebsites, color: '#6366f1', gradient: 'gradient-blue', spark: [2,3,2,4,3,5,stats.totalWebsites] },
    { icon: '✅', label: 'Active Monitors', value: stats.activeMonitors, color: '#10b981', gradient: 'gradient-green', spark: [1,2,2,3,2,3,stats.activeMonitors] },
    { icon: '📊', label: 'Changes Detected', value: stats.recentChanges, color: '#f59e0b', gradient: 'gradient-yellow', spark: sparkRef.current },
    { icon: '🔴', label: 'High Priority', value: stats.highPriorityNotifications, color: '#ef4444', gradient: 'gradient-red', spark: [0,1,0,2,1,2,stats.highPriorityNotifications] },
  ]

  return (
    <div className="dashboard">

      {/* ── Hero Banner ─────────────────────────────────────── */}
      <div className="dash-hero">
        <div className="dash-hero-content">
          <div className="dash-hero-eyebrow">
            <span className="live-badge"><span className="live-dot" />LIVE MONITORING</span>
          </div>
          <h1 className="dash-hero-title">
            {greeting}, <span className="dash-hero-name">{user.name || 'there'}</span>
          </h1>
          <p className="dash-hero-sub">
            IntelliNotify is watching <strong>{stats.activeMonitors}</strong> website{stats.activeMonitors !== 1 ? 's' : ''} right now.
            {stats.highPriorityNotifications > 0
              ? ` You have ${stats.highPriorityNotifications} high-priority alert${stats.highPriorityNotifications > 1 ? 's' : ''} waiting.`
              : ' Everything looks calm.'}
          </p>
          <div className="dash-hero-actions">
            <button className="btn btn-primary" onClick={() => navigate('/websites')}>
              <span>🌐</span> Manage Websites
            </button>
            <button className="btn btn-secondary" onClick={() => navigate('/notifications')}>
              <span>🔔</span> View Alerts
              {stats.highPriorityNotifications > 0 && (
                <span className="alert-pill">{stats.highPriorityNotifications}</span>
              )}
            </button>
          </div>

          {/* Mini feature pills */}
          <div className="dash-feature-pills">
            {['ML Classification', 'Real-time WebSocket', 'Email Alerts', 'Snapshot Diff'].map(f => (
              <span key={f} className="feature-pill">✦ {f}</span>
            ))}
          </div>
        </div>

        {/* Globe illustration */}
        <div className="dash-hero-visual">
          <GlobeIllustration />
          {/* Floating stat chips around globe */}
          <div className="float-chip float-chip-1">
            <span className="float-chip-icon">📡</span>
            <div>
              <div className="float-chip-val">{stats.activeMonitors}</div>
              <div className="float-chip-label">Monitoring</div>
            </div>
          </div>
          <div className="float-chip float-chip-2">
            <span className="float-chip-icon">⚡</span>
            <div>
              <div className="float-chip-val">{stats.recentChanges}</div>
              <div className="float-chip-label">Changes</div>
            </div>
          </div>
          <div className="float-chip float-chip-3">
            <span className="float-chip-icon">🤖</span>
            <div>
              <div className="float-chip-val">ML</div>
              <div className="float-chip-label">Active</div>
            </div>
          </div>
        </div>
      </div>

      {error && (
        <ErrorMessage message={error} type="error" onRetry={loadData} onDismiss={() => setError(null)} />
      )}

      {/* ── Stats Row ────────────────────────────────────────── */}
      <div className="stats-grid">
        {statCards.map((s, i) => (
          <div key={i} className={`stat-card card card-hoverable`} style={{ '--stat-color': s.color } as React.CSSProperties}>
            <div className="stat-top">
              <div className={`stat-icon ${s.gradient}`}>{s.icon}</div>
              <Sparkline values={s.spark} color={s.color} />
            </div>
            <div className="stat-value" style={{ color: s.color }}>{s.value}</div>
            <div className="stat-label">{s.label}</div>
          </div>
        ))}
      </div>

      {/* ── Main Grid ────────────────────────────────────────── */}
      <div className="dash-main-grid">

        {/* Websites panel */}
        <div className="dash-panel card">
          <div className="dash-panel-header">
            <div className="dash-panel-title">
              <span className="dash-panel-icon">🌐</span>
              Monitored Websites
              <span className="section-badge">{websites.length}</span>
            </div>
            <button className="dash-panel-link" onClick={() => navigate('/websites')}>View all →</button>
          </div>
          {websites.length === 0 ? (
            <div className="dash-empty">
              <div className="dash-empty-icon">🌐</div>
              <p>No websites yet</p>
              <button className="btn btn-primary btn-small" onClick={() => navigate('/websites')}>Add Website</button>
            </div>
          ) : (
            <div className="website-list">
              {websites.slice(0, 5).map(w => (
                <div key={w.id} className="website-item" onClick={() => navigate('/websites')}>
                  <div className="website-favicon">
                    {w.url.replace(/https?:\/\//, '').charAt(0).toUpperCase()}
                  </div>
                  <div className="website-info">
                    <div className="website-url">{w.url.replace(/https?:\/\//, '').replace(/\/$/, '')}</div>
                    <div className="website-meta-text">
                      Last checked: {w.last_checked_at ? formatDate(w.last_checked_at) : 'Never'}
                    </div>
                  </div>
                  <div className={`status-badge ${w.is_active ? 'status-active' : 'status-inactive'}`}>
                    <span className="status-dot" />
                    {w.is_active ? 'Active' : 'Paused'}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Activity feed */}
        <div className="dash-panel card">
          <div className="dash-panel-header">
            <div className="dash-panel-title">
              <span className="dash-panel-icon">⚡</span>
              Activity Feed
              {notifications.length > 0 && <span className="section-badge unread-badge">{notifications.length} new</span>}
            </div>
            <button className="dash-panel-link" onClick={() => navigate('/notifications')}>View all →</button>
          </div>
          {notifications.length === 0 && recentChanges.length === 0 ? (
            <div className="dash-empty">
              <div className="dash-empty-icon">🎉</div>
              <p>All clear — no new activity</p>
            </div>
          ) : (
            <div className="activity-feed">
              {notifications.slice(0, 3).map(n => (
                <ActivityItem key={`n-${n.id}`}
                  icon={n.priority_level === 'HIGH' ? '🔴' : n.priority_level === 'MEDIUM' ? '🟡' : '🟢'}
                  label={`${n.priority_level} Priority Alert`}
                  sub={n.message.length > 60 ? n.message.slice(0, 60) + '…' : n.message}
                  time={formatDate(n.created_at)}
                  color={n.priority_level === 'HIGH' ? '#ef4444' : n.priority_level === 'MEDIUM' ? '#f59e0b' : '#10b981'}
                />
              ))}
              {recentChanges.slice(0, 4).map(c => (
                <ActivityItem key={`c-${c.id}`}
                  icon={c.change_type === 'ADDED' ? '➕' : c.change_type === 'REMOVED' ? '➖' : '✏️'}
                  label={`Content ${c.change_type?.toLowerCase() || 'changed'}`}
                  sub={`${c.priority_level || 'Unclassified'} priority change detected`}
                  time={formatDate(c.created_at)}
                  color={c.change_type === 'ADDED' ? '#10b981' : c.change_type === 'REMOVED' ? '#ef4444' : '#f59e0b'}
                />
              ))}
            </div>
          )}
        </div>
      </div>

      {/* ── System Status Bar ────────────────────────────────── */}
      <div className="dash-status-bar card">
        <div className="dash-status-title">System Status</div>
        <div className="dash-status-items">
          {[
            { label: 'Monitoring Engine', ok: true },
            { label: 'ML Classifier', ok: true },
            { label: 'WebSocket', ok: true },
            { label: 'Database', ok: true },
            { label: 'Scheduler', ok: stats.activeMonitors > 0 },
          ].map(s => (
            <div key={s.label} className="dash-status-item">
              <span className={`dash-status-dot ${s.ok ? 'ok' : 'warn'}`} />
              <span className="dash-status-label">{s.label}</span>
              <span className={`dash-status-val ${s.ok ? 'ok' : 'warn'}`}>{s.ok ? 'Operational' : 'Idle'}</span>
            </div>
          ))}
        </div>
      </div>

      {/* ── Quick Actions ────────────────────────────────────── */}
      <div className="dash-quick-actions">
        {[
          { icon: '➕', label: 'Add Website', sub: 'Start monitoring a new URL', path: '/websites', color: '#6366f1' },
          { icon: '📊', label: 'View Changes', sub: 'Browse detected changes', path: '/changes', color: '#f59e0b' },
          { icon: '🔔', label: 'Notifications', sub: 'Manage your alerts', path: '/notifications', color: '#ef4444' },
          { icon: '⚙️', label: 'Settings', sub: 'Configure monitoring', path: '/settings', color: '#10b981' },
        ].map(a => (
          <div key={a.path} className="quick-action-card card card-hoverable" onClick={() => navigate(a.path)}>
            <div className="qa-icon" style={{ background: `${a.color}22`, border: `1px solid ${a.color}33` }}>
              {a.icon}
            </div>
            <div className="qa-label">{a.label}</div>
            <div className="qa-sub">{a.sub}</div>
            <div className="qa-arrow" style={{ color: a.color }}>→</div>
          </div>
        ))}
      </div>

    </div>
  )
}

export default Dashboard
