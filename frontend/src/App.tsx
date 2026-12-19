import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { BrowserRouter, Link, Route, Routes, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { Layout } from './components/Layout'
import { StatusBadge } from './components/StatusBadge'
import * as api from './api/organizer'
import * as participantApi from './api/participant'
import { ApiError } from './api/client'
import type { AuditResponse, EventResponse, ParticipantResponse, RestrictionResponse, SummaryResponse, ProfileResponse, CandidateResponse } from './api/types'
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
function ErrorText({ text }: { text: string }) { return <div className="alert error" role="alert">{text}</div> }
function formatDate(value: string, dateOnly = false) { return new Intl.DateTimeFormat('en-US', dateOnly ? { day: '2-digit', month: 'short', year: 'numeric' } : { day: '2-digit', month: 'short', hour: 'numeric', minute: '2-digit' }).format(new Date(value)) }
function formatBudget(value: number | string) { return `INR ${new Intl.NumberFormat('en-IN').format(Number(value))}` }
function humanizeAction(action: string) { return action.toLowerCase().split('_').map(part => part.charAt(0).toUpperCase() + part.slice(1)).join(' ') }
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

  return <><p className="eyebrow">Event workspace</p>{event ? <><h1>{event.name}</h1><p>Budget: {formatBudget(event.budget)} · Registration deadline: {formatDate(event.registration_deadline)} · Dispatch deadline: {formatDate(event.dispatch_deadline)} · Exchange: {formatDate(event.exchange_date, true)}</p><StatusBadge status={event.state} />
    <section><h2>Event lifecycle</h2><div className="button-group">{actions.map(({ label, action, run }) => <button key={action} className={`button${action === 'cancel' ? ' danger' : ''}`} disabled={busy !== null} onClick={() => void lifecycle(action, run)}>{busy === action ? `${label}…` : label}</button>)}</div>{validation.map((item, i) => <p key={i} role="status">{item}</p>)}{notice && <p role="status">{notice}</p>}</section>
    <section className="card"><h2>Invite a participant</h2><form onSubmit={invite}><label>Name<input name="name" required /></label><label>Email<input name="email" type="email" required /></label><button className="button" disabled={busy !== null}>{busy === 'invite' ? 'Sending…' : 'Create invite'}</button></form>{inviteUrl && <div><p>Invitation link (shown once): <a href={inviteUrl}>{inviteUrl}</a></p><button type="button" onClick={() => void copyInvite()}>Copy link</button> <a className="button" target="_blank" rel="noreferrer" href={`https://wa.me/?text=${encodeURIComponent(inviteUrl)}`}>Share on WhatsApp</a>{clipboard && <span role="status">{clipboard}</span>}</div>}</section>
    <section><h2>Participants</h2><p>Invited {summary?.invited ?? 0} · Registered {summary?.registered ?? 0} · Incomplete {summary?.incomplete ?? 0} · Withdrawn {summary?.withdrawn ?? 0}</p><table><thead><tr><th>Name</th><th>Email</th><th>Status</th></tr></thead><tbody>{participants.map(p => <tr key={p.id}><td>{p.name}</td><td>{p.email}</td><td>{p.status}</td></tr>)}</tbody></table></section>
    <section className="card"><h2>Restrictions</h2><form className="restriction-form" onSubmit={addRestriction}><label>Participant one<select name="a" required defaultValue=""><option value="" disabled>Choose participant</option>{participants.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label><label>Participant two<select name="b" required defaultValue=""><option value="" disabled>Choose participant</option>{participants.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label><label className="inline-checkbox"><input type="checkbox" name="mutual" /> Mutual</label><button className="button" disabled={busy !== null}>{busy === 'restriction' ? 'Adding…' : 'Add restriction'}</button></form><ul>{restrictions.map((r, i) => <li key={i}>{participantName(participants, r.a)} ↔ {participantName(participants, r.b)}{r.mutual ? ' (mutual)' : ''}</li>)}</ul></section>
    {recovery && <section className="card"><h2>Recovery proposal</h2><p>Changed: {recovery.changed ?? 0} · Flagged: {recovery.flagged ?? 0} · Withdrawn: {recovery.withdrawn ?? 0} · Remaining: {recovery.remaining ?? 0}</p><button className="button" disabled={busy !== null} onClick={() => void recoveryAction(true)}>{busy === 'approve' ? 'Approving…' : 'Approve'}</button> <button disabled={busy !== null} onClick={() => void recoveryAction(false)}>{busy === 'reject' ? 'Rejecting…' : 'Reject'}</button></section>}
    <section><h2>Audit log</h2><table><thead><tr><th>Time</th><th>Action</th><th>Actor</th></tr></thead><tbody>{audit.map((item, i) => <tr key={`${item.timestamp}-${i}`}><td>{formatDate(item.timestamp)}</td><td>{humanizeAction(item.action)}</td><td>{item.actor || 'system'}</td></tr>)}</tbody></table></section>
  </> : <p>Loading event…</p>}{error && <ErrorText text={error} />}</>
}
function participantName(participants: ParticipantResponse[], id: string) { return participants.find(p => p.id === id)?.name || 'Participant' }
function Join() { const [params] = useSearchParams(); const navigate = useNavigate(); useEffect(() => { const token = params.get('token'); if (token) { sessionStorage.setItem('inviteToken', token); navigate('/me', { replace: true }) } else if (sessionStorage.getItem('inviteToken')) navigate('/me', { replace: true }) }, [params, navigate]); return <p>Checking your invitation…</p> }
type LooseRecord = Record<string, unknown>
function asRecord(value: unknown): LooseRecord { return value && typeof value === 'object' ? value as LooseRecord : {} }
function textValue(value: unknown) { return typeof value === 'string' || typeof value === 'number' ? String(value) : '' }
function ParticipantHome() {
  const [profile, setProfile] = useState<ProfileResponse | null>(null)
  const [assignment, setAssignment] = useState<LooseRecord | null>(null)
  const [incoming, setIncoming] = useState<LooseRecord | null>(null)
  const [candidates, setCandidates] = useState<CandidateResponse[]>([])
  const [selected, setSelected] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [revealed, setRevealed] = useState(false)
  const [notice, setNotice] = useState('')
  const state = (profile?.event_state || '').toLowerCase()
  const status = (profile?.status || '').toLowerCase()
  const canRegister = ['open', 'registration_open'].includes(state) && !['withdrawn', 'cancelled'].includes(status)
  const reload = useCallback(async () => {
    setError('')
    try {
      const p = await participantApi.getProfile()
      setProfile(p)
      const s = (p.event_state || '').toLowerCase()
      if (['revealed', 'reveal'].includes(s)) {
        const [a, i] = await Promise.all([participantApi.getAssignment().catch(() => null), participantApi.getIncomingStatus().catch(() => null)])
        setAssignment(asRecord(a)); setIncoming(asRecord(i))
      }
      if (['open', 'registration_open'].includes(s)) setCandidates(await participantApi.getCandidates())
    } catch (e) { setError(message(e)) } finally { setLoading(false) }
  }, [])
  useEffect(() => { void reload() }, [reload])
  async function act(name: string, run: () => Promise<unknown>, done?: (result: unknown) => void) {
    setBusy(name); setError(''); setNotice('')
    try { const result = await run(); done?.(result); setNotice('Saved.'); await reload() }
    catch (e) { setError(message(e)) } finally { setBusy('') }
  }
  async function saveRegistration(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); const data = new FormData(e.currentTarget)
    const body = Object.fromEntries(['full_name','phone','google_maps_link','address','building','flat','floor','delivery_instructions','wishlist'].map(key => [key, String(data.get(key) || '')]))
    await act('registration', () => status === 'registered' ? participantApi.updateRegistration(body) : participantApi.registerParticipant(body))
  }
  async function addRestriction() { if (selected) await act('restriction', () => participantApi.addParticipantRestriction(selected), () => setSelected('')) }
  async function withdraw() { if (window.confirm('Withdraw from this Secret Santa event? Your participation will end.')) await act('withdraw', () => participantApi.withdrawParticipant()) }
  async function saveGift(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); const data = new FormData(e.currentTarget); const giftStatus = String(data.get('status'))
    await act('gift', () => participantApi.updateGiftStatus({ status: giftStatus, courier_name: String(data.get('courier_name') || ''), tracking_number: String(data.get('tracking_number') || ''), tracking_url: String(data.get('tracking_url') || ''), expected_delivery: String(data.get('expected_delivery') || '') }))
  }
  if (loading) return <p role="status">Loading your exchange…</p>
  if (!profile) return <><h1>Your exchange</h1><ErrorText text={error || 'Your invitation could not be loaded.'} /><button className="button" disabled={busy !== ''} onClick={() => { setLoading(true); void reload() }}>Try again</button></>
  const recipient = textValue(assignment?.recipient_name ?? assignment?.full_name ?? assignment?.name)
  const wishlist = textValue(assignment?.wishlist)
  const address = ['address','building','flat','floor','delivery_instructions'].map(k => textValue(assignment?.[k])).filter(Boolean).join(', ')
  return <><p className="eyebrow">Your exchange</p><h1>{profile.event_name}</h1>
    <section className="card"><p><strong>Budget</strong> · {formatBudget(profile.budget)}</p><p><strong>Registration closes</strong> · {formatDate(profile.registration_deadline)}</p><p><strong>Dispatch by</strong> · {formatDate(profile.dispatch_deadline)}</p><p><strong>Your status</strong> · <StatusBadge status={profile.status} /></p>
      {state === 'created' && <p>Registration has not opened yet. Your event details will appear here.</p>}
      {canRegister && <><h2>Your details</h2><form onSubmit={saveRegistration}><label>Full name<input name="full_name" required defaultValue={profile.full_name} /></label><label>Phone<input name="phone" type="tel" required /></label><label>Google Maps link<input name="google_maps_link" type="url" required /></label><label>Address<textarea name="address" required /></label><label>Building<input name="building" /></label><label>Flat<input name="flat" /></label><label>Floor<input name="floor" /></label><label>Delivery instructions<textarea name="delivery_instructions" /></label><label>Wishlist (optional)<textarea name="wishlist" /></label><button className="button" disabled={busy !== ''}>{busy === 'registration' ? 'Saving…' : 'Save registration'}</button></form>
        <h2>People to avoid</h2><p>Choose someone you should not be assigned to.</p><select aria-label="Choose a person to avoid" value={selected} onChange={e => setSelected(e.target.value)}><option value="">Choose a participant</option>{candidates.map(c => <option key={c.participant_id} value={c.participant_id}>{c.full_name}</option>)}</select> <button className="button" disabled={!selected || busy !== ''} onClick={() => void addRestriction()}>{busy === 'restriction' ? 'Saving…' : 'Add restriction'}</button>
      </>}
      {!['created','open','registration_open'].includes(state) && <p>{state === 'closed' || state === 'validated' || state === 'drawn' ? 'Registration is closed. The draw is being prepared.' : state === 'cancelled' ? 'This event has been cancelled.' : 'Your event is underway.'}</p>}
      {!['withdrawn','cancelled','canceled'].includes(status) && <button disabled={busy !== ''} onClick={() => void withdraw()}>{busy === 'withdraw' ? 'Withdrawing…' : 'Withdraw'}</button>}
    </section>
    {state === 'revealed' && <><section className={`card reveal-card${revealed ? ' revealed' : ''}`}><h2>Your Secret Santa recipient</h2>{!revealed ? <button className="button" onClick={() => setRevealed(true)}>Open your reveal</button> : recipient ? <><p className="lead">You’re giving a gift to <strong>{recipient}</strong>.</p><p><strong>Wishlist:</strong> {wishlist || 'No wishlist shared.'}</p><p><strong>Delivery address:</strong> {address || 'No delivery address provided.'}</p><p><strong>Budget:</strong> {formatBudget(profile.budget)}</p><p><strong>Dispatch deadline:</strong> {formatDate(profile.dispatch_deadline)}</p></> : <p>The assignment details are not available yet.</p>}</section>
      <section className="card"><h2>Gift tracker</h2><form onSubmit={saveGift}><label>Status<select name="status" defaultValue="purchased"><option value="purchased">Purchased</option><option value="packed">Packed</option><option value="dispatched">Dispatched</option></select></label><label>Courier name<input name="courier_name" /></label><label>Tracking number<input name="tracking_number" /></label><label>Tracking URL<input name="tracking_url" type="url" /></label><label>Expected delivery<input name="expected_delivery" type="date" /></label><button className="button" disabled={busy !== ''}>{busy === 'gift' ? 'Updating…' : 'Update gift'}</button></form></section>
      <section><h2>Your incoming gift</h2><p>Status: {textValue(incoming?.status) || 'Waiting for an update'}</p>{incoming?.received !== true && textValue(incoming?.status).toLowerCase() !== 'received' && <button className="button" disabled={busy !== ''} onClick={() => void act('received', () => participantApi.confirmReceived())}>{busy === 'received' ? 'Confirming…' : 'I received it'}</button>}</section></>}
    {notice && <p role="status">{notice}</p>}{error && <ErrorText text={error} />}
  </>
}
function App() { return <BrowserRouter><Layout><Routes><Route path="/" element={<Landing />} /><Route path="/organizer" element={<Organizer />} /><Route path="/organizer/events/:id" element={<EventPage />} /><Route path="/join" element={<Join />} /><Route path="/me" element={<ParticipantHome />} /><Route path="*" element={<><h1>Page not found</h1><Link to="/">Back home</Link></>} /></Routes></Layout></BrowserRouter> }
export default App
