import { BrowserRouter, Link, Navigate, Routes, Route } from 'react-router-dom'
import MainLayout from './components/layout/MainLayout'
import AuthProvider from './auth/AuthProvider'
import RequireAuth from './auth/RequireAuth'
import RequireAdmin from './auth/RequireAdmin'

import Home from './pages/Home'
import LessonList from './pages/LessonList'
import CurriculumLesson from './pages/CurriculumLesson'
import WorkbookPractice from './pages/WorkbookPractice'
import LessonKnowledge from './pages/LessonKnowledge'
import LessonExercise from './pages/LessonExercise'
import QuestionManager from './pages/QuestionManager'
import ExerciseResult from './pages/ExerciseResult'
import LessonManager from './pages/LessonManager'
import LearningProgress from './pages/LearningProgress'
import Profile from './pages/Profile'
import Login from './pages/Login'
import Register from './pages/Register'
import AITutor from './pages/AITutor'
import StudentManager from './pages/StudentManager'
import AdminDashboard from './pages/AdminDashboard'
import ExerciseList from './pages/ExerciseList'

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
      <Routes>
        {/* Các trang sử dụng giao diện chung */}
        <Route element={<MainLayout />}>
          {/* Trang chủ */}
          <Route path="/" element={<Home />} />

          {/* Dashboard Giáo viên/Admin */}
          <Route
            path="/admin"
            element={<RequireAdmin><AdminDashboard /></RequireAdmin>}
          />

          {/* Danh sách chủ đề theo lớp */}
          <Route
            path="/lessons/:grade"
            element={<LessonList />}
          />
          <Route path="/lessons/:grade/:series/:lessonCode" element={<RequireAuth><CurriculumLesson /></RequireAuth>} />
          <Route path="/lessons/:grade/:series/:lessonCode/workbook" element={<RequireAuth><WorkbookPractice /></RequireAuth>} />
          {/* Unknown lesson URLs return to the grade picker, including obsolete nested links. */}
          <Route path="/lessons/*" element={<Navigate to="/" replace />} />
          <Route path="/about" element={<main className="mx-auto max-w-3xl space-y-4 px-5 py-8">
            <h1 className="text-3xl font-black">Giới thiệu AI Tutor</h1>
            <p>Ứng dụng học Tin học tiểu học: đọc SGK, làm bài VBT, lưu kết quả và hỏi gia sư theo lớp, bộ sách và bài học.</p>
            <p>Hỗ trợ lớp 3 Cánh Diều, Chân trời sáng tạo, Kết nối tri thức; lớp 4–5 Cánh Diều. Câu tự luận và thực hành được lưu để đối chiếu, chưa tự chấm.</p>
            <p>Phản hồi được ghi “thử nghiệm” hoặc “giả lập” là dữ liệu thử chức năng, chưa phải câu trả lời AI thật.</p>
            <Link to="/" className="inline-block font-bold text-[#2465DE]">Chọn bài học →</Link>
          </main>} />

          {/* Nội dung bài học */}
          <Route
            path="/lessons/computer-parts"
            element={<RequireAuth><LessonKnowledge /></RequireAuth>}
          />

          {/* Bài tập */}
          <Route
            path="/lessons/computer-parts/exercises"
            element={<RequireAuth><ExerciseList /></RequireAuth>}
          />

          <Route
            path="/lessons/computer-parts/exercises/:exerciseId"
            element={<RequireAuth><LessonExercise /></RequireAuth>}
          />

          <Route
            path="/lessons/computer-parts/exercises/:exerciseId/result"
            element={<RequireAuth><ExerciseResult /></RequireAuth>}
          />

          {/* Kết quả bài tập */}
          <Route
            path="/lessons/computer-parts/result"
            element={<RequireAuth><ExerciseResult /></RequireAuth>}
          />

          {/* Tiến độ học tập */}
          <Route
            path="/progress"
            element={<RequireAuth><LearningProgress /></RequireAuth>}
          />

          {/* Hồ sơ cá nhân */}
          <Route
            path="/profile"
            element={<RequireAuth><Profile /></RequireAuth>}
          />

          {/* Gia sư AI */}
          <Route
            path="/ai-tutor"
            element={<RequireAuth><AITutor /></RequireAuth>}
          />

          {/* Ba trang quản lý hiện có */}
          <Route
            path="/students"
            element={<RequireAdmin><StudentManager /></RequireAdmin>}
          />

          <Route
            path="/admin/questions"
            element={<RequireAdmin><QuestionManager /></RequireAdmin>}
          />

          <Route
            path="/admin/lessons"
            element={<RequireAdmin><LessonManager /></RequireAdmin>}
          />
          <Route path="*" element={<main className="p-8 text-center"><h1 className="text-2xl font-bold">Không tìm thấy trang</h1><Link to="/" className="mt-4 inline-block text-[#2465DE]">Về trang chủ</Link></main>} />
        </Route>

        {/* Đăng nhập và đăng ký */}
        <Route
          path="/login"
          element={<Login />}
        />

        <Route
          path="/register"
          element={<Register />}
        />
      </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
