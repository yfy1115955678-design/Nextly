import type { ReactNode } from 'react'
import Symbol from './Symbol'

export type BadgeTone = 'success' | 'warning' | 'danger' | 'neutral' | 'info'

export function StatusBadge({ tone = 'neutral', children }: { tone?: BadgeTone; children: ReactNode }) {
  return <span className={`status-badge ${tone}`}>{children}</span>
}

export function PageHeader({
  step,
  title,
  description,
  actions,
}: {
  step: string
  title: string
  description?: string
  actions?: ReactNode
}) {
  return (
    <header className="page-header">
      <div>
        <span className="page-step">{step}</span>
        <h1>{title}</h1>
        {description ? <p>{description}</p> : null}
      </div>
      {actions ? <div className="page-actions">{actions}</div> : null}
    </header>
  )
}

export function SectionTitle({ title, meta }: { title: string; meta?: ReactNode }) {
  return <div className="section-title"><h2>{title}</h2>{meta}</div>
}

export function ArrowButton({ children, onClick, className = '' }: { children: ReactNode; onClick: () => void; className?: string }) {
  return <button className={`text-arrow-button ${className}`} onClick={onClick}>{children}<Symbol name="arrow" /></button>
}
