/**
 * Authentication Context - Manages auth state & user info
 */

import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiClient } from '../services/api';

export interface User {
    id: string;
    email: string;
    username: string;
    full_name: string;
    roles: string[];
}

interface AuthContextType {
    user: User | null;
    isAuthenticated: boolean;
    isLoading: boolean;
    login: (username: string, password: string) => Promise<void>;
    logout: () => void;
    register: (email: string, username: string, password: string, fullName: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    const [user, setUser] = useState<User | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    // Check if user is already logged in on mount
    useEffect(() => {
        const checkAuth = async () => {
            try {
                const token = localStorage.getItem('access_token');
                if (token) {
                    apiClient.setToken(token);
                    const currentUser = await apiClient.getCurrentUser();
                    setUser(currentUser);
                }
            } catch (error) {
                console.error('Auth check failed:', error);
                localStorage.removeItem('access_token');
            } finally {
                setIsLoading(false);
            }
        };

        checkAuth();
    }, []);

    const login = async (username: string, password: string) => {
        try {
            setIsLoading(true);
            const response = await apiClient.login({ username, password });
            apiClient.setToken(response.access_token);

            // Fetch current user info
            const currentUser = await apiClient.getCurrentUser();
            setUser(currentUser);
        } catch (error) {
            console.error('Login failed:', error);
            throw error;
        } finally {
            setIsLoading(false);
        }
    };

    const logout = () => {
        apiClient.clearToken();
        setUser(null);
    };

    const register = async (email: string, username: string, password: string, fullName: string) => {
        try {
            setIsLoading(true);
            await apiClient.register({
                email,
                username,
                password,
                full_name: fullName,
            });

            // Auto-login after registration
            await login(username, password);
        } catch (error) {
            console.error('Registration failed:', error);
            throw error;
        } finally {
            setIsLoading(false);
        }
    };

    const value: AuthContextType = {
        user,
        isAuthenticated: !!user,
        isLoading,
        login,
        logout,
        register,
    };

    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

/**
 * Hook to use auth context
 */
export const useAuth = () => {
    const context = useContext(AuthContext);
    if (context === undefined) {
        throw new Error('useAuth must be used within AuthProvider');
    }
    return context;
};
