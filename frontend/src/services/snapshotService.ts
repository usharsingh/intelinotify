import { api } from './api'

export interface Snapshot {
  id: number
  website_id: number
  content_hash: string
  raw_html: string
  extracted_text: string
  captured_at: string
  metadata: Record<string, any>
}

export const snapshotService = {
  async getWebsiteSnapshots(websiteId: number, limit: number = 50): Promise<Snapshot[]> {
    const response = await api.get(`/api/websites/${websiteId}/snapshots`, {
      params: { limit }
    })
    return response.data.snapshots || []
  },

  async getSnapshot(snapshotId: number): Promise<Snapshot> {
    const response = await api.get(`/api/snapshots/${snapshotId}`)
    return response.data
  },

  async compareSnapshots(snapshot1Id: number, snapshot2Id: number): Promise<any> {
    // This would need a backend endpoint to compare two snapshots
    const [snap1, snap2] = await Promise.all([
      this.getSnapshot(snapshot1Id),
      this.getSnapshot(snapshot2Id)
    ])
    return { snapshot1: snap1, snapshot2: snap2 }
  }
}
