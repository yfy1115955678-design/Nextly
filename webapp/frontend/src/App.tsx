import { useEffect } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import AppShell from './components/AppShell'
import BackupsPage from './pages/BackupsPage'
import ConceptPage from './pages/ConceptPage'
import ProductVersionEditorPage from './pages/ProductVersionEditorPage'
import ProjectProductPage from './pages/ProjectProductPage'
import ProjectsPage from './pages/ProjectsPage'
import VariantPage from './pages/VariantPage'

const LEGACY_DEMO_STORAGE_KEY = 'nextly-demo-project-state-v1'

export default function App() {
  useEffect(() => {
    try {
      window.localStorage.removeItem(LEGACY_DEMO_STORAGE_KEY)
    } catch {
      // The demo key is nonessential; a restricted storage context must not block the workspace.
    }
  }, [])

  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<Navigate to="/projects" replace />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="projects/:projectId/product-definition" element={<ProjectProductPage />} />
        <Route path="concepts/:conceptId" element={<ConceptPage />} />
        <Route path="variants/:variantId" element={<VariantPage />} />
        <Route path="versions/:versionId" element={<ProductVersionEditorPage />} />
        <Route path="settings/backups" element={<BackupsPage />} />
        <Route path="*" element={<Navigate to="/projects" replace />} />
      </Route>
    </Routes>
  )
}
