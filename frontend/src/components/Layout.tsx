import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
export function Layout({ children }: { children: ReactNode }) { return <div className="app-shell"><header className="site-header"><Link className="brand" to="/"><span className="brand-mark">S</span>Secret Santa, Sorted</Link><Link className="header-link" to="/organizer">For organizers ↗</Link></header><main className="content">{children}</main><footer className="site-footer">Made for bringing people together.</footer></div> }
