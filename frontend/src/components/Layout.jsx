import { useState } from 'react'
import { NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

function NavIcon({ name }) {
  const props = {
    width: 18,
    height: 18,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 2,
    strokeLinecap: 'round',
    strokeLinejoin: 'round',
    'aria-hidden': 'true',
  }

  if (name === 'dashboard') {
    return (
      <svg {...props}>
        <rect x="3" y="3" width="7" height="9" rx="1" />
        <rect x="14" y="3" width="7" height="5" rx="1" />
        <rect x="14" y="12" width="7" height="9" rx="1" />
        <rect x="3" y="16" width="7" height="5" rx="1" />
      </svg>
    )
  }
  if (name === 'profile') {
    return (
      <svg {...props}>
        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
        <circle cx="12" cy="7" r="4" />
      </svg>
    )
  }
  if (name === 'history') {
    return (
      <svg {...props}>
        <path d="M9 12h6" />
        <path d="M12 9v6" />
        <rect x="4" y="3" width="16" height="18" rx="2" />
      </svg>
    )
  }
  if (name === 'reports') {
    return (
      <svg {...props}>
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14 2 14 8 20 8" />
        <line x1="8" y1="13" x2="16" y2="13" />
        <line x1="8" y1="17" x2="13" y2="17" />
      </svg>
    )
  }
  if (name === 'reminders') {
    return (
      <svg {...props}>
        <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
        <path d="M13.73 21a2 2 0 0 1-3.46 0" />
      </svg>
    )
  }
  return (
    <svg {...props}>
      <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
      <circle cx="9" cy="7" r="4" />
      <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
      <path d="M16 3.13a4 4 0 0 1 0 7.75" />
    </svg>
  )
}

const PATIENT_NAV = [
  { to: '/patient/dashboard', label: 'Dashboard', icon: 'dashboard' },
  { to: '/patient/profile', label: 'Profile', icon: 'profile' },
  { to: '/patient/medical-history', label: 'Medical History', icon: 'history' },
  { to: '/patient/reports', label: 'Medical Reports', icon: 'reports' },
  { to: '/patient/reminders', label: 'Reminders', icon: 'reminders' },
  { to: '/patient/consents', label: 'Consents', icon: 'patients' },
]

const DOCTOR_NAV = [
  { to: '/doctor/dashboard', label: 'Dashboard', icon: 'dashboard' },
  { to: '/doctor/patients', label: 'Consented Patients', icon: 'patients' },
  { to: '/doctor/profile', label: 'Profile', icon: 'profile' },
]

const ADMIN_NAV = [
  { to: '/admin/doctors', label: 'Doctor Verification', icon: 'patients' },
]

export default function Layout({ title, children }) {
  const { user, logout } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)

  const navItems =
    user?.role === 'admin'
      ? ADMIN_NAV
      : user?.role === 'doctor'
        ? DOCTOR_NAV
        : PATIENT_NAV

  return (
    <div className="app-shell">
      <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
        <div className="sidebar-brand">
          <div className="brand-mark brand-mark-sm" aria-hidden="true">
            +
          </div>
          <div>
            <div className="sidebar-title">MediVault AI</div>
            <div className="sidebar-subtitle">
              {user?.role === 'admin'
                ? 'Admin Portal'
                : user?.role === 'doctor'
                  ? 'Doctor Portal'
                  : 'Patient Portal'}
            </div>
          </div>
        </div>

        <nav className="sidebar-nav" aria-label="Primary navigation">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `nav-link ${isActive ? 'nav-link-active' : ''}`
              }
              onClick={() => setMenuOpen(false)}
            >
              <span className="nav-link-inner">
                <NavIcon name={item.icon} />
                <span>{item.label}</span>
              </span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <div className="sidebar-user-email" title={user?.email}>
              {user?.email}
            </div>
            <div className="sidebar-user-role">{user?.role} account</div>
          </div>
          <button type="button" className="btn-logout" onClick={logout}>
            Sign Out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <button
            type="button"
            className="sidebar-toggle"
            aria-label="Toggle navigation menu"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            &#9776;
          </button>
          <h1 className="topbar-title">{title}</h1>
          <span className="topbar-role-pill capitalize">{user?.role}</span>
        </header>

        <main className="main-content">{children}</main>
      </div>
    </div>
  )
}
