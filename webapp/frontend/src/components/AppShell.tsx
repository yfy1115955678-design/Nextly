import { NavLink, Outlet, useLocation } from 'react-router-dom'
import Symbol, { type SymbolName } from './Symbol'

const navItems: Array<{ to: string; label: string; icon: SymbolName }> = [
  { to: '/projects', label: '项目库', icon: 'overview' },
  { to: '/settings/backups', label: '数据与备份', icon: 'history' },
]

function getPageLabel(pathname: string) {
  if (pathname === '/settings/backups') return '数据与备份'
  if (pathname.startsWith('/projects/')) return '产品定义'
  if (pathname.startsWith('/concepts/')) return '方案管理'
  if (pathname.startsWith('/variants/')) return '版本历史'
  if (pathname.startsWith('/versions/')) return '产品定义编辑'
  return '项目库'
}

export default function AppShell() {
  const location = useLocation()

  return (
    <div className="app-shell local-app-shell">
      <aside className="sidebar">
        <NavLink to="/projects" className="brand" aria-label="Nextly 项目库">
          <span className="brand-mark">N</span>
          <span><strong>Nextly</strong><small>产品开发工作台</small></span>
        </NavLink>

        <nav className="sidebar-nav" aria-label="工作空间导航">
          <span className="nav-group-label">工作空间</span>
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => 'side-link ' + (isActive ? 'active' : '')}
            >
              <Symbol name={item.icon} />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span>Nextly 3.0 · Local-first</span>
        </div>
      </aside>

      <div className="workspace">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Nextly</span><b>→</b><strong>{getPageLabel(location.pathname)}</strong>
          </div>
          <div className="topbar-actions">
            <span className="local-data-pill"><i />本地工作区</span>
          </div>
        </header>

        <main className="page-frame">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
