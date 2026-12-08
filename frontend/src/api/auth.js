import client from './client'

export const authApi = {
  register: (data) => client.post('/auth/register/', data),
  login: (data) => client.post('/auth/token/', data),
  refreshToken: (refresh) => client.post('/auth/token/refresh/', { refresh }),
  getMe: () => client.get('/auth/me/'),
  updateMe: (data) => client.patch('/auth/me/', data),
  getConfig: () => client.get('/auth/config/'),
  googleLogin: (credential, attribution) => client.post('/auth/google/', { credential, attribution }),
}
