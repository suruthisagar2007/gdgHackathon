/**
 * Updated App with routing and auth
 */

import { AuthProvider, useAuth } from './context/AuthContext';
import { DashboardLayout, type DashboardSection } from './layouts/DashboardLayout';
import DashboardLive from './pages/DashboardLive';
import { LoginPage } from './pages/LoginPage';
import ChokePointAlertsPage from './pages/ChokePointAlertsPage';
import RiskAnalysisPage from './pages/RiskAnalysisPage';
import SystemConfigPage from './pages/SystemConfigPage';
import { useState } from 'react';

function AppContent() {
  const { isAuthenticated, isLoading } = useAuth();
  const [activeSection, setActiveSection] = useState<DashboardSection>('map');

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
    return <LoginPage />;
  }

  const renderSection = () => {
    if (activeSection === 'alerts') return <ChokePointAlertsPage />;
    if (activeSection === 'risk') return <RiskAnalysisPage />;
    if (activeSection === 'config') return <SystemConfigPage />;
    return <DashboardLive />;
  };

  return (
    <DashboardLayout activeSection={activeSection} onSectionChange={setActiveSection}>
      {renderSection()}
    </DashboardLayout>
  );
}

function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}

export default App;
