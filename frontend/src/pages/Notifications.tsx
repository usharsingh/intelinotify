import { useState, useEffect } from 'react'
import { notificationService } from '../services/notificationService'
import { websiteService } from '../services/websiteService'
import { toast } from 'react-toastify'
import { Card, Button, Select, LoadingSpinner, ErrorMessage } from '../components'
import '../styles/Notifications.css'

interface Notification {
  id: number
  priority_level: string
  message: string
  delivery_status: string
  is_read: boolean
  created_at: string
  sent_at: string | null
  website_id?: number
  change_id?: number
}

function Notifications() {
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [websites, setWebsites] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  
  // Filters
  const [readFilter, setReadFilter] = useState<string>('all')
  const [priorityFilter, setPriorityFilter] = useState<string>('all')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [dateRange, setDateRange] = useState<string>('all')

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      setLoading(true)
      setError(null)

      const [notificationsData, websitesData] = await Promise.all([
        notificationService.getNotifications(),
        websiteService.getAll(0, 100)
      ])

      setNotifications(notificationsData)
      setWebsites(websitesData.websites)
    } catch (err) {
      console.error(err)
      setError('Failed to load notifications. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const markAsRead = async (id: number) => {
    try {
      await notificationService.markAsRead(id)
      setNotifications(notifications.map(n => 
        n.id === id ? { ...n, is_read: true } : n
      ))
      toast.success('Marked as read')
    } catch (error) {
      toast.error('Failed to mark as read')
      console.error(error)
    }
  }

  const markAllAsRead = async () => {
    try {
      await notificationService.markAllAsRead()
      setNotifications(notifications.map(n => ({ ...n, is_read: true })))
      toast.success('All notifications marked as read')
    } catch (error) {
      toast.error('Failed to mark all as read')
      console.error(error)
    }
  }

  const deleteNotification = async (id: number) => {
    if (!confirm('Are you sure you want to delete this notification?')) return
    
    try {
      await notificationService.deleteNotification(id)
      setNotifications(notifications.filter(n => n.id !== id))
      toast.success('Notification deleted')
    } catch (error) {
      toast.error('Failed to delete notification')
      console.error(error)
    }
  }

  const clearFilters = () => {
    setReadFilter('all')
    setPriorityFilter('all')
    setStatusFilter('all')
    setDateRange('all')
  }

  const filteredNotifications = notifications.filter(notification => {
    // Read filter
    if (readFilter === 'unread' && notification.is_read) return false
    if (readFilter === 'read' && !notification.is_read) return false

    // Priority filter
    if (priorityFilter !== 'all' && notification.priority_level !== priorityFilter) return false

    // Status filter
    if (statusFilter !== 'all' && notification.delivery_status !== statusFilter) return false

    // Date range filter
    if (dateRange !== 'all') {
      const now = new Date()
      const notifDate = new Date(notification.created_at)
      const cutoff = new Date()
      
      switch (dateRange) {
        case 'today':
          cutoff.setHours(0, 0, 0, 0)
          break
        case 'week':
          cutoff.setDate(now.getDate() - 7)
          break
        case 'month':
          cutoff.setMonth(now.getMonth() - 1)
          break
      }

      if (notifDate < cutoff) return false
    }

    return true
  })

  const unreadCount = notifications.filter(n => !n.is_read).length

  const getPriorityIcon = (priority: string) => {
    switch (priority.toUpperCase()) {
      case 'HIGH': return '🔴'
      case 'MEDIUM': return '🟡'
      case 'LOW': return '🟢'
      default: return '⚪'
    }
  }

  const getPriorityColor = (priority: string) => {
    switch (priority.toUpperCase()) {
      case 'HIGH': return 'danger'
      case 'MEDIUM': return 'warning'
      case 'LOW': return 'success'
      default: return 'default'
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'sent': return '✅'
      case 'pending': return '⏳'
      case 'failed': return '❌'
      default: return '📧'
    }
  }

  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMs / 3600000)
    const diffDays = Math.floor(diffMs / 86400000)

    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    if (diffHours < 24) return `${diffHours}h ago`
    if (diffDays < 7) return `${diffDays}d ago`
    return date.toLocaleDateString()
  }

  if (loading) {
    return <LoadingSpinner fullScreen message="Loading notifications..." />
  }

  return (
    <div className="notifications-page">
      <div className="page-header">
        <div>
          <h1>Notifications</h1>
          <p className="page-subtitle">
            {unreadCount > 0 ? `${unreadCount} unread notification${unreadCount > 1 ? 's' : ''}` : 'All caught up!'}
          </p>
        </div>
        <div className="header-actions">
          <Button variant="secondary" size="small" onClick={loadData}>
            🔄 Refresh
          </Button>
          {unreadCount > 0 && (
            <Button variant="primary" size="small" onClick={markAllAsRead}>
              ✓ Mark All as Read
            </Button>
          )}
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

      {/* Filter Bar */}
      <Card className="filter-card">
        <div className="filter-grid">
          <Select
            label="Read Status"
            value={readFilter}
            onChange={(e) => setReadFilter(e.target.value)}
            options={[
              { value: 'all', label: 'All Notifications' },
              { value: 'unread', label: `Unread (${unreadCount})` },
              { value: 'read', label: 'Read' },
            ]}
          />

          <Select
            label="Priority"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            options={[
              { value: 'all', label: 'All Priorities' },
              { value: 'HIGH', label: '🔴 High' },
              { value: 'MEDIUM', label: '🟡 Medium' },
              { value: 'LOW', label: '🟢 Low' },
            ]}
          />

          <Select
            label="Delivery Status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            options={[
              { value: 'all', label: 'All Status' },
              { value: 'sent', label: '✅ Sent' },
              { value: 'pending', label: '⏳ Pending' },
              { value: 'failed', label: '❌ Failed' },
            ]}
          />

          <Select
            label="Date Range"
            value={dateRange}
            onChange={(e) => setDateRange(e.target.value)}
            options={[
              { value: 'all', label: 'All Time' },
              { value: 'today', label: 'Today' },
              { value: 'week', label: 'Last 7 Days' },
              { value: 'month', label: 'Last 30 Days' },
            ]}
          />
        </div>

        <div className="filter-actions">
          <span className="filter-count">
            Showing {filteredNotifications.length} of {notifications.length} notifications
          </span>
          {(readFilter !== 'all' || priorityFilter !== 'all' || statusFilter !== 'all' || dateRange !== 'all') && (
            <Button variant="secondary" size="small" onClick={clearFilters}>
              Clear Filters
            </Button>
          )}
        </div>
      </Card>

      {/* Notifications List */}
      {filteredNotifications.length === 0 ? (
        <div className="empty-state">
          {notifications.length === 0 ? (
            <>
              <div className="empty-icon">🔔</div>
              <h3>No notifications yet</h3>
              <p>Notifications will appear here when changes are detected on your monitored websites</p>
            </>
          ) : (
            <>
              <div className="empty-icon">🔍</div>
              <h3>No notifications match your filters</h3>
              <p>Try adjusting your filters to see more results</p>
              <Button variant="secondary" onClick={clearFilters}>
                Clear Filters
              </Button>
            </>
          )}
        </div>
      ) : (
        <div className="notifications-list">
          {filteredNotifications.map(notification => (
            <Card 
              key={notification.id} 
              className={`notification-card ${!notification.is_read ? 'unread' : ''}`}
            >
              <div className="notification-indicator"></div>
              
              <div className="notification-content">
                <div className="notification-header">
                  <div className="notification-badges">
                    <span className={`priority-badge priority-${notification.priority_level.toLowerCase()}`}>
                      {getPriorityIcon(notification.priority_level)} {notification.priority_level}
                    </span>
                    <span className={`status-badge status-${notification.delivery_status}`}>
                      {getStatusIcon(notification.delivery_status)} {notification.delivery_status}
                    </span>
                  </div>
                  <span className="notification-date">{formatDate(notification.created_at)}</span>
                </div>

                <div className="notification-message">
                  {notification.message}
                </div>

                {notification.sent_at && (
                  <div className="notification-meta">
                    <span className="meta-label">Sent:</span>
                    <span className="meta-value">{formatDate(notification.sent_at)}</span>
                  </div>
                )}

                <div className="notification-actions">
                  {!notification.is_read && (
                    <Button 
                      variant="secondary"
                      size="small"
                      onClick={() => markAsRead(notification.id)}
                    >
                      ✓ Mark as Read
                    </Button>
                  )}
                  <Button 
                    variant="danger"
                    size="small"
                    onClick={() => deleteNotification(notification.id)}
                  >
                    🗑️ Delete
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}

export default Notifications
