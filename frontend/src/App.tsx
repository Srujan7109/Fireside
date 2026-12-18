import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { BrowserRouter, Link, Route, Routes, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { Layout } from './components/Layout'
import { StatusBadge } from './components/StatusBadge'
import * as api from './api/organizer'
import { ApiError } from './api/client'
import type { AuditResponse, EventResponse, ParticipantResponse, RestrictionResponse, SummaryResponse } from './api/types'
import './App.css'

function Landing() { return <><p className="eyebrow">A little magic, thoughtfully organized</p><h1>Secret Santa,<br />sorted.</h1><p className="lead">Bring your people together for a gift exchange that feels effortless.</p><Link className="button" to="/organizer">Create an event <span aria-hidden="true">→</span></Link></> }

function Organizer() {
  const [organizerId, setOrganizerId] = useState(localStorage.getItem('organizerId') || '')
  const [events, setEvents] = useState<EventResponse[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [creating, setCreating] = useState(false)
  const [formError, setFormError] = useState('')
  const navigate = useNavigate()
  const loadEvents = useCallback(async () => { setLoading(true); setError(''); try { setEvents(await api.listEvents()) } catch (e) { setError(message(e)) } finally { setLoading(false) } }, [])
  function login(e: FormEvent) { e.preventDefault(); localStorage.setItem('organizerId', organizerId.trim()); void loadEvents() }
  async function create(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); setCreating(true); setFormError('')
    const data = new FormData(e.currentTarget)
    try { const event = await api.createEvent({ name: String(data.get('name')), budget: Number(data.get('budget')), registration_deadline: new Date(String(data.get('registration_deadline'))).toISOString(), dispatch_deadline: new Date(String(data.get('dispatch_deadline'))).toISOString(), exchange_date: new Date(String(data.get('exchange_date'))).toISOString() }); navigate(`/organizer/events/${event.id}`) }
    catch (err) { setFormError(message(err)) } finally { setCreating(false) }
  }
  return <><p className="eyebrow">Organizer space</p><h1>Your celebrations,<br />all in one place.</h1><p className="lead">Sign in to create and manage your Secret Santa events.</p>
    <section className="card"><form onSubmit={login}><label htmlFor="organizer-id">Organizer ID</label><input id="organizer-id" value={organizerId} onChange={e => setOrganizerId(e.target.value)} required placeholder="Enter your organizer ID" /><button className="button" disabled={loading}>Continue</button></form><p className="muted">Login is a placeholder while organizer authentication is being built.</p>{error && <ErrorText text={error} />}</section>
    {localStorage.getItem('organizerId') && <><section><h2>My events</h2>{loading ? <p>Loading events…</p> : events.map(event => <p key={event.id}><Link to={`/organizer/events/${event.id}`}>{event.name}</Link> · <StatusBadge status={event.state} /></p>)}{!loading && !events.length && <p>No events yet.</p>}{error && <ErrorText text={error} />}</section>
      <section className="card"><h2>Create an event</h2><form onSubmit={create}><label>Event name<input name="name" required /></label><label>Budget<input name="budget" type="number" min="1" step="0.01" required /></label><label>Registration deadline<input name="registration_deadline" type="datetime-local" required /></label><label>Dispatch deadline<input name="dispatch_deadline" type="datetime-local" required /></label><label>Exchange date<input name="exchange_date" type="date" required /></label><button className="button" disabled={creating}>{creating ? 'Creating…' : 'Create event'}</button>{formError && <ErrorText text={formError} />}</form></section></>}
  </>
}

function message(error: unknown) { return error instanceof ApiError ? error.message : error instanceof Error ? error.message : 'Something went wrong. Please try again.' }
function ErrorText({ text }: { text: string }) { return <p role="alert" style={{ color: '#a12622' }}>{text}</p> }
type Action = 'open' | 'close' | 'validate' | 'draw' | 'reveal' | 'cancel' | 'approve' | 'reject' | 'invite' | 'restriction'

function EventPage() {
  const { id = '' } = useParams()
  const [event, setEvent] = useState<EventResponse | null>(null)
  const [participants, setParticipants] = useState<ParticipantResponse[]>([])
  const [summary, setSummary] = useState<SummaryResponse | null>(null)
  const [restrictions, setRestrictions] = useState<RestrictionResponse[]>([])
  const [audit, setAudit] = useState<AuditResponse[]>([])
  const [recovery, setRecovery] = useState<Record<string, number | string | boolean | null> | null>(null)
  const [proposalId, setProposalId] = useState('')
  const [inviteUrl, setInviteUrl] = useState('')
  const [validation, setValidation] = useState<string[]>([])
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState<Action | null>(null)
  const [error, setError] = useState('')
  const [clipboard, setClipboard] = useState('')
  const drawKey = useRef<string | null>(null)
  const refresh = useCallback(async () => {
    setError('')
    try {
      const [ev, ps, sm, rs, logs, rec] = await Promise.all([api.getEvent(id), api.listParticipants(id), api.getSummary(id), api.listRestrictions(id), api.listAudit(id), api.getRecovery(id).catch(() => null)])
      setEvent(ev); setParticipants(ps); setSummary(sm); setRestrictions(rs); setAudit(logs)
      const summary = rec?.summary || {}
      const pending = Object.keys(summary).length > 0 && !['false', '0', 'null', ''].includes(String(summary.pending ?? true).toLowerCase())
      setRecovery(pending ? summary : null)
      const pid = summary.proposal_id ?? summary.id
      setProposalId(pid == null ? '' : String(pid))
    } catch (e) { setError(message(e)) }
  }, [id])
  useEffect(() => { void refresh() }, [refresh])
  async function perform(action: Action, callback: () => Promise<unknown>, success?: (result: unknown) => void) {
    setBusy(action); setError(''); setNotice(''); setValidation([])
    try { const result = await callback(); success?.(result); await refresh() } catch (e) { setError(message(e)) } finally { setBusy(null) }
  }
  const state = (event?.state || '').toLowerCase()
  const actions: { label: string; action: Action; run: () => Promise<unknown> }[] = []
  if (state === 'created') actions.push({ label: 'Open registration', action: 'open', run: () => api.openEvent(id) })
  if (state === 'open' || state === 'registration_open') actions.push({ label: 'Close', action: 'close', run: () => api.closeEvent(id) })
  if (state === 'closed') actions.push({ label: 'Validate', action: 'validate', run: () => api.validateEvent(id) })
  if (state === 'validated') actions.push({ label: 'Draw', action: 'draw', run: () => { drawKey.current ??= crypto.randomUUID(); return api.drawEvent(id, drawKey.current) } })
  if (state === 'drawn') actions.push({ label: 'Reveal', action: 'reveal', run: () => api.revealEvent(id) })
  if (!['cancelled', 'canceled', 'revealed'].includes(state)) actions.push({ label: 'Cancel', action: 'cancel', run: () => api.cancelEvent(id) })
  async function lifecycle(action: Action, run: () => Promise<unknown>) {
    await perform(action, run, result => {
      if (action === 'validate') { const v = result as { valid: boolean; message: string | null; details: string[] }; setValidation(v.valid ? ['Event is valid.'] : [v.message, ...v.details].filter((x): x is string => Boolean(x))) }
      if (action === 'draw') { const count = (result as { assignment_count: number | null }).assignment_count; setNotice(`Assignments generated (${count ?? 0})`); drawKey.current = null }
    })
  }
  async function invite(e: FormEvent<HTMLFormElement>) { e.preventDefault(); const data = new FormData(e.currentTarget); await perform('invite', () => api.inviteParticipant(id, { name: String(data.get('name')), email: String(data.get('email')) }), value => { const result = value as { invite_url?: string; invite_token?: string }; setInviteUrl(result.invite_url || `${location.origin}/join?token=${encodeURIComponent(result.invite_token || '')}`); e.currentTarget.reset() }) }
  async function addRestriction(e: FormEvent<HTMLFormElement>) { e.preventDefault(); const data = new FormData(e.currentTarget); await perform('restriction', () => api.addRestriction(id, { a: String(data.get('a')), b: String(data.get('b')), mutual: data.get('mutual') === 'on' })) }
  async function copyInvite() { try { await navigator.clipboard.writeText(inviteUrl); setClipboard('Copied.') } catch { setClipboard('Copy failed. Select and copy the link.') } }
  async function recoveryAction(approve: boolean) { const pid = proposalId || 'pending'; await perform(approve ? 'approve' : 'reject', () => approve ? api.approveRecovery(id, pid) : api.rejectRecovery(id, pid)) }

  return <><p className="eyebrow">Event workspace</p>{event ? <><h1>{event.name}</h1><p>Budget: {event.budget} · Registration deadline: {new Date(event.registration_deadline).toLocaleString()} · Dispatch deadline: {new Date(event.dispatch_deadline).toLocaleString()} · Exchange: {new Date(event.exchange_date).toLocaleDateString()}</p><StatusBadge status={event.state} />
    <section><h2>Event lifecycle</h2>{actions.map(({ label, action, run }) => <button key={action} className="button" disabled={busy !== null} onClick={() => void lifecycle(action, run)}>{busy === action ? `${label}…` : label}</button>)}{validation.map((item, i) => <p key={i} role="status">{item}</p>)}{notice && <p role="status">{notice}</p>}</section>
    <section className="card"><h2>Invite a participant</h2><form onSubmit={invite}><label>Name<input name="name" required /></label><label>Email<input name="email" type="email" required /></label><button className="button" disabled={busy !== null}>{busy === 'invite' ? 'Sending…' : 'Create invite'}</button></form>{inviteUrl && <div><p>Invitation link (shown once): <a href={inviteUrl}>{inviteUrl}</a></p><button type="button" onClick={() => void copyInvite()}>Copy link</button> <a className="button" target="_blank" rel="noreferrer" href={`https://wa.me/?text=${encodeURIComponent(inviteUrl)}`}>Share on WhatsApp</a>{clipboard && <span role="status">{clipboard}</span>}</div>}</section>
    <section><h2>Participants</h2><p>Invited {summary?.invited ?? 0} · Registered {summary?.registered ?? 0} · Incomplete {summary?.incomplete ?? 0} · Withdrawn {summary?.withdrawn ?? 0}</p><table><thead><tr><th>Name</th><th>Email</th><th>Status</th></tr></thead><tbody>{participants.map(p => <tr key={p.id}><td>{p.name}</td><td>{p.email}</td><td>{p.status}</td></tr>)}</tbody></table></section>
    <section className="card"><h2>Restrictions</h2><form onSubmit={addRestriction}><label>Participant one<select name="a" required defaultValue=""><option value="" disabled>Choose participant</option>{participants.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label><label>Participant two<select name="b" required defaultValue=""><option value="" disabled>Choose participant</option>{participants.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label><label><input type="checkbox" name="mutual" /> Mutual</label><button className="button" disabled={busy !== null}>{busy === 'restriction' ? 'Adding…' : 'Add restriction'}</button></form><ul>{restrictions.map((r, i) => <li key={i}>{participantName(participants, r.a)} ↔ {participantName(participants, r.b)}{r.mutual ? ' (mutual)' : ''}</li>)}</ul></section>
    {recovery && <section className="card"><h2>Recovery proposal</h2><p>Changed: {recovery.changed ?? 0} · Flagged: {recovery.flagged ?? 0} · Withdrawn: {recovery.withdrawn ?? 0} · Remaining: {recovery.remaining ?? 0}</p><button className="button" disabled={busy !== null} onClick={() => void recoveryAction(true)}>{busy === 'approve' ? 'Approving…' : 'Approve'}</button> <button disabled={busy !== null} onClick={() => void recoveryAction(false)}>{busy === 'reject' ? 'Rejecting…' : 'Reject'}</button></section>}
    <section><h2>Audit log</h2><ul>{audit.map((item, i) => <li key={`${item.timestamp}-${i}`}>{item.timestamp} · {item.action} · {item.actor || 'system'}</li>)}</ul></section>
  </> : <p>Loading event…</p>}{error && <ErrorText text={error} />}</>
}
function participantName(participants: ParticipantResponse[], id: string) { return participants.find(p => p.id === id)?.name || 'Participant' }
function Join() { const [params] = useSearchParams(); const navigate = useNavigate(); useEffect(() => { const token = params.get('token'); if (token) { sessionStorage.setItem('inviteToken', token); navigate('/me', { replace: true }) } else if (sessionStorage.getItem('inviteToken')) navigate('/me', { replace: true }) }, [params, navigate]); return <p>Checking your invitation…</p> }
function ParticipantHome() { return <><p className="eyebrow">Your exchange</p><h1>Welcome, Santa.</h1><p className="lead">Your participant home will appear here.</p></> }
function App() { return <BrowserRouter><Layout><Routes><Route path="/" element={<Landing />} /><Route path="/organizer" element={<Organizer />} /><Route path="/organizer/events/:id" element={<EventPage />} /><Route path="/join" element={<Join />} /><Route path="/me" element={<ParticipantHome />} /><Route path="*" element={<><h1>Page not found</h1><Link to="/">Back home</Link></>} /></Routes></Layout></BrowserRouter> }
export default App
