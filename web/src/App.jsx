import { useEffect, useState } from 'react';
import Layout from './components/Layout.jsx';
import Login from './components/Login.jsx';
import { onUnauthorized } from './lib/api.js';
import { clearSession, readSession, saveSession } from './lib/session.js';
import Dashboard from './pages/Dashboard.jsx';
import Gate from './pages/Gate.jsx';
import Settings from './pages/Settings.jsx';
import Staff from './pages/Staff.jsx';

const PAGES = [
  { id: 'dashboard', label: 'Dashboard', subtitle: 'How the site is doing today', icon: 'dashboard', owner: true, Page: Dashboard },
  { id: 'gate', label: 'Gate', subtitle: 'Check cars in and out', icon: 'gate', owner: false, Page: Gate },
  { id: 'settings', label: 'Settings', subtitle: 'Tariff and number of spaces', icon: 'settings', owner: true, Page: Settings },
  { id: 'staff', label: 'Staff', subtitle: 'Caretaker accounts', icon: 'staff', owner: true, Page: Staff },
];

function pagesFor(user) {
  return PAGES.filter((p) => !p.owner || user?.role === 'owner');
}

export default function App() {
  const [session, setSession] = useState(readSession);
  const [page, setPage] = useState(() => pagesFor(session?.user)[0]?.id ?? 'gate');

  useEffect(() => {
    onUnauthorized(() => {
      clearSession();
      setSession(null);
    });
  }, []);

  function login(next) {
    saveSession(next);
    setSession(next);
    setPage(pagesFor(next.user)[0].id);
  }

  function logout() {
    clearSession();
    setSession(null);
  }

  if (!session) return <Login onLogin={login} />;

  const pages = pagesFor(session.user);
  const current = pages.find((p) => p.id === page) ?? pages[0];
  const { Page } = current;

  return (
    <Layout pages={pages} page={current.id} onNavigate={setPage} user={session.user} onLogout={logout}>
      <Page key={current.id} user={session.user} />
    </Layout>
  );
}
