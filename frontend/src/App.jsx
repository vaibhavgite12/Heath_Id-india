import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import ProtectedRoute from './components/ProtectedRoute'
import { AuthProvider } from './context/AuthContext'
import AdminDoctorsPage from './pages/AdminDoctorsPage'
import DoctorDashboardPage from './pages/DoctorDashboardPage'
import DoctorPatientsPage from './pages/DoctorPatientsPage'
import DoctorProfilePage from './pages/DoctorProfilePage'
import DoctorRegisterPage from './pages/DoctorRegisterPage'
import LoginPage from './pages/LoginPage'
import MedicalHistoryPage from './pages/MedicalHistoryPage'
import MedicalReportsPage from './pages/MedicalReportsPage'
import PatientConsentsPage from './pages/PatientConsentsPage'
import PatientDashboardPage from './pages/PatientDashboardPage'
import PatientProfilePage from './pages/PatientProfilePage'
import PatientRegisterPage from './pages/PatientRegisterPage'
import RemindersPage from './pages/RemindersPage'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<PatientRegisterPage />} />
          <Route path="/doctor/register" element={<DoctorRegisterPage />} />

          <Route
            path="/patient/dashboard"
            element={
              <ProtectedRoute allowedRoles={['patient']}>
                <PatientDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/patient/profile"
            element={
              <ProtectedRoute allowedRoles={['patient']}>
                <PatientProfilePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/patient/medical-history"
            element={
              <ProtectedRoute allowedRoles={['patient']}>
                <MedicalHistoryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/patient/reports"
            element={
              <ProtectedRoute allowedRoles={['patient']}>
                <MedicalReportsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/patient/reminders"
            element={
              <ProtectedRoute allowedRoles={['patient']}>
                <RemindersPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/patient/consents"
            element={
              <ProtectedRoute allowedRoles={['patient']}>
                <PatientConsentsPage />
              </ProtectedRoute>
            }
          />

          <Route
            path="/doctor/dashboard"
            element={
              <ProtectedRoute allowedRoles={['doctor']}>
                <DoctorDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/doctor/profile"
            element={
              <ProtectedRoute allowedRoles={['doctor']}>
                <DoctorProfilePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/doctor/patients"
            element={
              <ProtectedRoute allowedRoles={['doctor']}>
                <DoctorPatientsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/doctor/patients/:patientId"
            element={
              <ProtectedRoute allowedRoles={['doctor']}>
                <DoctorPatientsPage />
              </ProtectedRoute>
            }
          />

          <Route
            path="/admin/doctors"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminDoctorsPage />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
