import { useEffect } from 'react'
import { BrowserRouter, Link, Route, Routes, useNavigate, useSearchParams } from 'react-router-dom'
import { Layout } from './components/Layout'
import { StatusBadge } from './components/StatusBadge'
import './App.css'

function Landing() { return <><p className="eyebrow">A little magic, thoughtfully organized</p><h1>Secret Santa,<br />sorted.</h1><p className="lead">Bring your people together for a gift exchange that feels effortless.</p><Link className="button" to="/organizer">Create an event <span aria-hidden="true">→</span></Link></> }
function Organizer() { return <><p className="eyebrow">Organizer space</p><h1>Your celebrations,<br />all in one place.</h1><p className="lead">Sign in to create and manage your Secret Santa events.</p><section className="card"><label htmlFor="organizer-id">Organizer ID</label><input id="organizer-id" placeholder="Enter your organizer ID" /><button type="button" className="button">Continue</button><p className="muted">Login is a placeholder while organizer authentication is being built.</p></section></> }
function EventPage() { return <><p className="eyebrow">Event workspace</p><h1>Event details</h1><p className="lead">Your event dashboard will appear here.</p><StatusBadge status="created" /></> }
function Join() { const [params] = useSearchParams(); const navigate = useNavigate(); useEffect(() => { const token = params.get('token'); if (token) { sessionStorage.setItem('inviteToken', token); navigate('/me', { replace: true }); } else if (sessionStorage.getItem('inviteToken')) navigate('/me', { replace: true }); }, [params, navigate]); return <p>Checking your invitation…</p> }
function ParticipantHome() { return <><p className="eyebrow">Your exchange</p><h1>Welcome, Santa.</h1><p className="lead">Your participant home will appear here.</p></> }
function App() { return <BrowserRouter><Layout><Routes><Route path="/" element={<Landing />} /><Route path="/organizer" element={<Organizer />} /><Route path="/organizer/events/:id" element={<EventPage />} /><Route path="/join" element={<Join />} /><Route path="/me" element={<ParticipantHome />} /><Route path="*" element={<><h1>Page not found</h1><Link to="/">Back home</Link></>} /></Routes></Layout></BrowserRouter> }
export default App
