import React, { useState } from 'react';
import { Building2, LogOut, Plus } from 'lucide-react';
import { apiClient } from '../api/client';
import { useAuth } from '../context/AuthContext';

export const DashboardPage: React.FC = () => {
  const { user, organizations, activeOrg, selectOrganization, refreshOrganizations, logout } = useAuth();

  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [businessType, setBusinessType] = useState('general');
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState('');

  const handleCreateOrg = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setCreating(true);
    try {
      const res = await apiClient.post('/organizations', {
        name,
        slug,
        business_type: businessType,
      });
      await refreshOrganizations();
      selectOrganization(res.data.id);
      setName('');
      setSlug('');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Не удалось создать организацию');
    } finally {
      setCreating(false);
    }
  };

  return (
    <div style={{ maxWidth: 900, margin: '40px auto', padding: 24, fontFamily: 'sans-serif' }}>
      {/* Верхняя шапка */}
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingBottom: 16, borderBottom: '1px solid #e5e7eb' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <Building2 size={28} color="#2563eb" />
          <div>
            <h2 style={{ margin: 0 }}>Schedule SaaS v2.0</h2>
            <span style={{ fontSize: 13, color: '#6b7280' }}>Пользователь: {user?.full_name} ({user?.email})</span>
          </div>
        </div>

        <button
          onClick={logout}
          style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '8px 14px', border: '1px solid #d1d5db', borderRadius: 6, background: '#fff', cursor: 'pointer' }}
        >
          <LogOut size={16} /> Выйти
        </button>
      </header>

      {/* Выбор активной организации */}
      <section style={{ marginTop: 24, padding: 20, background: '#f9fafb', borderRadius: 10 }}>
        <h3 style={{ marginTop: 0 }}>Активная организация (контекст X-Organization-ID)</h3>
        {organizations.length === 0 ? (
          <p style={{ color: '#6b7280' }}>У вас пока нет ни одной организации. Создайте первую ниже.</p>
        ) : (
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
            {organizations.map((item) => {
              const isSelected = activeOrg?.organization.id === item.organization.id;
              return (
                <button
                  key={item.organization.id}
                  onClick={() => selectOrganization(item.organization.id)}
                  style={{
                    padding: '12px 18px',
                    borderRadius: 8,
                    border: isSelected ? '2px solid #2563eb' : '1px solid #d1d5db',
                    background: isSelected ? '#eff6ff' : '#fff',
                    cursor: 'pointer',
                    textAlign: 'left',
                  }}
                >
                  <div style={{ fontWeight: 'bold' }}>{item.organization.name}</div>
                  <div style={{ fontSize: 12, color: '#6b7280' }}>
                    slug: {item.organization.slug} | Роли: {item.roles.map((r) => r.name).join(', ')}
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </section>

      {/* Форма создания новой организации */}
      <section style={{ marginTop: 24, padding: 20, border: '1px solid #e5e7eb', borderRadius: 10 }}>
        <h3 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: 8 }}>
          <Plus size={20} /> Создать новую организацию
        </h3>
        {error && <div style={{ color: '#b91c1c', marginBottom: 12, fontSize: 14 }}>{error}</div>}

        <form onSubmit={handleCreateOrg} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr auto', gap: 12 }}>
          <input
            type="text"
            placeholder="Название (напр. Школа Английского)"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            style={{ padding: 10, borderRadius: 6, border: '1px solid #ccc' }}
          />
          <input
            type="text"
            placeholder="URL-адрес (напр. english-school)"
            value={slug}
            onChange={(e) => setSlug(e.target.value)}
            pattern="^[a-z0-9-]+$"
            required
            style={{ padding: 10, borderRadius: 6, border: '1px solid #ccc' }}
          />
          <select
            value={businessType}
            onChange={(e) => setBusinessType(e.target.value)}
            style={{ padding: 10, borderRadius: 6, border: '1px solid #ccc' }}
          >
            <option value="general">Универсальный бизнес</option>
            <option value="school">Школа / Учебный центр</option>
            <option value="beauty">Салон красоты / Барбершоп</option>
            <option value="auto_service">СТО / Автосервис</option>
          </select>
          <button
            type="submit"
            disabled={creating}
            style={{ padding: '10px 20px', background: '#16a34a', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontWeight: 'bold' }}
          >
            {creating ? '...' : 'Создать'}
          </button>
        </form>
      </section>
    </div>
  );
};
