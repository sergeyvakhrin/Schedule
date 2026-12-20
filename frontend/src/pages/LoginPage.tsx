import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiClient } from '../api/client';
import { useAuth } from '../context/AuthContext';

export const LoginPage: React.FC = () => {
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);

    try {
      if (isRegister) {
        await apiClient.post('/auth/register', {
          email,
          password,
          full_name: fullName,
        });
      }

      const loginRes = await apiClient.post<{ access_token: string }>('/auth/login', {
        email,
        password,
      });

      await login(loginRes.data.access_token);
      navigate('/');
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Ошибка авторизации. Проверьте данные.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ maxWidth: 400, margin: '80px auto', padding: 24, border: '1px solid #ddd', borderRadius: 12, fontFamily: 'sans-serif' }}>
      <h2 style={{ marginTop: 0 }}>{isRegister ? 'Регистрация в SaaS' : 'Вход в систему'}</h2>

      {error && (
        <div style={{ padding: 10, marginBottom: 16, background: '#fee2e2', color: '#b91c1c', borderRadius: 6, fontSize: 14 }}>
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        {isRegister && (
          <input
            type="text"
            placeholder="Ваше ФИО"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            required
            style={{ padding: 10, borderRadius: 6, border: '1px solid #ccc' }}
          />
        )}
        <input
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          style={{ padding: 10, borderRadius: 6, border: '1px solid #ccc' }}
        />
        <input
          type="password"
          placeholder="Пароль (минимум 6 символов)"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          minLength={6}
          required
          style={{ padding: 10, borderRadius: 6, border: '1px solid #ccc' }}
        />
        <button
          type="submit"
          disabled={submitting}
          style={{ padding: 12, background: '#2563eb', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontWeight: 'bold' }}
        >
          {submitting ? 'Загрузка...' : isRegister ? 'Создать аккаунт' : 'Войти'}
        </button>
      </form>

      <p style={{ marginTop: 16, textAlign: 'center', fontSize: 14 }}>
        <button
          type="button"
          onClick={() => { setIsRegister(!isRegister); setError(''); }}
          style={{ background: 'none', border: 'none', color: '#2563eb', cursor: 'pointer', textDecoration: 'underline' }}
        >
          {isRegister ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Зарегистрироваться'}
        </button>
      </p>
    </div>
  );
};
