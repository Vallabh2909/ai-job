import { useState, useEffect } from 'react'
import {
    ExternalLink,
    Building2,
    MapPin,
    Clock,
    Star,
    CheckCircle,
    Bookmark,
} from 'lucide-react'
import { getJobs, updateJob } from '../api'

function AppliedPage() {
    const [jobs, setJobs] = useState([])
    const [loading, setLoading] = useState(true)
    const [toast, setToast] = useState(null)

    const showToast = (message, type = 'success') => {
        setToast({ message, type })
        setTimeout(() => setToast(null), 3000)
    }

    const fetchJobs = async () => {
        try {
            const data = await getJobs({ applied: true })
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

    const unmarkApplied = async (job) => {
        try {
            await updateJob(job.id, { is_applied: false })
            setJobs((prev) => prev.filter((j) => j.id !== job.id))
            showToast('Unmarked as applied')
        } catch (err) {
            showToast(err.message, 'error')
        }
    }

    if (loading) {
        return (
            <div className="loading-state">
                <div className="spinner" />
                <span>Loading applied jobs...</span>
            </div>
        )
    }

    return (
        <div>
            <div className="page-header animate-in">
                <h2>Applied Jobs</h2>
                <p>{jobs.length} application{jobs.length !== 1 ? 's' : ''} tracked</p>
            </div>

            {jobs.length === 0 ? (
                <div className="empty-state animate-in">
                    <div className="empty-icon">✅</div>
                    <h3>No applications yet</h3>
                    <p>Mark jobs as applied to track your application progress here.</p>
                </div>
            ) : (
                <div className="jobs-list">
                    {jobs.map((job, index) => (
                        <div
                            key={job.id}
                            className="job-card animate-in"
                            style={{ animationDelay: `${Math.min(index * 0.03, 0.5)}s` }}
                            id={`applied-${job.id}`}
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
                                        className="icon-btn applied"
                                        onClick={() => unmarkApplied(job)}
                                        title="Unmark as applied"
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
                                <span className="tag tag-green">
                                    <CheckCircle size={10} /> Applied
                                </span>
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

export default AppliedPage
