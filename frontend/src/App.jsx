import { Routes, Route, NavLink, useLocation } from 'react-router-dom'
import {
  LayoutDashboard,
  Search,
  Briefcase,
  Bookmark,
  CheckCircle,
  Sparkles,
} from 'lucide-react'
import Dashboard from './pages/Dashboard'
import SearchPage from './pages/SearchPage'
import JobsPage from './pages/JobsPage'
import BookmarksPage from './pages/BookmarksPage'
import AppliedPage from './pages/AppliedPage'
import './App.css'

const navItems = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { path: '/search', icon: Search, label: 'Search Jobs' },
  { path: '/jobs', icon: Briefcase, label: 'All Jobs' },
  { path: '/bookmarks', icon: Bookmark, label: 'Bookmarks' },
  { path: '/applied', icon: CheckCircle, label: 'Applied' },
]

function App() {
  const location = useLocation()

  return (
    <div className="app-layout">
      {/* ── Sidebar ────────────────────────────────────────────────── */}
      <aside className="sidebar" id="sidebar">
        <div className="sidebar-header">
          <div className="sidebar-logo">
            <div className="logo-icon">
              <Sparkles size={20} color="white" />
            </div>
            <div>
              <h1>JobFinder AI</h1>
              <span className="subtitle">Smart Job Dashboard</span>
            </div>
          </div>
        </div>

        <nav className="sidebar-nav">
          {navItems.map(({ path, icon: Icon, label }) => (
            <NavLink
              key={path}
              to={path}
              className={({ isActive }) =>
                `nav-link${isActive ? ' active' : ''}`
              }
              end={path === '/'}
              id={`nav-${label.toLowerCase().replace(/\s/g, '-')}`}
            >
              <Icon className="nav-icon" size={20} />
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      {/* ── Main ──────────────────────────────────────────────────── */}
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/jobs" element={<JobsPage />} />
          <Route path="/bookmarks" element={<BookmarksPage />} />
          <Route path="/applied" element={<AppliedPage />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
