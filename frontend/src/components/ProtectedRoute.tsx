/**
 * Protected Route - Redirects to login if not authenticated
 */

import React from 'react';
import { useAuth } from '../context/AuthContext';

interface ProtectedRouteProps {
    children: React.ReactNode;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ children }) => {
    const { isAuthenticated, isLoading } = useAuth();

    if (isLoading) {
        return (
            <div className="flex items-center justify-center h-screen bg-background">
                <div className="animate-pulse">
                    <div className="w-12 h-12 rounded-full border-2 border-primary border-t-primary/30 animate-spin" />
                </div>
            </div>
        );
    }

    if (!isAuthenticated) {
        window.location.href = '/login';
        return null;
    }

    return <>{children}</>;
};
