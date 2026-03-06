/**
 * Login Page
 */

import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { LogIn, AlertCircle } from 'lucide-react';

export const LoginPage: React.FC = () => {
    const { login } = useAuth();
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [isLoading, setIsLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');

        try {
            setIsLoading(true);
            await login(username, password);
            window.location.href = '/';
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Login failed');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-background flex items-center justify-center px-4">
            <div className="w-full max-w-md">
                {/* Logo */}
                <div className="flex justify-center mb-8">
                    <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500 to-teal-500 flex items-center justify-center shadow-lg shadow-blue-500/20">
                        <LogIn className="text-white w-8 h-8" />
                    </div>
                </div>

                {/* Title */}
                <div className="text-center mb-8">
                    <h1 className="text-3xl font-bold text-foreground mb-2">Vaigai-Sense</h1>
                    <p className="text-gray-400">AI Digital Twin for Drainage Prediction</p>
                </div>

                {/* Form */}
                <form onSubmit={handleSubmit} className="glass-panel p-8 space-y-6">
                    {/* Error Alert */}
                    {error && (
                        <div className="flex items-center gap-3 p-4 bg-danger/10 border border-danger/20 rounded-lg">
                            <AlertCircle className="w-5 h-5 text-danger flex-shrink-0" />
                            <p className="text-sm text-danger">{error}</p>
                        </div>
                    )}

                    {/* Username */}
                    <div>
                        <label className="block text-sm font-medium text-gray-300 mb-2">Username</label>
                        <input
                            type="text"
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            placeholder="Enter your username"
                            className="w-full px-4 py-2 bg-white/5 border border-white/10 rounded-lg text-foreground placeholder-gray-500 focus:outline-none focus:bg-white/10 focus:border-primary/50 transition-colors"
                            required
                            disabled={isLoading}
                        />
                    </div>

                    {/* Password */}
                    <div>
                        <label className="block text-sm font-medium text-gray-300 mb-2">Password</label>
                        <input
                            type="password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            placeholder="Enter your password"
                            className="w-full px-4 py-2 bg-white/5 border border-white/10 rounded-lg text-foreground placeholder-gray-500 focus:outline-none focus:bg-white/10 focus:border-primary/50 transition-colors"
                            required
                            disabled={isLoading}
                        />
                    </div>

                    {/* Submit Button */}
                    <button
                        type="submit"
                        disabled={isLoading}
                        className="w-full py-2 bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white font-medium rounded-lg transition-all duration-200 disabled:opacity-50 shadow-lg shadow-blue-500/20"
                    >
                        {isLoading ? 'Logging in...' : 'Login'}
                    </button>
                </form>

                {/* Demo Info */}
                <div className="mt-6 p-4 bg-white/5 border border-white/10 rounded-lg text-center text-sm text-gray-400">
                    <p className="font-medium mb-2">Demo Credentials:</p>
                    <p>Username: <span className="text-blue-400">admin</span></p>
                    <p>Password: <span className="text-blue-400">admin123</span></p>
                </div>
            </div>
        </div>
    );
};
