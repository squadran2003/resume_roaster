import client from './client'

// Ghost & scam job check (backend: apps.jobcheck). Works signed in or anonymous.
export const jobCheckApi = {
  create: (data) => client.post('/job-check/', data),
  get: (id) => client.get(`/job-check/${id}/`),
}
