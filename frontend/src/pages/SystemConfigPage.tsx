import React from 'react';

const SystemConfigPage: React.FC = () => {
    const apiBase = import.meta.env.VITE_API_URL || 'http://localhost:8000';

    return (
        <div className="flex flex-col gap-6">
            <div className="glass-panel p-6">
                <h2 className="text-lg font-semibold mb-4">Runtime Configuration</h2>
                <div className="space-y-3 text-sm">
                    <div className="flex items-center justify-between border-b border-white/10 pb-2">
                        <span className="text-gray-400">API Base URL</span>
                        <span className="font-mono">{apiBase}</span>
                    </div>
                    <div className="flex items-center justify-between border-b border-white/10 pb-2">
                        <span className="text-gray-400">Forecast Refresh</span>
                        <span>60 seconds</span>
                    </div>
                    <div className="flex items-center justify-between border-b border-white/10 pb-2">
                        <span className="text-gray-400">Model Horizon</span>
                        <span>24 hours</span>
                    </div>
                    <div className="flex items-center justify-between">
                        <span className="text-gray-400">Mode</span>
                        <span>Operational Demo</span>
                    </div>
                </div>
            </div>

            <div className="glass-panel p-6">
                <h2 className="text-lg font-semibold mb-3">Operations Notes</h2>
                <ul className="text-sm text-gray-300 space-y-2">
                    <li>Ensure backend weather source is live for real-time overflow sensitivity.</li>
                    <li>Use authenticated session for alerts and risk endpoints.</li>
                    <li>Re-run city forecast before presentation for fresh risk scoring.</li>
                </ul>
            </div>
        </div>
    );
};

export default SystemConfigPage;
