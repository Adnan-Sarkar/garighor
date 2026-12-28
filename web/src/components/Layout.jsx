import Icon from './Icon.jsx';
import { initials } from '../lib/format.js';

export default function Layout({ pages, page, onNavigate, user, onLogout, children }) {
  const current = pages.find((p) => p.id === page);
  const today = new Date().toLocaleDateString('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">G</span>
          <span>GariGhorr</span>
        </div>
        <nav aria-label="Main">
          {pages.map((p) => (
            <button
              key={p.id}
              type="button"
              className={p.id === page ? 'nav-item active' : 'nav-item'}
              aria-current={p.id === page ? 'page' : undefined}
              onClick={() => onNavigate(p.id)}
            >
              <Icon name={p.icon} />
              <span>{p.label}</span>
            </button>
          ))}
        </nav>
        <div className="user-card">
          <span className="avatar">{initials(user.username)}</span>
          <div>
            <strong>{user.username}</strong>
            <span className="muted">{user.role === 'owner' ? 'Owner' : 'Caretaker'}</span>
          </div>
          <button type="button" className="icon-button" onClick={onLogout} aria-label="Sign out" title="Sign out">
            <Icon name="logout" />
          </button>
        </div>
      </aside>
      <div className="content">
        <header className="topbar">
          <div>
            <h1>{current.label}</h1>
            <p className="muted">{current.subtitle}</p>
          </div>
          <p className="today">{today}</p>
        </header>
        <main className="page">{children}</main>
      </div>
    </div>
  );
}
