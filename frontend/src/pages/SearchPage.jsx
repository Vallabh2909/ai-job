import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
    Search,
    MapPin,
    Layers,
    ArrowRight,
    Loader2,
    FileText,
    Upload,
} from 'lucide-react'
import { startSearch, importJobs } from '../api'

function SearchPage() {
    const [keywords, setKeywords] = useState('')
    const [location, setLocation] = useState('Pune')
    const [pages, setPages] = useState(2)
    const [loading, setLoading] = useState(false)
    const [importMode, setImportMode] = useState(false)
    const [jsonText, setJsonText] = useState('')
    const [toast, setToast] = useState(null)
    const navigate = useNavigate()

    const showToast = (message, type = 'success') => {
        setToast({ message, type })
        setTimeout(() => setToast(null), 3000)
    }

    const handleSearch = async (e) => {
        e.preventDefault()
        if (!keywords.trim()) return

        setLoading(true)
        try {
            const session = await startSearch({
                search_keywords: keywords.trim(),
                search_location: location.trim(),
                pages,
            })
            showToast('🤖 AI Agent launched! It will parse your resume, scrape LinkedIn, and score jobs. This takes 2-5 minutes...')
            setTimeout(() => navigate(`/jobs?session=${session.id}`), 2000)
        } catch (err) {
            showToast(err.message, 'error')
        } finally {
            setLoading(false)
        }
    }

    const handleImport = async (e) => {
        e.preventDefault()
        try {
            const data = JSON.parse(jsonText)
            await importJobs({
                candidate_summary: data.candidate_summary || '',
                search_keywords: data.search_keywords || 'Imported',
                search_location: data.search_location || 'Unknown',
                matched_jobs: data.matched_jobs || [],
            })
            showToast('Jobs imported successfully!')
            setTimeout(() => navigate('/jobs'), 1000)
        } catch (err) {
            showToast(`Import error: ${err.message}`, 'error')
        }
    }

    return (
        <div>
            <div className="page-header animate-in">
                <h2>Search Jobs</h2>
                <p>Run the AI agent to find, match, and score jobs from LinkedIn against your resume</p>
            </div>

            {/* ── Toggle ──────────────────────────────────────────────── */}
            <div className="filters-bar animate-in" style={{ animationDelay: '0.05s' }}>
                <button
                    className={`filter-chip ${!importMode ? 'active' : ''}`}
                    onClick={() => setImportMode(false)}
                    id="tab-search"
                >
                    <Search size={12} style={{ marginRight: 4 }} />
                    AI Agent Search
                </button>
                <button
                    className={`filter-chip ${importMode ? 'active' : ''}`}
                    onClick={() => setImportMode(true)}
                    id="tab-import"
                >
                    <Upload size={12} style={{ marginRight: 4 }} />
                    Import JSON
                </button>
            </div>

            {!importMode ? (
                /* ── Search Form ─────────────────────────────────────────── */
                <form
                    onSubmit={handleSearch}
                    className="animate-in"
                    style={{
                        animationDelay: '0.1s',
                        maxWidth: 600,
                    }}
                >
                    <div
                        style={{
                            background: 'var(--bg-card)',
                            border: '1px solid var(--border-subtle)',
                            borderRadius: 'var(--radius-xl)',
                            padding: 32,
                            backdropFilter: 'blur(20px)',
                        }}
                    >
                        <div className="form-group">
                            <label htmlFor="search-keywords">
                                <Search size={12} style={{ marginRight: 4, verticalAlign: 'middle' }} />
                                Keywords
                            </label>
                            <input
                                id="search-keywords"
                                className="form-input"
                                type="text"
                                placeholder="e.g. Data Scientist, Machine Learning Engineer"
                                value={keywords}
                                onChange={(e) => setKeywords(e.target.value)}
                                required
                            />
                        </div>

                        <div className="form-group">
                            <label htmlFor="search-location">
                                <MapPin size={12} style={{ marginRight: 4, verticalAlign: 'middle' }} />
                                Location
                            </label>
                            <input
                                id="search-location"
                                className="form-input"
                                type="text"
                                placeholder="e.g. Pune, Bangalore, Remote"
                                value={location}
                                onChange={(e) => setLocation(e.target.value)}
                                required
                            />
                        </div>

                        <div className="form-group">
                            <label htmlFor="search-pages">
                                <Layers size={12} style={{ marginRight: 4, verticalAlign: 'middle' }} />
                                Pages to Scrape
                            </label>
                            <input
                                id="search-pages"
                                className="form-input"
                                type="number"
                                min={1}
                                max={10}
                                value={pages}
                                onChange={(e) => setPages(Number(e.target.value))}
                            />
                            <span
                                style={{
                                    fontSize: 11,
                                    color: 'var(--text-muted)',
                                    marginTop: 4,
                                    display: 'block',
                                }}
                            >
                                ~25 jobs per page. The AI agent parses your resume, scrapes jobs, and scores matches (takes 2-5 min).
                            </span>
                        </div>

                        <button
                            type="submit"
                            className="btn btn-primary"
                            disabled={loading}
                            id="btn-start-search"
                            style={{ width: '100%', justifyContent: 'center' }}
                        >
                            {loading ? (
                                <>
                                    <Loader2 size={16} className="spin" />
                                    Searching...
                                </>
                            ) : (
                                <>
                                    <Search size={16} />
                                    Launch AI Agent
                                    <ArrowRight size={16} />
                                </>
                            )}
                        </button>
                    </div>
                </form>
            ) : (
                /* ── Import Form ─────────────────────────────────────────── */
                <form
                    onSubmit={handleImport}
                    className="animate-in"
                    style={{ animationDelay: '0.1s', maxWidth: 600 }}
                >
                    <div
                        style={{
                            background: 'var(--bg-card)',
                            border: '1px solid var(--border-subtle)',
                            borderRadius: 'var(--radius-xl)',
                            padding: 32,
                            backdropFilter: 'blur(20px)',
                        }}
                    >
                        <div className="form-group">
                            <label htmlFor="import-json">
                                <FileText size={12} style={{ marginRight: 4, verticalAlign: 'middle' }} />
                                Paste JSON
                            </label>
                            <textarea
                                id="import-json"
                                className="form-input"
                                placeholder='Paste your jobs.json content here...'
                                value={jsonText}
                                onChange={(e) => setJsonText(e.target.value)}
                                rows={12}
                                style={{ fontFamily: 'monospace', fontSize: 12 }}
                                required
                            />
                        </div>

                        <button
                            type="submit"
                            className="btn btn-primary"
                            id="btn-import"
                            style={{ width: '100%', justifyContent: 'center' }}
                        >
                            <Upload size={16} />
                            Import Jobs
                        </button>
                    </div>
                </form>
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

export default SearchPage
