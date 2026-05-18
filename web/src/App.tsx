import { NavLink, Navigate, Route, Routes } from "react-router-dom"
import { Map, MessageSquare, Settings, Users } from "lucide-react"
import { I18nProvider, useI18n } from "./i18n"
import { LanguageSwitcher } from "./components/LanguageSwitcher"
import ChatPage from "./pages/ChatPage"
import SessionsPage from "./pages/SessionsPage"
import TravelPage from "./pages/TravelPage"
import ConfigPage from "./pages/ConfigPage"

function Nav() {
  const { t } = useI18n()
  const NAV = [
    { path: "/chat", label: t.nav.chat, icon: MessageSquare },
    { path: "/sessions", label: t.nav.sessions, icon: Users },
    { path: "/travel", label: t.nav.travel, icon: Map },
    { path: "/config", label: t.nav.config, icon: Settings },
  ]
  return (
    <header className="border-b border-white/10 bg-slate-900/80 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3">
        <div className="font-semibold tracking-wide">Hermes Demo</div>
        <nav className="ml-auto flex gap-2">
          {NAV.map(({ path, label, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-full px-3 py-1.5 text-sm transition ${isActive ? "bg-cyan-500 text-slate-950" : "bg-white/5 text-slate-300 hover:bg-white/10"}`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
          <LanguageSwitcher />
        </nav>
      </div>
    </header>
  )
}

export default function App() {
  return (
    <I18nProvider>
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <Nav />
        <main className="mx-auto max-w-6xl px-4 py-6">
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/sessions" element={<SessionsPage />} />
            <Route path="/travel" element={<TravelPage />} />
            <Route path="/config" element={<ConfigPage />} />
            <Route path="*" element={<Navigate to="/chat" replace />} />
          </Routes>
        </main>
      </div>
    </I18nProvider>
  )
}