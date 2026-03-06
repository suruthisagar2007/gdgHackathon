import React from 'react';
import { LayoutDashboard, Map as MapIcon, ShieldAlert, BarChart3, Settings, Menu, Bell } from 'lucide-react';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: ClassValue[]) {
    return twMerge(clsx(inputs));
}

interface SidebarItemProps {
    icon: React.ElementType;
    label: string;
    active?: boolean;
    onClick?: () => void;
}

const SidebarItem = ({ icon: Icon, label, active, onClick }: SidebarItemProps) => (
    <button
        type="button"
        onClick={onClick}
        className={cn(
        "flex items-center gap-3 px-4 py-3 rounded-xl cursor-pointer transition-all duration-200 group",
        active ? "bg-primary text-primary-foreground shadow-lg shadow-primary/20" : "text-gray-400 hover:bg-white/5 hover:text-white"
    )}
    >
        <Icon className="w-5 h-5" />
        <span className="font-medium">{label}</span>
    </button>
);

export type DashboardSection = 'map' | 'alerts' | 'risk' | 'config';

interface DashboardLayoutProps {
    children: React.ReactNode;
    activeSection: DashboardSection;
    onSectionChange: (section: DashboardSection) => void;
}

const SECTION_TITLES: Record<DashboardSection, string> = {
    map: 'Predictive Drainage Dashboard',
    alerts: 'Choke Point Alerts',
    risk: 'Risk Analysis',
    config: 'System Configuration',
};

export const DashboardLayout: React.FC<DashboardLayoutProps> = ({ children, activeSection, onSectionChange }) => {
    return (
        <div className="flex h-screen bg-background overflow-hidden text-foreground">
            {/* Sidebar */}
            <aside className="w-64 border-r border-white/5 flex flex-col gap-8 p-6 bg-black/40 backdrop-blur-xl">
                <div className="flex items-center gap-3 px-2">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-teal-500 flex items-center justify-center shadow-lg shadow-blue-500/20">
                        <LayoutDashboard className="text-white w-6 h-6" />
                    </div>
                    <span className="text-xl font-bold tracking-tight">VaigaiSense</span>
                </div>

                <nav className="flex flex-col gap-2">
                    <SidebarItem icon={MapIcon} label="Digital Twin Map" active={activeSection === 'map'} onClick={() => onSectionChange('map')} />
                    <SidebarItem icon={ShieldAlert} label="Choke Point Alerts" active={activeSection === 'alerts'} onClick={() => onSectionChange('alerts')} />
                    <SidebarItem icon={BarChart3} label="Risk Analysis" active={activeSection === 'risk'} onClick={() => onSectionChange('risk')} />
                    <SidebarItem icon={Settings} label="System Config" active={activeSection === 'config'} onClick={() => onSectionChange('config')} />
                </nav>

                <div className="mt-auto glass-panel p-4">
                    <div className="text-xs text-gray-400 uppercase tracking-widest font-semibold mb-2">Weather Status</div>
                    <div className="flex items-center gap-2">
                        <div className="w-2 h-2 rounded-full bg-accent animate-pulse" />
                        <span className="text-sm font-medium">Predicting Overflows</span>
                    </div>
                </div>
            </aside>

            {/* Main Content */}
            <main className="flex-1 flex flex-col overflow-hidden">
                {/* Header */}
                <header className="h-20 border-b border-white/5 flex items-center justify-between px-8 bg-black/20 backdrop-blur-md">
                    <div className="flex items-center gap-4">
                        <Menu className="w-6 h-6 text-gray-400 cursor-pointer lg:hidden" />
                        <h1 className="text-xl font-semibold">{SECTION_TITLES[activeSection]}</h1>
                    </div>

                    <div className="flex items-center gap-6">
                        <div className="relative">
                            <Bell className="w-6 h-6 text-gray-400 cursor-pointer hover:text-white transition-colors" />
                            <span className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-danger rounded-full border-2 border-background" />
                        </div>
                        <div className="flex items-center gap-3 pl-6 border-l border-white/10">
                            <div className="text-right">
                                <div className="text-sm font-medium">Madurai Municipal</div>
                                <div className="text-xs text-gray-500">Operation Center</div>
                            </div>
                            <div className="w-10 h-10 rounded-full bg-secondary border border-white/10 flex items-center justify-center overflow-hidden">
                                <img src="https://api.dicebear.com/7.x/avataaars/svg?seed=Vaigai" alt="User" />
                            </div>
                        </div>
                    </div>
                </header>

                {/* Dynamic Content */}
                <div className="flex-1 overflow-auto p-8">
                    {children}
                </div>
            </main>
        </div>
    );
};
