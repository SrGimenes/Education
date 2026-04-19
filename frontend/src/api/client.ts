import axios from 'axios';
import { useAuthStore } from '@/stores/auth';

const api = axios.create({ baseURL: '/api', timeout: 10000 });

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (error.response?.status === 401) {
      const store = useAuthStore.getState();
      if (store.refreshToken) {
        try {
          const res = await axios.post('/api/auth/refresh', {
            refresh_token: store.refreshToken,
          });
          store.setTokens(res.data.access_token, res.data.refresh_token);
          error.config.headers.Authorization = `Bearer ${res.data.access_token}`;
          return axios(error.config);
        } catch {
          store.logout();
        }
      }
    }
    return Promise.reject(error);
  }
);

export default api;
