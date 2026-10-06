import { Outlet } from 'react-router-dom'

function MainLayout() {
  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b bg-white">
        <div className="mx-auto max-w-7xl px-6 py-4">
          <span className="text-lg font-semibold text-gray-900">
            GenAI Tutor
          </span>
        </div>
      </header>

      <main>
        <Outlet />
      </main>
    </div>
  )
}

export default MainLayout