import { useState, FormEvent } from 'react'
import authService, { User, UpdateProfilePayload } from '../services/authService'
import '../styles/Profile.css'

function Profile() {
  const cached = authService.getCachedUser()
  const [user, setUser] = useState<User | null>(cached)

  // Profile fields
  const [name, setName] = useState(user?.name ?? '')
  const [phone, setPhone] = useState(user?.phone ?? '')
  const [bio, setBio] = useState(user?.bio ?? '')

  // Password fields
  const [currentPw, setCurrentPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confirmPw, setConfirmPw] = useState('')

  const [saving, setSaving] = useState(false)
  const [profileMsg, setProfileMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null)
  const [pwMsg, setPwMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null)

  const saveProfile = async (e: FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setProfileMsg(null)
    try {
      const updated = await authService.updateProfile({ name, phone, bio })
      setUser(updated)
      setProfileMsg({ type: 'ok', text: 'Profile updated successfully.' })
    } catch (err: any) {
      setProfileMsg({ type: 'err', text: err?.response?.data?.detail || 'Failed to update profile.' })
    } finally {
      setSaving(false)
    }
  }

  const changePassword = async (e: FormEvent) => {
    e.preventDefault()
    if (newPw !== confirmPw) {
      setPwMsg({ type: 'err', text: 'New passwords do not match.' })
      return
    }
    if (newPw.length < 6) {
      setPwMsg({ type: 'err', text: 'Password must be at least 6 characters.' })
      return
    }
    setSaving(true)
    setPwMsg(null)
    try {
      await authService.updateProfile({ current_password: currentPw, new_password: newPw })
      setCurrentPw('')
      setNewPw('')
      setConfirmPw('')
      setPwMsg({ type: 'ok', text: 'Password changed successfully.' })
    } catch (err: any) {
      setPwMsg({ type: 'err', text: err?.response?.data?.detail || 'Failed to change password.' })
    } finally {
      setSaving(false)
    }
  }

  const initials = (user?.name || user?.email || 'U')
    .split(' ')
    .map((w) => w[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)

  const joinedDate = user?.created_at
    ? new Date(user.created_at).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })
    : '—'

  return (
    <div className="profile-page">
      {/* Header card */}
      <div className="profile-header-card">
        <div className="profile-avatar">{initials}</div>
        <div className="profile-header-info">
          <h2 className="profile-display-name">{user?.name || '—'}</h2>
          <p className="profile-display-email">{user?.email}</p>
          <span className="profile-badge">
            {user?.is_active ? '✅ Active' : '⛔ Inactive'}
          </span>
        </div>
        <div className="profile-meta">
          <div className="profile-meta-item">
            <span className="profile-meta-label">Member since</span>
            <span className="profile-meta-value">{joinedDate}</span>
          </div>
          <div className="profile-meta-item">
            <span className="profile-meta-label">Account ID</span>
            <span className="profile-meta-value">#{user?.id}</span>
          </div>
        </div>
      </div>

      <div className="profile-grid">
        {/* Edit profile */}
        <div className="profile-card">
          <h3 className="profile-card-title">Personal Information</h3>
          <form onSubmit={saveProfile} className="profile-form">
            {profileMsg && (
              <div className={`profile-msg ${profileMsg.type}`}>{profileMsg.text}</div>
            )}

            <div className="profile-field">
              <label>Full Name</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Your full name"
              />
            </div>

            <div className="profile-field">
              <label>Email Address</label>
              <input
                type="email"
                value={user?.email ?? ''}
                disabled
                className="disabled"
              />
              <span className="profile-field-hint">Email cannot be changed</span>
            </div>

            <div className="profile-field">
              <label>Phone Number</label>
              <input
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+1 (555) 000-0000"
              />
            </div>

            <div className="profile-field">
              <label>Bio</label>
              <textarea
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Tell us a bit about yourself..."
                rows={3}
              />
            </div>

            <button type="submit" className="profile-btn" disabled={saving}>
              {saving ? 'Saving...' : 'Save Changes'}
            </button>
          </form>
        </div>

        {/* Change password */}
        <div className="profile-card">
          <h3 className="profile-card-title">Change Password</h3>
          <form onSubmit={changePassword} className="profile-form">
            {pwMsg && (
              <div className={`profile-msg ${pwMsg.type}`}>{pwMsg.text}</div>
            )}

            <div className="profile-field">
              <label>Current Password</label>
              <input
                type="password"
                value={currentPw}
                onChange={(e) => setCurrentPw(e.target.value)}
                placeholder="Enter current password"
                required
                autoComplete="current-password"
              />
            </div>

            <div className="profile-field">
              <label>New Password</label>
              <input
                type="password"
                value={newPw}
                onChange={(e) => setNewPw(e.target.value)}
                placeholder="Min. 6 characters"
                required
                autoComplete="new-password"
              />
            </div>

            <div className="profile-field">
              <label>Confirm New Password</label>
              <input
                type="password"
                value={confirmPw}
                onChange={(e) => setConfirmPw(e.target.value)}
                placeholder="Repeat new password"
                required
                autoComplete="new-password"
              />
            </div>

            <button type="submit" className="profile-btn" disabled={saving}>
              {saving ? 'Updating...' : 'Update Password'}
            </button>
          </form>

          {/* Account info */}
          <div className="profile-info-block">
            <h4>Account Details</h4>
            <div className="profile-info-row">
              <span>Email</span><span>{user?.email}</span>
            </div>
            <div className="profile-info-row">
              <span>Status</span>
              <span style={{ color: user?.is_active ? '#10b981' : '#ef4444' }}>
                {user?.is_active ? 'Active' : 'Inactive'}
              </span>
            </div>
            <div className="profile-info-row">
              <span>Joined</span><span>{joinedDate}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Profile
