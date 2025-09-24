@echo off
echo 🧹 Clearing WhatsApp session data...
if exist "auth_info_baileys" (
    rmdir /s /q "auth_info_baileys"
    echo ✅ Session data cleared successfully!
) else (
    echo ℹ️ No session data found to clear.
)
echo 🚀 Starting fresh WhatsApp bot...
echo.
npm start