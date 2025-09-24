# LokSeva 2.0 - WhatsApp Bot (Baileys)

LokSeva is an AI-powered WhatsApp bot that helps Indian citizens discover and understand government schemes, policies, and initiatives using the Baileys library.

## Features

- 🤖 **WhatsApp Integration**: Direct messaging through WhatsApp using Baileys
- � **AI-Powered**: Uses Google's Gemini AI for intelligent responses
- 🏛️ **Government Focus**: Specialized in Indian government schemes and policies
- 📱 **QR Code Login**: Simple one-time setup with WhatsApp QR code
- 🔄 **Auto Reconnect**: Handles disconnections automatically
- 💾 **Session Management**: Remembers login between restarts

## Prerequisites

- **Node.js 16+** installed
- **Google Gemini API Key** (optional, fallback responses available)
- **WhatsApp** installed on your phone for QR code scanning

## Quick Setup

### 1. Install Dependencies
```bash
npm install
```

### 2. Environment Configuration (Optional)
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
**Note**: The bot works without the API key using fallback responses.

### 3. Start the Bot
```bash
# Start the WhatsApp bot
npm start

# Or for development (auto-restart)
npm run dev
```

### 4. Connect WhatsApp
1. A QR code will appear in your terminal
2. Open WhatsApp on your phone
3. Go to **Settings > Linked Devices > Link a Device**
4. Scan the QR code
5. The bot will connect and start responding!

## Usage

Once connected, the bot will respond to any message sent to the WhatsApp number:

**Example Questions:**
- "What are the benefits under PM Kisan scheme?"
- "How to apply for Ayushman Bharat?"
- "Tell me about scholarship schemes for students"
- "What housing schemes are available?"
- "Help with farmer benefits"

**Bot Response Format:**
```
🤖 LokSeva AI Assistant

[AI-generated response about government schemes]

💡 Ask me about government schemes, scholarships, benefits, and policies!
```

## Available Scripts

```bash
npm start         # Start the WhatsApp bot
npm run dev       # Start with auto-restart (development)
npm run bot       # Same as npm start
npm run bot-dev   # Same as npm run dev
npm run flask     # Start the web application
npm run web       # Same as npm run flask
```

## Project Structure

```
LokSeva-2.0/
├── whatsapp-bot.js          # Main WhatsApp bot using Baileys
├── gemini-chat.js           # Gemini AI integration
├── app.py                   # Flask web application
├── package.json             # Node.js dependencies
├── requirements.txt         # Python dependencies
├── auth_info_baileys/       # WhatsApp session data (auto-generated)
├── templates/               # Web app templates
├── static/                  # Web app assets
└── .env                     # Environment variables (optional)
```

## How It Works

1. **Startup**: Bot initializes and displays QR code
2. **Authentication**: User scans QR code with WhatsApp
3. **Session**: Bot saves login session for future use
4. **Message Handling**: Bot receives and processes messages
5. **AI Processing**: Messages are sent to Gemini AI (or fallback)
6. **Response**: Bot sends intelligent replies about government schemes

## Troubleshooting

### QR Code Issues
- **QR not showing**: Make sure your terminal supports QR display
- **QR expired**: Restart the bot to generate a new QR code
- **Can't scan**: Ensure phone camera is working and focused

### Connection Issues
- **Bot disconnected**: It will auto-reconnect, wait a moment
- **Frequent disconnects**: Check your internet connection
- **Login expired**: Delete `auth_info_baileys` folder and restart

### Message Issues
- **Bot not responding**: Check terminal for error messages
- **Slow responses**: Gemini API may be busy, responses will come
- **No Gemini key**: Bot uses fallback responses automatically

### General Issues
```bash
# Clean restart (lose session)
rm -rf auth_info_baileys
npm start

# Check if all dependencies are installed
npm install

# View detailed logs
npm run dev
```

## Features in Detail

### 🤖 **Smart Message Handling**
- Processes text messages, captions from images/videos
- Ignores status updates and own messages
- Handles multiple message types gracefully

### 🔄 **Robust Connection Management**
- Auto-reconnects on network issues
- Handles WhatsApp server disconnections
- Preserves session across restarts

### 💬 **Natural Conversation**
- Typing indicators for natural feel
- Contextual responses about government schemes
- Helpful fallback messages for errors

### 🛡️ **Error Handling**
- Graceful error recovery
- User-friendly error messages
- Detailed logging for debugging

## Production Deployment

### Environment Variables
```env
GEMINI_API_KEY=your_actual_api_key
NODE_ENV=production
```

### Process Management
```bash
# Using PM2 (recommended)
npm install -g pm2
pm2 start whatsapp-bot.js --name "lokseva-bot"
pm2 startup
pm2 save

# Using nohup
nohup npm start > bot.log 2>&1 &
```

### Monitoring
```bash
# PM2 monitoring
pm2 status
pm2 logs lokseva-bot

# Manual monitoring
tail -f bot.log
```

## Security & Compliance

- ⚠️ **Important**: Baileys is unofficial and may violate WhatsApp ToS
- 🏢 **Production**: Consider official WhatsApp Business API
- 🔒 **Data**: No user data is stored permanently
- 📱 **Sessions**: Only authentication tokens are saved locally

## Limitations

- **WhatsApp ToS**: Unofficial API usage may risk account suspension
- **Rate Limits**: Heavy usage might trigger WhatsApp restrictions  
- **Media**: Currently only processes text messages and captions
- **Groups**: Works in groups but may be noisy

## Alternative Approaches

For production use, consider:
- **Twilio WhatsApp API** (official, paid)
- **Meta WhatsApp Business API** (official, complex setup)
- **WhatsApp Business Platform** (official, for verified businesses)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Test with Baileys integration
4. Submit a pull request

## Support

- 📚 Check this README for common issues
- 🐛 Create GitHub issue for bugs
- 💡 Suggest features via issues
- 📧 Contact team for support

## License

MIT License - See LICENSE file for details

---

**🎯 Your Baileys WhatsApp bot is ready to help citizens discover government schemes!**

**🚀 Just run `npm start`, scan the QR code, and start chatting!**