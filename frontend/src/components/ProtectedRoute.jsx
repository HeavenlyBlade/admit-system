/**
 * ProtectedRoute - Route wrapper that requires authentication
 */
import { Navigate, useLocation } from 'react-router-dom';
import { authService } from '../services/authService';

const ProtectedRoute = ({ children }) => {
  const location = useLocation();
  const isAuthenticated = authService.isAuthenticated();
  const user = authService.getUser();

  // Not authenticated - redirect to login
  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // Authenticated but no education level set and not on onboarding page
  if (!user?.education_level && location.pathname !== '/onboarding') {
    return <Navigate to="/onboarding" replace />;
  }

  // All checks passed - render protected content
  return children;
};

export default ProtectedRoute;
