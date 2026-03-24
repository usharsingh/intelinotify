import { api } from './api'

export interface Change {
  id: number
  current_snapshot_id: number
  previous_snapshot_id: number
  change_type: string
  old_sentence: string | null
  new_sentence: string | null
  position: number | null
  created_at: string
  priority_level: string | null
  confidence: number | null
}

export const changeService = {
  // Fetch changes for a single website
  async getChanges(websiteId: number): Promise<Change[]> {
    const response = await api.get(`/api/websites/${websiteId}/changes`)
    return response.data.changes || []
  },

  // Fetch changes for all websites in parallel (avoids sequential N+1)
  async getAllChanges(websiteIds: number[]): Promise<(Change & { website_id: number })[]> {
    const results = await Promise.allSettled(
      websiteIds.map(id => this.getChanges(id).then(changes =>
        changes.map(c => ({ ...c, website_id: id }))
      ))
    )
    return results
      .filter((r): r is PromiseFulfilledResult<any[]> => r.status === 'fulfilled')
      .flatMap(r => r.value)
      .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
  },

  async getChange(id: number): Promise<Change> {
    const response = await api.get(`/api/changes/${id}`)
    return response.data
  }
}
