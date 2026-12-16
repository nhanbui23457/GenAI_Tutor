Set WshShell = CreateObject("WScript.Shell")

' Chạy ngầm Backend (tự reload cả code .py lẫn file .env)
WshShell.Run "cmd /c cd /d ""C:\Users\sunfl\Downloads\THDA 2\GenAI_Tutor\backend"" && ""C:\Users\sunfl\Downloads\THDA 2\.venv\Scripts\uvicorn.exe"" app.main:app --reload --reload-include .env", 0, False

' Chạy ngầm Frontend
WshShell.Run "cmd /c cd /d ""C:\Users\sunfl\Downloads\THDA 2\GenAI_Tutor\frontend"" && npm run dev", 0, False
