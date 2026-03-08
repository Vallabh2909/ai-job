import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
    Briefcase,
    Search,
    Bookmark,
    CheckCircle,
    TrendingUp,
    ArrowRight,
    Clock,
} from 'lucide-react'
import { getStats, getSessions } from '../api'

function Dashboard() {
    const [stats, setStats] = useState(null)
    const [sessions, setSessions] = useState([])
    const [loading, setLoading] = useState(true)
    const navigate = useNavigate()

    useEffect(() => {
        async function fetchData() {
            try {
                const [statsData, sessionsData] = await Promise.all([
                    getStats(),
                    getSessions(),
                ])
                setStats(statsData)
                setSessions(sessionsData.slice(0, 5))
            } catch (err) {
                console.error('Dashboard fetch error:', err)
            } finally {
                setLoading(false)
            }
        }
        fetchData()
    }, [])

    if (loading) {
        return (
            <div className="loading-state">
                <div className="spinner" />
                <span>Loading dashboard...</span>
            </div>
        )
    }

    return (
        <div>
            <div className="page-header animate-in">
                <h2>Dashboard</h2>
                <p>Overview of your job search progress</p>
            </div>

            {/* ── Stats Grid ──────────────────────────────────────────── */}
            <div className="stats-grid">
                <div className="stat-card animate-in animate-in-delay-1" id="stat-total-jobs">
                    <div className="stat-icon">
                        <Briefcase size={20} />
                    </div>
                    <div className="stat-value">{stats?.total_jobs || 0}</div>
                    <div className="stat-label">Total Jobs Found</div>
                </div>

                <div className="stat-card animate-in animate-in-delay-2" id="stat-searches">
                    <div className="stat-icon">
                        <Search size={20} />
                    </div>
                    <div className="stat-value">{stats?.total_sessions || 0}</div>
                    <div className="stat-label">Searches Made</div>
                </div>

                <div className="stat-card animate-in animate-in-delay-3" id="stat-bookmarked">
                    <div className="stat-icon">
                        <Bookmark size={20} />
                    </div>
                    <div className="stat-value">{stats?.bookmarked || 0}</div>
                    <div className="stat-label">Bookmarked</div>
                </div>

                <div className="stat-card animate-in animate-in-delay-4" id="stat-applied">
                    <div className="stat-icon">
                        <CheckCircle size={20} />
                    </div>
                    <div className="stat-value">{stats?.applied || 0}</div>
                    <div className="stat-label">Applied</div>
                </div>

                <div className="stat-card animate-in animate-in-delay-4" id="stat-avg-score">
                    <div className="stat-icon">
                        <TrendingUp size={20} />
                    </div>
                    <div className="stat-value">{stats?.avg_match_score || 0}%</div>
                    <div className="stat-label">Avg Match Score</div>
                </div>
            </div>

            {/* ── Quick Actions ───────────────────────────────────────── */}
            <div style={{ display: 'flex', gap: 12, marginBottom: 32 }}>
                <button
                    className="btn btn-primary animate-in"
                    onClick={() => navigate('/search')}
                    id="btn-new-search"
                >
                    <Search size={16} />
                    New Search
                </button>
                <button
                    className="btn btn-secondary animate-in"
                    onClick={() => navigate('/jobs')}
                    id="btn-view-all"
                >
                    View All Jobs
                    <ArrowRight size={16} />
                </button>
            </div>

            {/* ── Recent Sessions ─────────────────────────────────────── */}
            <div className="animate-in" style={{ animationDelay: '0.25s' }}>
                <h3 style={{ fontSize: 18, fontWeight: 700, marginBottom: 16 }}>
                    Recent Searches
                </h3>
                {sessions.length === 0 ? (
                    <div className="empty-state">
                        <div className="empty-icon">🔍</div>
                        <h3>No searches yet</h3>
                        <p>Start your first job search to see results here.</p>
                        <button
                            className="btn btn-primary"
                            onClick={() => navigate('/search')}
                        >
                            <Search size={16} />
                            Start Searching
                        </button>
                    </div>
                ) : (
                    <div className="sessions-grid">
                        {sessions.map((s) => (
                            <div
                                key={s.id}
                                className="session-card"
                                onClick={() => navigate(`/jobs?session=${s.id}`)}
                                id={`session-${s.id}`}
                            >
                                <div className="session-card-header">
                                    <span className="session-card-title">{s.search_keywords}</span>
                                    <span className={`status-badge status-${s.status}`}>
                                        <span className="status-dot" />
                                        {s.status}
                                    </span>
                                </div>
                                <div className="session-card-meta">
                                    <span>📍 {s.search_location}</span>
                                    <span>
                                        <Briefcase size={12} /> {s.job_count} jobs
                                    </span>
                                    <span>
                                        <Clock size={12} />{' '}
                                        {new Date(s.created_at).toLocaleDateString()}
                                    </span>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    )
}

export default Dashboard
