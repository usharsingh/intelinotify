import { useState, useEffect } from 'react'
import { websiteService, Website, snapshotService, Snapshot } from '../services'
import { toast } from 'react-toastify'
import { Card, Modal, Button, Input, Select, LoadingSpinner, ErrorMessage } from '../components'
import '../styles/Websites.css'

function Websites() {
  const [websites, setWebsites] = useState<Website[]>([])
  const [filteredWebsites, setFilteredWebsites] = useState<Website[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showModal, setShowModal] = useState(false)
  const [showSnapshotsModal, setShowSnapshotsModal] = useState(false)
  const [selectedWebsite, setSelectedWebsite] = useState<Website | null>(null)
  const [snapshots, setSnapshots] = useState<Snapshot[]>([])
  const [loadingSnapshots, setLoadingSnapshots] = useState(false)
  const [selectedSnapshot, setSelectedSnapshot] = useState<Snapshot | null>(null)
  const [compareMode, setCompareMode] = useState(false)
  const [compareSelection, setCompareSelection] = useState<number[]>([])
  const [diffData, setDiffData] = useState<any | null>(null)
  const [loadingDiff, setLoadingDiff] = useState(false)
  const [editingWebsite, setEditingWebsite] = useState<Website | null>(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>('all')
  const [formData, setFormData] = useState({
    url: '',
    monitoring_interval: 3600,
    is_active: true
  })
  const [formErrors, setFormErrors] = useState<Record<string, string>>({})

  useEffect(() => {
    loadWebsites()
  }, [])

  useEffect(() => {
    filterWebsites()
  }, [websites, searchQuery, statusFilter])

  const filterWebsites = () => {
    let filtered = websites

    // Apply search filter
    if (searchQuery) {
      filtered = filtered.filter(w => 
        w.url.toLowerCase().includes(searchQuery.toLowerCase())
      )
    }

    // Apply status filter
    if (statusFilter !== 'all') {
      filtered = filtered.filter(w => 
        statusFilter === 'active' ? w.is_active : !w.is_active
      )
    }

    setFilteredWebsites(filtered)
  }

  const loadWebsites = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await websiteService.getAll()
      setWebsites(data.websites)
    } catch (err) {
      console.error(err)
      setError('Failed to load websites. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const validateForm = (): boolean => {
    const errors: Record<string, string> = {}

    if (!formData.url) {
      errors.url = 'URL is required'
    } else if (!/^https?:\/\/.+/.test(formData.url)) {
      errors.url = 'Please enter a valid URL (must start with http:// or https://)'
    }

    if (formData.monitoring_interval < 60) {
      errors.monitoring_interval = 'Interval must be at least 60 seconds'
    }

    setFormErrors(errors)
    return Object.keys(errors).length === 0
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!validateForm()) {
      return
    }
    
    try {
      if (editingWebsite) {
        await websiteService.update(editingWebsite.id, formData)
        toast.success('Website updated successfully')
      } else {
        await websiteService.create(formData)
        toast.success('Website added successfully')
      }
      
      closeModal()
      loadWebsites()
    } catch (error: any) {
      const message = error.response?.data?.detail || 
        (editingWebsite ? 'Failed to update website' : 'Failed to add website')
      toast.error(message)
      console.error(error)
    }
  }

  const closeModal = () => {
    setShowModal(false)
    setEditingWebsite(null)
    setFormData({ url: '', monitoring_interval: 3600, is_active: true })
    setFormErrors({})
  }

  const openAddModal = () => {
    setEditingWebsite(null)
    setFormData({ url: '', monitoring_interval: 3600, is_active: true })
    setFormErrors({})
    setShowModal(true)
  }

  const handleEdit = (website: Website) => {
    setEditingWebsite(website)
    setFormData({
      url: website.url,
      monitoring_interval: website.monitoring_interval,
      is_active: website.is_active
    })
    setFormErrors({})
    setShowModal(true)
  }

  const handleDelete = async (id: number, url: string) => {
    if (!confirm(`Are you sure you want to delete monitoring for ${url}?`)) return
    
    try {
      await websiteService.delete(id)
      toast.success('Website deleted successfully')
      loadWebsites()
    } catch (error) {
      toast.error('Failed to delete website')
      console.error(error)
    }
  }

  const handleCheckNow = async (id: number) => {
    try {
      await websiteService.triggerCheck(id)
      toast.success('Check triggered successfully')
      setTimeout(loadWebsites, 2000)
    } catch (error) {
      toast.error('Failed to trigger check')
      console.error(error)
    }
  }

  const handleToggleActive = async (website: Website) => {
    try {
      await websiteService.update(website.id, {
        is_active: !website.is_active
      })
      toast.success(`Website ${!website.is_active ? 'activated' : 'deactivated'}`)
      loadWebsites()
    } catch (error) {
      toast.error('Failed to update website status')
      console.error(error)
    }
  }

  const formatInterval = (seconds: number) => {
    if (seconds < 60) return `${seconds}s`
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m`
    return `${Math.floor(seconds / 3600)}h`
  }

  const formatDate = (date: string | null) => {
    if (!date) return 'Never'
    return new Date(date).toLocaleString()
  }

  const handleViewSnapshots = async (website: Website) => {
    setSelectedWebsite(website)
    setShowSnapshotsModal(true)
    setLoadingSnapshots(true)
    
    try {
      const data = await snapshotService.getWebsiteSnapshots(website.id, 50)
      setSnapshots(data)
    } catch (error) {
      toast.error('Failed to load snapshots')
      console.error(error)
    } finally {
      setLoadingSnapshots(false)
    }
  }

  const handleViewSnapshotContent = (snapshot: Snapshot) => {
    setSelectedSnapshot(snapshot)
  }

  const closeSnapshotsModal = () => {
    setShowSnapshotsModal(false)
    setSelectedWebsite(null)
    setSnapshots([])
    setSelectedSnapshot(null)
    setCompareMode(false)
    setCompareSelection([])
    setDiffData(null)
  }

  const handleCompareToggle = (id: number) => {
    setCompareSelection(prev => {
      if (prev.includes(id)) return prev.filter(x => x !== id)
      if (prev.length >= 2) return [prev[1], id]
      return [...prev, id]
    })
  }

  const handleRunDiff = async () => {
    if (compareSelection.length !== 2) return
    setLoadingDiff(true)
    try {
      const { default: api } = await import('../services/api')
      const r = await api.get(`/api/snapshots/diff?snapshot1=${compareSelection[0]}&snapshot2=${compareSelection[1]}`)
      setDiffData(r.data)
    } catch {
      toast.error('Failed to load diff')
    } finally {
      setLoadingDiff(false)
    }
  }

  if (loading) {
    return <LoadingSpinner fullScreen message="Loading websites..." />
  }

  return (
    <div className="websites-page">
      <div className="page-header">
        <div>
          <h1>Websites</h1>
          <p className="page-subtitle">Manage your monitored websites</p>
        </div>
        <Button onClick={openAddModal} icon={<span>+</span>}>
          Add Website
        </Button>
      </div>

      {error && (
        <ErrorMessage
          message={error}
          type="error"
          onRetry={loadWebsites}
          onDismiss={() => setError(null)}
        />
      )}

      {/* Search and Filter Bar */}
      <div className="filter-bar">
        <Input
          type="text"
          placeholder="Search websites..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          icon={<span>🔍</span>}
          className="search-input"
        />
        <div className="filter-buttons">
          <button
            className={`filter-btn ${statusFilter === 'all' ? 'active' : ''}`}
            onClick={() => setStatusFilter('all')}
          >
            All ({websites.length})
          </button>
          <button
            className={`filter-btn ${statusFilter === 'active' ? 'active' : ''}`}
            onClick={() => setStatusFilter('active')}
          >
            Active ({websites.filter(w => w.is_active).length})
          </button>
          <button
            className={`filter-btn ${statusFilter === 'inactive' ? 'active' : ''}`}
            onClick={() => setStatusFilter('inactive')}
          >
            Inactive ({websites.filter(w => !w.is_active).length})
          </button>
        </div>
      </div>
      {/* Websites Grid */}
      {filteredWebsites.length === 0 ? (
        <div className="empty-state">
          {websites.length === 0 ? (
            <>
              <div className="empty-icon">🌐</div>
              <h3>No websites yet</h3>
              <p>Add your first website to start monitoring</p>
              <Button onClick={openAddModal}>Add Website</Button>
            </>
          ) : (
            <>
              <div className="empty-icon">🔍</div>
              <h3>No websites found</h3>
              <p>Try adjusting your search or filters</p>
              <Button variant="secondary" onClick={() => {
                setSearchQuery('')
                setStatusFilter('all')
              }}>
                Clear Filters
              </Button>
            </>
          )}
        </div>
      ) : (
        <div className="websites-grid">
          {filteredWebsites.map(website => (
            <Card key={website.id} className="website-card" hoverable>
              <div className="website-header">
                <div className="website-status">
                  <span className={`status-badge ${website.is_active ? 'status-active' : 'status-inactive'}`}>
                    <span className="status-dot"></span>
                    {website.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
                <div className="website-actions">
                  <button 
                    className="btn-icon"
                    onClick={() => handleCheckNow(website.id)}
                    title="Check now"
                  >
                    🔄
                  </button>
                  <button 
                    className="btn-icon"
                    onClick={() => handleEdit(website)}
                    title="Edit"
                  >
                    ✏️
                  </button>
                  <button 
                    className="btn-icon btn-icon-danger"
                    onClick={() => handleDelete(website.id, website.url)}
                    title="Delete"
                  >
                    🗑️
                  </button>
                </div>
              </div>

              <div className="website-content">
                <h3 className="website-url">{website.url}</h3>
                
                <div className="website-meta">
                  <div className="meta-item">
                    <span className="meta-label">Interval</span>
                    <span className="meta-value">{formatInterval(website.monitoring_interval)}</span>
                  </div>
                  <div className="meta-item">
                    <span className="meta-label">Last Checked</span>
                    <span className="meta-value">{formatDate(website.last_checked_at)}</span>
                  </div>
                  <div className="meta-item">
                    <span className="meta-label">Added</span>
                    <span className="meta-value">{formatDate(website.created_at)}</span>
                  </div>
                </div>
              </div>

              <div className="website-footer">
                <Button 
                  variant={website.is_active ? 'secondary' : 'success'}
                  size="small"
                  onClick={() => handleToggleActive(website)}
                >
                  {website.is_active ? 'Pause' : 'Resume'}
                </Button>
                <Button 
                  variant="secondary"
                  size="small"
                  onClick={() => handleViewSnapshots(website)}
                >
                  📸 Snapshots
                </Button>
                <Button 
                  variant="secondary"
                  size="small"
                  onClick={() => window.location.href = `/changes?website=${website.id}`}
                >
                  View Changes
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Add/Edit Modal */}
      <Modal
        isOpen={showModal}
        onClose={closeModal}
        title={editingWebsite ? 'Edit Website' : 'Add Website'}
        size="medium"
        footer={
          <>
            <Button variant="secondary" onClick={closeModal}>
              Cancel
            </Button>
            <Button onClick={handleSubmit}>
              {editingWebsite ? 'Update' : 'Add'} Website
            </Button>
          </>
        }
      >
        <form onSubmit={handleSubmit} className="website-form">
          <Input
            label="Website URL"
            type="url"
            value={formData.url}
            onChange={(e) => setFormData({ ...formData, url: e.target.value })}
            placeholder="https://example.com"
            error={formErrors.url}
            helperText="Enter the full URL including http:// or https://"
            required
          />

          <Select
            label="Monitoring Interval"
            value={formData.monitoring_interval}
            onChange={(e) => setFormData({ ...formData, monitoring_interval: parseInt(e.target.value) })}
            options={[
              { value: 300, label: '5 minutes' },
              { value: 600, label: '10 minutes' },
              { value: 1800, label: '30 minutes' },
              { value: 3600, label: '1 hour' },
              { value: 7200, label: '2 hours' },
              { value: 21600, label: '6 hours' },
              { value: 43200, label: '12 hours' },
              { value: 86400, label: '24 hours' },
            ]}
            error={formErrors.monitoring_interval}
            helperText="How often should we check this website?"
          />

          <div className="checkbox-group">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={formData.is_active}
                onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
              />
              <span>Active (start monitoring immediately)</span>
            </label>
          </div>
        </form>
      </Modal>

      {/* Snapshots Modal */}
      <Modal
        isOpen={showSnapshotsModal}
        onClose={closeSnapshotsModal}
        title={`Snapshots - ${selectedWebsite?.url || ''}`}
        size="large"
      >
        {loadingSnapshots ? (
          <LoadingSpinner message="Loading snapshots..." />
        ) : diffData ? (
          <div className="diff-view">
            <div className="diff-header">
              <Button variant="secondary" size="small" onClick={() => setDiffData(null)}>← Back</Button>
              <span>+{diffData.total_added} added &nbsp; -{diffData.total_removed} removed</span>
            </div>
            <div className="diff-body">
              {diffData.diff.map((line: any, i: number) => (
                <div key={i} className={`diff-line diff-${line.type}`}>
                  <span className="diff-marker">{line.type === 'added' ? '+' : line.type === 'removed' ? '-' : ' '}</span>
                  <span>{line.text}</span>
                </div>
              ))}
            </div>
          </div>
        ) : selectedSnapshot ? (
          <div className="snapshot-detail">
            <div className="snapshot-detail-header">
              <Button 
                variant="secondary" 
                size="small"
                onClick={() => setSelectedSnapshot(null)}
              >
                ← Back to List
              </Button>
              <div className="snapshot-info">
                <span>Captured: {formatDate(selectedSnapshot.captured_at)}</span>
                <span>Hash: {selectedSnapshot.content_hash.substring(0, 12)}...</span>
              </div>
            </div>
            <div className="snapshot-content">
              <h4>Extracted Text</h4>
              <div className="snapshot-text">
                {selectedSnapshot.extracted_text || 'No text content'}
              </div>
              <details>
                <summary>View Raw HTML</summary>
                <pre className="snapshot-html">
                  {selectedSnapshot.raw_html}
                </pre>
              </details>
            </div>
          </div>
        ) : snapshots.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">📸</div>
            <h3>No snapshots yet</h3>
            <p>Snapshots will appear here after the first check</p>
          </div>
        ) : (
          <div className="snapshots-list">
            <div className="snapshots-toolbar">
              <p className="snapshots-count">Showing {snapshots.length} most recent snapshots</p>
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <label className="toggle-label" style={{ fontSize: '13px' }}>
                  <input type="checkbox" checked={compareMode} onChange={(e) => { setCompareMode(e.target.checked); setCompareSelection([]); setDiffData(null) }} />
                  <span>Compare mode</span>
                </label>
                {compareMode && compareSelection.length === 2 && (
                  <Button size="small" onClick={handleRunDiff} loading={loadingDiff}>View Diff</Button>
                )}
              </div>
            </div>
            {snapshots.map((snapshot, index) => (
              <Card 
                key={snapshot.id} 
                className={`snapshot-card ${compareMode && compareSelection.includes(snapshot.id) ? 'snapshot-selected' : ''}`}
                hoverable
                onClick={() => compareMode ? handleCompareToggle(snapshot.id) : handleViewSnapshotContent(snapshot)}
              >
                <div className="snapshot-card-header">
                  {compareMode && (
                    <input type="checkbox" checked={compareSelection.includes(snapshot.id)}
                      onChange={() => handleCompareToggle(snapshot.id)}
                      onClick={(e) => e.stopPropagation()} style={{ marginRight: '8px' }} />
                  )}
                  <span className="snapshot-number">#{snapshots.length - index}</span>
                  <span className="snapshot-date">{formatDate(snapshot.captured_at)}</span>
                </div>
                <div className="snapshot-card-body">
                  <div className="snapshot-hash">
                    <span className="label">Content Hash:</span>
                    <code>{snapshot.content_hash}</code>
                  </div>
                  <div className="snapshot-preview">
                    {snapshot.extracted_text.substring(0, 200)}...
                  </div>
                </div>
                <div className="snapshot-card-footer">
                  <span className="snapshot-size">
                    {(snapshot.raw_html.length / 1024).toFixed(2)} KB
                  </span>
                  <Button size="small" variant="secondary">
                    View Details →
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        )}
      </Modal>
    </div>
  )
}

export default Websites
