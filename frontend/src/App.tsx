import { BrowserRouter, Navigate, Routes, Route } from 'react-router-dom'
import MainLayout from './components/layout/MainLayout'
import AdminLayout from './components/layout/AdminLayout'
import AuthProvider from './auth/AuthProvider'
import RequireAuth from './auth/RequireAuth'
import RequireAdmin from './auth/RequireAdmin'

import Home from './pages/Home'
import About from './pages/About'
import NotFound from './pages/NotFound'
import LessonList from './pages/LessonList'
import TopicLessons from './pages/TopicLessons'
import LessonKnowledge from './pages/LessonKnowledge'
import ExerciseList from './pages/ExerciseList'
import LessonExercise from './pages/LessonExercise'
import ExerciseResult from './pages/ExerciseResult'
import WorkbookPractice from './pages/WorkbookPractice'
import LegacyLessonRedirect from './pages/LegacyLessonRedirect'
import LearningProgress from './pages/LearningProgress'
import Review from './pages/Review'
import Profile from './pages/Profile'
import FreeChat from './pages/FreeChat'
import AdminDashboard from './pages/AdminDashboard'
import GradeManager from './pages/GradeManager'
import LessonManager from './pages/LessonManager'
import QuestionManager from './pages/QuestionManager'
import StudentManager from './pages/StudentManager'
import Login from './pages/Login'
import Register from './pages/Register'

/*
 * Luồng học sinh:  /  →  /lessons/:grade  →  /learn/:lessonId
 *                  →  /learn/:lessonId/practice  →  …/practice/play  →  …/practice/result
 * Đường dẫn tập trung ở src/lib/routes.ts.
 */
function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<MainLayout />}>
            {/* Công khai */}
            <Route path="/" element={<Home />} />
            <Route path="/about" element={<About />} />
            <Route path="/lessons/:grade" element={<LessonList />} />
            <Route path="/lessons/:grade/:topicCode" element={<TopicLessons />} />

            {/* Học bài và luyện tập theo UUID bài học của Backend */}
            <Route path="/learn/:lessonId" element={<RequireAuth><LessonKnowledge /></RequireAuth>} />
            <Route path="/learn/:lessonId/practice" element={<RequireAuth><ExerciseList /></RequireAuth>} />
            <Route path="/learn/:lessonId/practice/play" element={<RequireAuth><LessonExercise /></RequireAuth>} />
            <Route path="/learn/:lessonId/practice/result" element={<RequireAuth><ExerciseResult /></RequireAuth>} />
            <Route path="/learn/:lessonId/workbook" element={<RequireAuth><WorkbookPractice /></RequireAuth>} />

            {/* Link cũ /lessons/computer-parts/... chuyển sang URL mới */}
            <Route path="/lessons/computer-parts/*" element={<LegacyLessonRedirect />} />
            <Route path="/lessons/computer-parts" element={<LegacyLessonRedirect />} />

            {/* Cá nhân */}
            <Route path="/progress" element={<RequireAuth><LearningProgress /></RequireAuth>} />
            <Route path="/review" element={<RequireAuth><Review /></RequireAuth>} />
            <Route path="/profile" element={<RequireAuth><Profile /></RequireAuth>} />
            <Route path="/ai-tutor" element={<RequireAuth><FreeChat /></RequireAuth>} />

            <Route path="/students" element={<Navigate to="/admin/students" replace />} />

            <Route path="*" element={<NotFound />} />
          </Route>

          {/* Quản trị: khung riêng (AdminLayout), không dùng giao diện học sinh */}
          <Route element={<AdminLayout />}>
            <Route path="/admin" element={<RequireAdmin><AdminDashboard /></RequireAdmin>} />
            <Route path="/admin/grades" element={<RequireAdmin><GradeManager /></RequireAdmin>} />
            <Route path="/admin/lessons" element={<RequireAdmin><LessonManager /></RequireAdmin>} />
            <Route path="/admin/questions" element={<RequireAdmin><QuestionManager /></RequireAdmin>} />
            <Route path="/admin/students" element={<RequireAdmin sampleData><StudentManager /></RequireAdmin>} />
          </Route>

          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
