/**
 * Authentication Service - API Integration
 */

import { apiClient } from './api'

export interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface RegisterRequest {
  email: string
  username: string
  password: string
  full_name?: string
}

export interface UserProfile {
  id: string
  email: string
  username: string
  full_name: string
  role: string
  is_active: boolean
  is_verified: boolean
  created_at: string
}

class AuthService {
  async login(email: string, password: string): Promise<LoginResponse> {
    const formData = new URLSearchParams()
    formData.append('username', email)
    formData.append('password', password)

    const response = await apiClient.post<LoginResponse>('/auth/login', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    })
    
    return response.data
  }

  async register(data: RegisterRequest): Promise<UserProfile> {
    const response = await apiClient.post<UserProfile>('/auth/register', data)
    return response.data
  }

  async getCurrentUser(): Promise<UserProfile> {
    const response = await apiClient.get<UserProfile>('/auth/me')
    return response.data
  }

  async refreshToken(refreshToken: string): Promise<LoginResponse> {
    const response = await apiClient.post<LoginResponse>('/auth/refresh', {
      refresh_token: refreshToken,
    })
    return response.data
  }

  async logout(): Promise<void> {
    await apiClient.post('/auth/logout')
    localStorage.removeItem('token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user')
  }

  async generateApiKey(): Promise<{ api_key: string }> {
    const response = await apiClient.post<{ api_key: string }>('/auth/api-key')
    return response.data
  }

  async deleteApiKey(): Promise<void> {
    await apiClient.delete('/auth/api-key')
  }
}

export const authService = new AuthService()
