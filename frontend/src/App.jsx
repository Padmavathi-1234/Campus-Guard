import { Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext.jsx'
import LoginPage from './pages/login/LoginPage.jsx'
import StudentHome from './pages/student/StudentHome.jsx'
import StaffHome from './pages/staff/StaffHome.jsx'
import OperatorHome from './pages/operator/OperatorHome.jsx'

export function AppRoutes() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/student" element={<StudentHome />} />
        <Route path="/staff" element={<StaffHome />} />
        <Route path="/operator" element={<OperatorHome />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </AuthProvider>
  )
}

export default function App() {
  return <AppRoutes />
}
