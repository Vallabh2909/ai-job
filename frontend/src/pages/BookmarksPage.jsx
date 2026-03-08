import { useState, useEffect } from 'react'
import {
    Bookmark,
    BookmarkCheck,
    ExternalLink,
    Building2,
    MapPin,
    Clock,
    Star,
    CheckCircle,
    Trash2,
} from 'lucide-react'
import { getJobs, updateJob, deleteJob } from '../api'

function BookmarksPage() {
    const [jobs, setJobs] = useState([])
    const [loading, setLoading] = useState(true)
    const [toast, setToast] = useState(null)

    const showToast = (message, type = 'success') => {
        setToast({ message, type })
        setTimeout(() => setToast(null), 3000)
    }

    const fetchJobs = async () => {
        try {
            const data = await getJobs({ bookmarked: true })
            setJobs(data)
        } catch (err) {
            console.error(err)
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        fetchJobs()
    }, [])

    const removeBookmark = async (job) => {
        try {
            await updateJob(job.id, { is_bookmarked: false })
            setJobs((prev) => prev.filter((j) => j.id !== job.id))
            showToast('Bookmark removed')
        } catch (err) {
            showToast(err.message, 'error')
        }
    }

    const toggleApplied = async (job) => {
        try {
            const updated = await updateJob(job.id, { is_applied: !job.is_applied })
            setJobs((prev) =>
                prev.map((j) => (j.id === job.id ? { ...j, ...updated } : j))
            )
            showToast(updated.is_applied ? 'Marked as applied!' : 'Unmarked')
        } catch (err) {
            showToast(err.message, 'error')
        }
    }

    if (loading) {
        return (
            <div className="loading-state">
                <div className="spinner" />
                <span>Loading bookmarks...</span>
            </div>
        )
    }

    return (
        <div>
            <div className="page-header animate-in">
                <h2>Bookmarked Jobs</h2>
                <p>{jobs.length} job{jobs.length !== 1 ? 's' : ''} bookmarked</p>
            </div>

            {jobs.length === 0 ? (
                <div className="empty-state animate-in">
                    <div className="empty-icon">🏷️</div>
                    <h3>No bookmarks yet</h3>
                    <p>Bookmark jobs you're interested in to save them here for later.</p>
                </div>
            ) : (
                <div className="jobs-list">
                    {jobs.map((job, index) => (
                        <div
                            key={job.id}
                            className="job-card animate-in"
                            style={{ animationDelay: `${Math.min(index * 0.03, 0.5)}s` }}
                            id={`bookmark-${job.id}`}
                        >
                            <div className="job-card-header">
                                <div>
                                    <div className="job-card-company">
                                        <Building2 size={13} style={{ marginRight: 4, verticalAlign: 'middle' }} />
                                        {job.company || 'Unknown Company'}
                                    </div>
                                    <div className="job-card-title">{job.title}</div>
                                </div>
                                <div className="job-card-actions">
                                    {job.match_score != null && (
                                        <span className={`job-card-score ${job.match_score >= 70 ? 'score-high' : job.match_score >= 40 ? 'score-medium' : 'score-low'}`}>
                                            <Star size={12} />
                                            {job.match_score}%
                                        </span>
                                    )}
                                    <button
                                        className="icon-btn active"
                                        onClick={() => removeBookmark(job)}
                                        title="Remove bookmark"
                                    >
                                        <BookmarkCheck size={16} />
                                    </button>
                                    <button
                                        className={`icon-btn ${job.is_applied ? 'applied' : ''}`}
                                        onClick={() => toggleApplied(job)}
                                        title={job.is_applied ? 'Unmark applied' : 'Mark as applied'}
                                    >
                                        <CheckCircle size={16} />
                                    </button>
                                    {job.job_url && (
                                        <a
                                            href={job.job_url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="icon-btn"
                                            title="View on LinkedIn"
                                            onClick={(e) => e.stopPropagation()}
                                        >
                                            <ExternalLink size={14} />
                                        </a>
                                    )}
                                </div>
                            </div>
                            <div className="job-card-meta">
                                {job.location && (
                                    <span><MapPin size={12} /> {job.location}</span>
                                )}
                                {job.posted && (
                                    <span><Clock size={12} /> {job.posted}</span>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {toast && (
                <div className="toast-container">
                    <div className={`toast toast-${toast.type}`}>{toast.message}</div>
                </div>
            )}
        </div>
    )
}

export default BookmarksPage
