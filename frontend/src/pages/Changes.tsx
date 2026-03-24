import { useState, useEffect } from 'react'
import { websiteService } from '../services/websiteService'
import { changeService, Change } from '../services/changeService'
import { Card, Modal, Button, Select, LoadingSpinner, ErrorMessage } from '../components'
import '../styles/Changes.css'

interface ChangeWithMeta extends Change {
  website_id: number
  website_url?: string
}

function Changes() {
  const [changes, setChanges] = useState<ChangeWithMeta[]>([])
  const [filteredChanges, setFilteredChanges] = useState<ChangeWithMeta[]>([])
  const [websites, setWebsites] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedChange, setSelectedChange] = useState<ChangeWithMeta | null>(null)
  
  // Filters
  const [typeFilter, setTypeFilter] = useState<string>('all')
  const [priorityFilter, setPriorityFilter] = useState<string>('all')
  const [websiteFilter, setWebsiteFilter] = useState<string>('all')
  const [dateRange, setDateRange] = useState<string>('all')

  useEffect(() => {
    loadData()
  }, [])

  useEffect(() => {
    applyFilters()
  }, [changes, typeFilter, priorityFilter, websiteFilter, dateRange])

  const loadData = async () => {
    try {
      setLoading(true)
      setError(null)

      const websitesData = await websiteService.getAll(0, 100)
      setWebsites(websitesData.websites)

      // Fetch all changes in parallel (not sequentially)
      const websiteIds = websitesData.websites.map((w: any) => w.id)
      const allChanges = await changeService.getAllChanges(websiteIds)

      // Attach website URL to each change
      const websiteMap = Object.fromEntries(websitesData.websites.map((w: any) => [w.id, w.url]))
      const changesWithUrl = allChanges.map(c => ({
        ...c,
        website_url: websiteMap[c.website_id]
      }))

      setChanges(changesWithUrl)
    } catch (err) {
      console.error(err)
      setError('Failed to load changes. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const applyFilters = () => {
    let filtered = [...changes]

    // Type filter
    if (typeFilter !== 'all') {
      filtered = filtered.filter(c => c.change_type === typeFilter)
    }

    // Priority filter
    if (priorityFilter !== 'all') {
      filtered = filtered.filter(c => c.priority_level === priorityFilter)
    }

    // Website filter
    if (websiteFilter !== 'all') {
      filtered = filtered.filter(c => c.website_id === parseInt(websiteFilter))
    }

    // Date range filter
    if (dateRange !== 'all') {
      const now = new Date()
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

      filtered = filtered.filter(c => new Date(c.created_at) >= cutoff)
    }

    setFilteredChanges(filtered)
  }

  const clearFilters = () => {
    setTypeFilter('all')
    setPriorityFilter('all')
    setWebsiteFilter('all')
    setDateRange('all')
  }

  const getChangeTypeIcon = (type: string) => {
    switch (type) {
      case 'added': return '➕'
      case 'removed': return '➖'
      case 'modified': return '✏️'
      default: return '📝'
    }
  }

  const getPriorityColor = (priority: string | null) => {
    switch (priority?.toUpperCase()) {
      case 'HIGH': return '#ef4444'
      case 'MEDIUM': return '#f59e0b'
      case 'LOW': return '#10b981'
      default: return '#6b7280'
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

  const highlightDiff = (oldText: string | null, newText: string | null) => {
    if (!oldText && newText) {
      return <span className="diff-added">{newText}</span>
    }
    if (oldText && !newText) {
      return <span className="diff-removed">{oldText}</span>
    }
    if (oldText && newText) {
      return (
        <>
          <span className="diff-removed">{oldText}</span>
          <span className="diff-arrow"> → </span>
          <span className="diff-added">{newText}</span>
        </>
      )
    }
    return null
  }

  if (loading) {
    return <LoadingSpinner fullScreen message="Loading changes..." />
  }

  return (
    <div className="changes-page">
      <div className="page-header">
        <div>
          <h1>Changes</h1>
          <p className="page-subtitle">Track all detected changes across your websites</p>
        </div>
        <Button variant="secondary" size="small" onClick={loadData}>
          🔄 Refresh
        </Button>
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
            label="Change Type"
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            options={[
              { value: 'all', label: 'All Types' },
              { value: 'added', label: '➕ Added' },
              { value: 'modified', label: '✏️ Modified' },
              { value: 'removed', label: '➖ Removed' },
            ]}
          />

          <Select
            label="Priority"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            options={[
              { value: 'all', label: 'All Priorities' },
              { value: 'HIGH', label: 'High' },
              { value: 'MEDIUM', label: 'Medium' },
              { value: 'LOW', label: 'Low' },
            ]}
          />

          <Select
            label="Website"
            value={websiteFilter}
            onChange={(e) => setWebsiteFilter(e.target.value)}
            options={[
              { value: 'all', label: 'All Websites' },
              ...websites.map(w => ({ value: w.id.toString(), label: w.url }))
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
            Showing {filteredChanges.length} of {changes.length} changes
          </span>
          {(typeFilter !== 'all' || priorityFilter !== 'all' || websiteFilter !== 'all' || dateRange !== 'all') && (
            <Button variant="secondary" size="small" onClick={clearFilters}>
              Clear Filters
            </Button>
          )}
        </div>
      </Card>
      {/* Changes List */}
      {filteredChanges.length === 0 ? (
        <div className="empty-state">
          {changes.length === 0 ? (
            <>
              <div className="empty-icon">📊</div>
              <h3>No changes detected yet</h3>
              <p>Changes will appear here when your monitored websites are updated</p>
            </>
          ) : (
            <>
              <div className="empty-icon">🔍</div>
              <h3>No changes match your filters</h3>
              <p>Try adjusting your filters to see more results</p>
              <Button variant="secondary" onClick={clearFilters}>
                Clear Filters
              </Button>
            </>
          )}
        </div>
      ) : (
        <div className="changes-grid">
          {filteredChanges.map(change => (
            <Card 
              key={change.id} 
              className="change-card"
              hoverable
              onClick={() => setSelectedChange(change)}
            >
              <div className="change-header">
                <div className="change-badges">
                  <span className={`type-badge type-${change.change_type}`}>
                    {getChangeTypeIcon(change.change_type)} {change.change_type}
                  </span>
                  <span 
                    className="priority-badge"
                    style={{ 
                      backgroundColor: `${getPriorityColor(change.priority_level)}20`,
                      color: getPriorityColor(change.priority_level)
                    }}
                  >
                    {change.priority_level || 'UNCLASSIFIED'}
                  </span>
                </div>
                <span className="change-date">{formatDate(change.created_at)}</span>
              </div>

              <div className="change-content">
                <div className="change-diff">
                  {highlightDiff(change.old_sentence, change.new_sentence)}
                </div>
                
                <div className="change-meta">
                  <div className="confidence-bar-container">
                    <span className="meta-label">Confidence:</span>
                    <div className="confidence-bar">
                      <div 
                        className="confidence-fill"
                        style={{ 
                          width: `${(change.confidence || 0) * 100}%`,
                          backgroundColor: getPriorityColor(change.priority_level)
                        }}
                      ></div>
                    </div>
                    <span className="meta-value">{((change.confidence || 0) * 100).toFixed(0)}%</span>
                  </div>
                </div>
              </div>

              {change.website_url && (
                <div className="change-footer">
                  <span className="website-link">🌐 {change.website_url}</span>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}

      {/* Change Detail Modal */}
      <Modal
        isOpen={!!selectedChange}
        onClose={() => setSelectedChange(null)}
        title="Change Details"
        size="large"
      >
        {selectedChange && (
          <div className="change-details">
            <div className="detail-row">
              <div className="detail-group">
                <label>Type</label>
                <span className={`type-badge type-${selectedChange.change_type}`}>
                  {getChangeTypeIcon(selectedChange.change_type)} {selectedChange.change_type}
                </span>
              </div>

              <div className="detail-group">
                <label>Priority</label>
                <span 
                  className="priority-badge"
                  style={{ 
                    backgroundColor: `${getPriorityColor(selectedChange.priority_level)}20`,
                    color: getPriorityColor(selectedChange.priority_level)
                  }}
                >
                  {selectedChange.priority_level || 'UNCLASSIFIED'}
                </span>
              </div>

              <div className="detail-group">
                <label>Detected</label>
                <span>{new Date(selectedChange.created_at).toLocaleString()}</span>
              </div>

              <div className="detail-group">
                <label>Position</label>
                <span>Line {selectedChange.position}</span>
              </div>
            </div>

            {selectedChange.website_url && (
              <div className="detail-group full-width">
                <label>Website</label>
                <span className="website-url">🌐 {selectedChange.website_url}</span>
              </div>
            )}

            {selectedChange.old_sentence && (
              <div className="detail-group full-width">
                <label>Previous Content</label>
                <div className="content-box removed">{selectedChange.old_sentence}</div>
              </div>
            )}

            {selectedChange.new_sentence && (
              <div className="detail-group full-width">
                <label>New Content</label>
                <div className="content-box added">{selectedChange.new_sentence}</div>
              </div>
            )}

            <div className="detail-group full-width">
              <label>ML Confidence Score</label>
              <div className="confidence-detail">
                <div className="confidence-bar large">
                  <div 
                    className="confidence-fill"
                    style={{ 
                      width: `${(selectedChange.confidence || 0) * 100}%`,
                      backgroundColor: getPriorityColor(selectedChange.priority_level)
                    }}
                  ></div>
                </div>
                <span className="confidence-percent">{((selectedChange.confidence || 0) * 100).toFixed(1)}%</span>
              </div>
              <p className="confidence-help">
                This score indicates how confident the ML model is that this change is important.
              </p>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

export default Changes
