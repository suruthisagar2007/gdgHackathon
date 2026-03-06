import React from 'react';
import { AlertTriangle, MapPin } from 'lucide-react';
import { useForecast } from '../hooks/useForecast';

const severityColor: Record<string, string> = {
    critical: 'text-danger',
    high: 'text-warning',
    medium: 'text-info',
    low: 'text-accent',
};

const ChokePointAlertsPage: React.FC = () => {
    const { cityForecast, alerts, isLoading } = useForecast(true, 60000);

    return (
        <div className="flex flex-col gap-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="glass-panel p-5">
                    <div className="text-sm text-gray-400">Critical Nodes</div>
                    <div className="text-3xl font-bold">{cityForecast?.critical_nodes.length ?? 0}</div>
                </div>
                <div className="glass-panel p-5">
                    <div className="text-sm text-gray-400">High Risk Nodes</div>
                    <div className="text-3xl font-bold">{cityForecast?.high_risk_nodes.length ?? 0}</div>
                </div>
                <div className="glass-panel p-5">
                    <div className="text-sm text-gray-400">Active Alerts</div>
                    <div className="text-3xl font-bold">{alerts.length}</div>
                </div>
            </div>

            <div className="glass-panel p-6">
                <h2 className="text-lg font-semibold mb-4">Live Alert Feed</h2>
                {isLoading ? (
                    <div className="text-gray-500 text-sm">Loading alerts...</div>
                ) : alerts.length === 0 ? (
                    <div className="text-gray-500 text-sm">No active alerts.</div>
                ) : (
                    <div className="space-y-3">
                        {alerts.map((alert) => (
                            <div key={alert.id} className="p-4 rounded-xl border border-white/10 bg-white/5">
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <AlertTriangle className={`w-4 h-4 ${severityColor[alert.severity] || 'text-gray-300'}`} />
                                        <span className="font-medium">{alert.message}</span>
                                    </div>
                                    <span className={`text-xs uppercase ${severityColor[alert.severity] || 'text-gray-300'}`}>
                                        {alert.severity}
                                    </span>
                                </div>
                                <div className="mt-2 text-xs text-gray-400 flex items-center gap-2">
                                    <MapPin className="w-3 h-3" />
                                    <span>{alert.node_id || 'City-level alert'}</span>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
};

export default ChokePointAlertsPage;
