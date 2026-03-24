import { api } from './api'

export interface AppConfig {
  monitoring: {
    default_interval: number
    max_retry_attempts: number
    retry_backoff_factor: number
    request_timeout: number
  }
  feature_extraction: {
    similarity_threshold: number
    similarity_method: string
    keywords: string[]
  }
  ml: {
    model_path: string
    confidence_high_threshold: number
    confidence_medium_threshold: number
    min_training_samples: number
  }
  notification: {
    batch_window: number
    enable_email: boolean
    enable_slack: boolean
    enable_webhook: boolean
    email_recipients: string[]
    slack_webhook_url: string | null
    webhook_url: string | null
  }
}

export interface MLMetrics {
  accuracy: number
  precision: number
  recall: number
  f1_score: number
  training_samples: number
  last_trained: string | null
}

export const configService = {
  async getConfig(): Promise<AppConfig> {
    const response = await api.get('/api/config')
    return response.data.config
  },

  async updateConfig(config: Partial<AppConfig>): Promise<AppConfig> {
    const response = await api.put('/api/config', { config })
    return response.data.config
  },

  async validateConfig(config: Partial<AppConfig>): Promise<{ valid: boolean; errors?: string[] }> {
    const response = await api.post('/api/config/validate', { config })
    return response.data
  },

  async getMLMetrics(): Promise<MLMetrics> {
    const response = await api.get('/api/ml/metrics')
    const data = response.data
    
    // Extract metrics from backend response
    // Backend doesn't provide training_samples and last_trained yet, so use defaults
    return {
      accuracy: data.metrics?.accuracy || 0,
      precision: data.metrics?.precision || 0,
      recall: data.metrics?.recall || 0,
      f1_score: data.metrics?.f1_score || 0,
      training_samples: 0, // TODO: Backend needs to provide this
      last_trained: null // TODO: Backend needs to provide this
    }
  },

  async trainModel(): Promise<{ message: string; metrics: MLMetrics }> {
    const response = await api.post('/api/ml/train')
    const data = response.data
    
    return {
      message: data.message || 'Model training completed',
      metrics: {
        accuracy: data.metrics?.accuracy || 0,
        precision: data.metrics?.precision || 0,
        recall: data.metrics?.recall || 0,
        f1_score: data.metrics?.f1_score || 0,
        training_samples: data.training_examples || 0,
        last_trained: new Date().toISOString() // Use current time since backend doesn't provide it
      }
    }
  },

  async submitFeedback(changeId: number, isImportant: boolean): Promise<void> {
    await api.post('/api/ml/feedback', {
      change_id: changeId,
      is_important: isImportant
    })
  }
}
