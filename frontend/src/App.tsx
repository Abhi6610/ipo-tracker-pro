import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { ThemeProvider } from "@/context/ThemeContext";
import { AppLayout } from "@/layouts/AppLayout";
import { LoginPage } from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { IpoListPage } from "@/pages/IpoListPage";
import { IpoDetailPage } from "@/pages/IpoDetailPage";
import { CalendarPage } from "@/pages/CalendarPage";
import { GmpTrackerPage } from "@/pages/GmpTrackerPage";
import { SubscriptionTrackerPage } from "@/pages/SubscriptionTrackerPage";
import { AllotmentTrackerPage } from "@/pages/AllotmentTrackerPage";
import { ApplicationsPage } from "@/pages/ApplicationsPage";
import { DematAccountsPage } from "@/pages/DematAccountsPage";
import { PortfolioPage } from "@/pages/PortfolioPage";
import { AnalyticsPage } from "@/pages/AnalyticsPage";
import { NotificationsPage } from "@/pages/NotificationsPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { AdminPage } from "@/pages/AdminPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-sm text-muted-foreground">
        Loading IPO Tracker Pro...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <AppLayout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<DashboardPage />} />
                <Route path="calendar" element={<CalendarPage />} />
                <Route
                  path="upcoming"
                  element={
                    <IpoListPage
                      defaultStatus="UPCOMING"
                      title="Upcoming IPOs"
                      description="Explore upcoming Mainboard & SME IPOs, price bands, lot sizes, and OFS splits."
                    />
                  }
                />
                <Route
                  path="ongoing"
                  element={
                    <IpoListPage
                      defaultStatus="ONGOING"
                      title="Ongoing IPOs"
                      description="Currently open issues accepting retail, NII, QIB, employee & shareholder bids."
                    />
                  }
                />
                <Route
                  path="closed"
                  element={
                    <IpoListPage
                      defaultStatus="CLOSED"
                      title="Closed & Listed IPOs"
                      description="Review recently closed issues awaiting allotment and listed IPO performances."
                    />
                  }
                />
                <Route path="ipos/:slug" element={<IpoDetailPage />} />
                <Route path="gmp" element={<GmpTrackerPage />} />
                <Route path="subscriptions" element={<SubscriptionTrackerPage />} />
                <Route path="allotments" element={<AllotmentTrackerPage />} />
                <Route path="applications" element={<ApplicationsPage />} />
                <Route path="demat-accounts" element={<DematAccountsPage />} />
                <Route path="portfolio" element={<PortfolioPage />} />
                <Route path="analytics" element={<AnalyticsPage />} />
                <Route path="notifications" element={<NotificationsPage />} />
                <Route path="settings" element={<SettingsPage />} />
                <Route path="admin" element={<AdminPage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Route>
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </QueryClientProvider>
    </ThemeProvider>
  );
};

export default App;
