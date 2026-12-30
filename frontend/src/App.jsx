import { Navigate, Route, Routes } from 'react-router'
import { RequireAuth } from './auth.jsx'
import Login from './pages/Login.jsx'
import Projects from './pages/Projects.jsx'
import ProjectTasks from './pages/ProjectTasks.jsx'
import Register from './pages/Register.jsx'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<RequireAuth />}>
        <Route path="/projects" element={<Projects />} />
        <Route path="/projects/:projectId" element={<ProjectTasks />} />
      </Route>
      <Route path="*" element={<Navigate to="/projects" replace />} />
    </Routes>
  )
}
