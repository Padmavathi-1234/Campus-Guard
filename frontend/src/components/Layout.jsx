import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'

export default function Layout({
  roleLabel,
  navItems = [],
  activeTab,
  onTabChange,
  children,
}) {
  const auth = useAuth()
  const navigate = useNavigate()
  const [moreOpen, setMoreOpen] = useState(false)

  const primaryMobileItems = navItems.slice(0, 3)
  const overflowMobileItems = navItems.slice(3)
  const hasOverflow = navItems.length > 4

  function handleLogout() {
    auth.logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="min-h-screen bg-void text-text pb-20 lg:pb-0">
      <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-line bg-surface px-4 lg:px-6">
        <div className="flex items-center gap-2.5">
          <span
            aria-hidden="true"
            className="inline-block h-4 w-4 shrink-0"
            style={{ backgroundColor: '#FDE047' }}
          />
          <span className="text-lg font-bold tracking-tight text-text">
            CAMPUSGUARD
          </span>
        </div>

        <div className="flex items-center gap-3">
          <span className="text-sm font-medium text-text-muted">{roleLabel}</span>
          {auth.isAuthenticated ? (
            <button
              type="button"
              onClick={handleLogout}
              className="btn btn--secondary text-sm"
            >
              Log out
            </button>
          ) : (
            <Link to="/login" className="btn btn--secondary text-sm">
              Sign in
            </Link>
          )}
        </div>
      </header>

      <div className="mx-auto flex max-w-[1100px] gap-6 px-4 py-6 lg:px-6">
        {navItems.length > 0 && (
          <aside className="hidden w-[220px] shrink-0 lg:block" aria-label="Section navigation">
            <nav className="space-y-1">
              {navItems.map((item) => {
                const isActive = item.id === activeTab
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => onTabChange(item.id)}
                    aria-current={isActive ? 'page' : undefined}
                    className={`flex w-full items-center gap-2 rounded-r-md px-3 py-2.5 text-left text-sm transition-colors ${
                      isActive
                        ? 'border-l-[3px] border-shout bg-surface font-bold text-text'
                        : 'border-l-[3px] border-transparent text-text-muted hover:bg-surface hover:text-text'
                    }`}
                  >
                    <span>{item.label}</span>
                  </button>
                )
              })}
            </nav>
          </aside>
        )}

        <main className="min-w-0 flex-1 space-y-6">{children}</main>
      </div>

      {navItems.length > 0 && (
        <nav
          className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-surface lg:hidden"
          aria-label="Mobile navigation"
        >
          {moreOpen && hasOverflow && (
            <div className="border-b border-line bg-surface-raised px-4 py-2 space-y-1">
              {overflowMobileItems.map((item) => {
                const isActive = item.id === activeTab
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      onTabChange(item.id)
                      setMoreOpen(false)
                    }}
                    className={`block w-full rounded-md px-3 py-2 text-left text-sm ${
                      isActive ? 'font-bold text-shout' : 'text-text'
                    }`}
                  >
                    {item.label}
                  </button>
                )
              })}
            </div>
          )}

          <div className="grid grid-flow-col auto-cols-fr">
            {(hasOverflow ? primaryMobileItems : navItems).map((item) => {
              const isActive = item.id === activeTab
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    onTabChange(item.id)
                    setMoreOpen(false)
                  }}
                  aria-current={isActive ? 'page' : undefined}
                  className={`flex min-h-[56px] flex-col items-center justify-center px-2 py-2 text-xs ${
                    isActive ? 'font-bold text-shout' : 'text-text-muted'
                  }`}
                >
                  <span>{item.label}</span>
                </button>
              )
            })}
            {hasOverflow && (
              <button
                type="button"
                aria-expanded={moreOpen}
                onClick={() => setMoreOpen((prev) => !prev)}
                className="flex min-h-[56px] flex-col items-center justify-center px-2 py-2 text-xs text-text-muted"
              >
                <span>More</span>
              </button>
            )}
          </div>
        </nav>
      )}
    </div>
  )
}

