import React from 'react';
import { useForecast } from '../hooks/useForecast';

const RiskAnalysisPage: React.FC = () => {
    const { riskAnalysis, isLoading } = useForecast(true, 60000);

    const distribution = riskAnalysis?.risk_distribution ?? {
        low: 0,
        medium: 0,
        high: 0,
        critical: 0,
    };

    return (
        <div className="flex flex-col gap-6">
            <div className="glass-panel p-6">
                <h2 className="text-lg font-semibold mb-4">Risk Distribution</h2>
                {isLoading ? (
                    <div className="text-gray-500 text-sm">Loading risk analytics...</div>
                ) : (
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <div className="p-4 rounded-xl bg-white/5 border border-white/10">
                            <div className="text-xs text-gray-400">Critical</div>
                            <div className="text-2xl font-bold text-danger">{distribution.critical}</div>
                        </div>
                        <div className="p-4 rounded-xl bg-white/5 border border-white/10">
                            <div className="text-xs text-gray-400">High</div>
                            <div className="text-2xl font-bold text-warning">{distribution.high}</div>
                        </div>
                        <div className="p-4 rounded-xl bg-white/5 border border-white/10">
                            <div className="text-xs text-gray-400">Medium</div>
                            <div className="text-2xl font-bold text-info">{distribution.medium}</div>
                        </div>
                        <div className="p-4 rounded-xl bg-white/5 border border-white/10">
                            <div className="text-xs text-gray-400">Low</div>
                            <div className="text-2xl font-bold text-accent">{distribution.low}</div>
                        </div>
                    </div>
                )}
            </div>

            <div className="glass-panel p-6">
                <h2 className="text-lg font-semibold mb-4">Top Risky Nodes</h2>
                {isLoading ? (
                    <div className="text-gray-500 text-sm">Loading node-level risk...</div>
                ) : (riskAnalysis?.top_risky_nodes?.length ?? 0) === 0 ? (
                    <div className="text-gray-500 text-sm">No high-confidence risky nodes right now.</div>
                ) : (
                    <div className="space-y-2">
                        {riskAnalysis?.top_risky_nodes.map((row) => (
                            <div key={row.node_id} className="flex items-center justify-between p-3 rounded-lg bg-white/5 border border-white/10">
                                <span className="font-medium">{row.node_id}</span>
                                <span className="text-sm text-gray-300">{Math.round(row.max_probability * 100)}%</span>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
};

export default RiskAnalysisPage;
