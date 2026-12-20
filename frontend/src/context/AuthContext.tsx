import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiClient } from '../api/client';

export interface User {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
}

export interface Organization {
  id: number;
  name: string;
  slug: string;
  business_type: string;
}

export interface MyOrganization {
  organization: Organization;
  position: string | null;
  roles: { id: number; name: string; permissions: string[] }[];
}

interface AuthContextType {
  user: User | null;
  organizations: MyOrganization[];
  activeOrg: MyOrganization | null;
  loading: boolean;
  login: (token: string) => Promise<void>;
  logout: () => void;
  selectOrganization: (orgId: number) => void;
  refreshOrganizations: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [organizations, setOrganizations] = useState<MyOrganization[]>([]);
  const [activeOrgId, setActiveOrgId] = useState<number | null>(() => {
    const saved = localStorage.getItem('active_org_id');
    return saved ? Number(saved) : null;
  });
  const [loading, setLoading] = useState(true);

  const fetchProfileAndOrgs = async () => {
    try {
      const [userRes, orgsRes] = await Promise.all([
        apiClient.get<User>('/auth/me'),
        apiClient.get<MyOrganization[]>('/organizations/my'),
      ]);
      setUser(userRes.data);
      setOrganizations(orgsRes.data);

      // Если активная организация не выбрана или недоступна, берем первую из списка
      if (orgsRes.data.length > 0) {
        const exists = orgsRes.data.some((m) => m.organization.id === activeOrgId);
        if (!activeOrgId || !exists) {
          const firstId = orgsRes.data[0].organization.id;
          setActiveOrgId(firstId);
          localStorage.setItem('active_org_id', String(firstId));
        }
      }
    } catch {
      setUser(null);
      setOrganizations([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (token) {
      fetchProfileAndOrgs();
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (token: string) => {
    localStorage.setItem('access_token', token);
    setLoading(true);
    await fetchProfileAndOrgs();
  };

  const logout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('active_org_id');
    setUser(null);
    setOrganizations([]);
    setActiveOrgId(null);
  };

  const selectOrganization = (orgId: number) => {
    setActiveOrgId(orgId);
    localStorage.setItem('active_org_id', String(orgId));
  };

  const activeOrg = organizations.find((m) => m.organization.id === activeOrgId) || null;

  return (
    <AuthContext.Provider
      value={{
        user,
        organizations,
        activeOrg,
        loading,
        login,
        logout,
        selectOrganization,
        refreshOrganizations: fetchProfileAndOrgs,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
};
