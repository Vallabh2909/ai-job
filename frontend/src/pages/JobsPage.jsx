import { useState, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
    Search,
    ExternalLink,
    Bookmark,
    BookmarkCheck,
    CheckCircle,
    MapPin,
    Building2,
    Clock,
    Star,
    X,
    Trash2,
} from 'lucide-react'
import { getJobs, updateJob, deleteJob, getSession } from '../api'

function getScoreClass(score) {
    if (!score && score !== 0) return ''
    if (score >= 70) return 'score-high'
    if (score >= 40) return 'score-medium'
    return 'score-low'
}

function tryParseJSON(text) {
    try {
        return JSON.parse(text)
    } catch {
        return []
    }
}

function JobsPage() {
    const [searchParams] = useSearchParams()
    const sessionId = searchParams.get('session')

    const [jobs, setJobs] = useState([])
    const [loading, setLoading] = useState(true)
    const [searchTerm, setSearchTerm] = useState('')
    const [selectedJob, setSelectedJob] = useState(null)
    const [sessionInfo, setSessionInfo] = useState(null)
    const [toast, setToast] = useState(null)

    const showToast = (message, type = 'success') => {
        setToast({ message, type })
        setTimeout(() => setToast(null), 3000)
    }

    const fetchJobs = async () => {
        try {
            const params = {}
            if (sessionId) params.session_id = sessionId
            if (searchTerm) params.search = searchTerm
            const data = await getJobs(params)
            setJobs(data)
        } catch (err) {
            console.error('Fetch jobs error:', err)
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        fetchJobs()
        if (sessionId) {
            getSession(sessionId)
                .then(setSessionInfo)
                .catch(() => { })
        }
    }, [sessionId])

    useEffect(() => {
        const timer = setTimeout(fetchJobs, 300)
        return () => clearTimeout(timer)
    }, [searchTerm])

    const toggleBookmark = async (e, job) => {
        e.stopPropagation()
        try {
            const updated = await updateJob(job.id, {
                is_bookmarked: !job.is_bookmarked,
            })
            setJobs((prev) =>
                prev.map((j) => (j.id === job.id ? { ...j, ...updated } : j))
            )
            if (selectedJob?.id === job.id) setSelectedJob({ ...selectedJob, ...updated })
            showToast(updated.is_bookmarked ? 'Bookmarked!' : 'Bookmark removed')
        } catch (err) {
            showToast(err.message, 'error')
        }
    }

    const toggleApplied = async (e, job) => {
        e.stopPropagation()
        try {
            const updated = await updateJob(job.id, {
                is_applied: !job.is_applied,
            })
            setJobs((prev) =>
                prev.map((j) => (j.id === job.id ? { ...j, ...updated } : j))
            )
            if (selectedJob?.id === job.id) setSelectedJob({ ...selectedJob, ...updated })
            showToast(updated.is_applied ? 'Marked as applied!' : 'Unmarked')
        } catch (err) {
            showToast(err.message, 'error')
        }
    }

    const handleDelete = async (e, job) => {
        e.stopPropagation()
        try {
            await deleteJob(job.id)
            setJobs((prev) => prev.filter((j) => j.id !== job.id))
            if (selectedJob?.id === job.id) setSelectedJob(null)
            showToast('Job deleted')
        } catch (err) {
            showToast(err.message, 'error')
        }
    }

    if (loading) {
        return (
            <div className="loading-state">
                <div className="spinner" />
                <span>Loading jobs...</span>
            </div>
        )
    }

    return (
        <div>
            <div className="page-header animate-in">
                <h2>
                    {sessionInfo
                        ? `Jobs — ${sessionInfo.search_keywords}`
                        : 'All Jobs'}
                </h2>
                <p>
                    {sessionInfo
                        ? `${sessionInfo.search_location} · ${jobs.length} jobs found`
                        : `${jobs.length} jobs in your database`}
                </p>
            </div>

            {/* ── Search ──────────────────────────────────────────────── */}
            <div className="search-bar animate-in" style={{ animationDelay: '0.05s' }}>
                <div className="search-input-wrapper">
                    <Search className="search-icon" size={18} />
                    <input
                        className="search-input"
                        type="text"
                        placeholder="Filter by title, company, or location..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        id="filter-jobs"
                    />
                </div>
            </div>

            {/* ── Job List ────────────────────────────────────────────── */}
            {jobs.length === 0 ? (
                <div className="empty-state animate-in">
                    <div className="empty-icon">📋</div>
                    <h3>No jobs found</h3>
                    <p>Try a different search or start a new scrape from the Search page.</p>
                </div>
            ) : (
                <div className="jobs-list">
                    {jobs.map((job, index) => (
                        <div
                            key={job.id}
                            className={`job-card animate-in`}
                            style={{ animationDelay: `${Math.min(index * 0.03, 0.5)}s` }}
                            onClick={() => setSelectedJob(job)}
                            id={`job-${job.id}`}
                        >
                            <div className="job-card-header">
                                <div>
                                    <div className="job-card-company">
                                        <Building2
                                            size={13}
                                            style={{ marginRight: 4, verticalAlign: 'middle' }}
                                        />
                                        {job.company || 'Unknown Company'}
                                    </div>
                                    <div className="job-card-title">{job.title}</div>
                                </div>
                                <div className="job-card-actions">
                                    {job.match_score != null && (
                                        <span
                                            className={`job-card-score ${getScoreClass(job.match_score)}`}
                                        >
                                            <Star size={12} />
                                            {job.match_score}%
                                        </span>
                                    )}
                                    <button
                                        className={`icon-btn ${job.is_bookmarked ? 'active' : ''}`}
                                        onClick={(e) => toggleBookmark(e, job)}
                                        title={job.is_bookmarked ? 'Remove bookmark' : 'Bookmark'}
                                    >
                                        {job.is_bookmarked ? (
                                            <BookmarkCheck size={16} />
                                        ) : (
                                            <Bookmark size={16} />
                                        )}
                                    </button>
                                    <button
                                        className={`icon-btn ${job.is_applied ? 'applied' : ''}`}
                                        onClick={(e) => toggleApplied(e, job)}
                                        title={
                                            job.is_applied ? 'Unmark applied' : 'Mark as applied'
                                        }
                                    >
                                        <CheckCircle size={16} />
                                    </button>
                                    <button
                                        className="icon-btn"
                                        onClick={(e) => handleDelete(e, job)}
                                        title="Delete"
                                    >
                                        <Trash2 size={14} />
                                    </button>
                                </div>
                            </div>
                            <div className="job-card-meta">
                                {job.location && (
                                    <span>
                                        <MapPin size={12} /> {job.location}
                                    </span>
                                )}
                                {job.posted && (
                                    <span>
                                        <Clock size={12} /> {job.posted}
                                    </span>
                                )}
                                {job.employment_type && (
                                    <span className="tag">{job.employment_type}</span>
                                )}
                                {job.seniority_level && (
                                    <span className="tag tag-purple">{job.seniority_level}</span>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* ── Job Detail Panel ────────────────────────────────────── */}
            {selectedJob && (
                <div className="modal-overlay" onClick={() => setSelectedJob(null)}>
                    <div
                        className="modal"
                        style={{ maxWidth: 720, maxHeight: '90vh' }}
                        onClick={(e) => e.stopPropagation()}
                    >
                        <div className="modal-header">
                            <h3>{selectedJob.title}</h3>
                            <button
                                className="icon-btn"
                                onClick={() => setSelectedJob(null)}
                            >
                                <X size={20} />
                            </button>
                        </div>
                        <div className="modal-body">
                            <div
                                style={{
                                    display: 'flex',
                                    gap: 16,
                                    flexWrap: 'wrap',
                                    marginBottom: 20,
                                }}
                            >
                                {selectedJob.company && (
                                    <span className="tag tag-blue">
                                        <Building2 size={12} /> {selectedJob.company}
                                    </span>
                                )}
                                {selectedJob.location && (
                                    <span className="tag">
                                        <MapPin size={12} /> {selectedJob.location}
                                    </span>
                                )}
                                {selectedJob.match_score != null && (
                                    <span
                                        className={`tag ${selectedJob.match_score >= 70
                                                ? 'tag-green'
                                                : selectedJob.match_score >= 40
                                                    ? 'tag-purple'
                                                    : 'tag-pink'
                                            }`}
                                    >
                                        <Star size={12} /> Score: {selectedJob.match_score}%
                                    </span>
                                )}
                            </div>

                            {selectedJob.match_reason && (
                                <div className="job-detail-section">
                                    <h4>Match Reason</h4>
                                    <p>{selectedJob.match_reason}</p>
                                </div>
                            )}

                            {selectedJob.matching_skills && (
                                <div className="job-detail-section">
                                    <h4>Matching Skills</h4>
                                    <div className="skills-list">
                                        {tryParseJSON(selectedJob.matching_skills).map(
                                            (skill, i) => (
                                                <span key={i} className="tag tag-green">
                                                    {skill}
                                                </span>
                                            )
                                        )}
                                    </div>
                                </div>
                            )}

                            {selectedJob.key_requirements && (
                                <div className="job-detail-section">
                                    <h4>Key Requirements</h4>
                                    <div className="skills-list">
                                        {tryParseJSON(selectedJob.key_requirements).map(
                                            (req, i) => (
                                                <span key={i} className="tag tag-purple">
                                                    {req}
                                                </span>
                                            )
                                        )}
                                    </div>
                                </div>
                            )}

                            {selectedJob.description && (
                                <div className="job-detail-section">
                                    <h4>Description</h4>
                                    <p style={{ fontSize: 13 }}>{selectedJob.description}</p>
                                </div>
                            )}

                            {selectedJob.job_url && (
                                <a
                                    href={selectedJob.job_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="btn btn-primary"
                                    style={{ marginTop: 12 }}
                                    id="btn-view-linkedin"
                                >
                                    <ExternalLink size={16} />
                                    View on LinkedIn
                                </a>
                            )}
                        </div>
                    </div>
                </div>
            )}

            {/* ── Toast ────────────────────────────────────────────────── */}
            {toast && (
                <div className="toast-container">
                    <div className={`toast toast-${toast.type}`}>{toast.message}</div>
                </div>
            )}
        </div>
    )
}

export default JobsPage
