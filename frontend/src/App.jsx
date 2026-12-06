/**
 * App - Main application component with routing
 */
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import HomePage from './pages/HomePage';
import ChatPage from './pages/ChatPage';
import AdminDashboard from './pages/AdminDashboard';
import LoginPage from './pages/LoginPage';
import UserLoginPage from './pages/UserLoginPage';
import RegisterPage from './pages/RegisterPage';
import OnboardingPage from './pages/OnboardingPage';
import ProtectedRoute from './components/ProtectedRoute';
import PageTransition from './components/PageTransition';

function App() {
  return (
    <AuthProvider>
      <Router>
        <Routes>
          <Route path="/" element={<PageTransition key="home"><HomePage /></PageTransition>} />
          
          {/* User Auth Routes */}
          <Route path="/login" element={<PageTransition key="login"><UserLoginPage /></PageTransition>} />
          <Route path="/register" element={<PageTransition key="register"><RegisterPage /></PageTransition>} />
          <Route path="/onboarding" element={
            <PageTransition key="onboarding">
              <ProtectedRoute>
                <OnboardingPage />
              </ProtectedRoute>
            </PageTransition>
          } />
          
          {/* Protected User Routes */}
          <Route path="/chat" element={
            <PageTransition key="chat">
              <ProtectedRoute>
                <ChatPage />
              </ProtectedRoute>
            </PageTransition>
          } />
          
          {/* Admin Routes */}
          <Route path="/admin/login" element={<PageTransition key="admin-login"><LoginPage /></PageTransition>} />
          <Route path="/admin" element={<PageTransition key="admin"><AdminDashboard /></PageTransition>} />
          <Route path="/admin/dashboard" element={<PageTransition key="admin-dashboard"><AdminDashboard /></PageTransition>} />
        </Routes>
      </Router>
    </AuthProvider>
  );
}

export default App;
