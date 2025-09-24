const { 
    default: makeWASocket, 
    DisconnectReason, 
    useMultiFileAuthState,
    delay
} = require('@whiskeysockets/baileys');
const { Boom } = require('@hapi/boom');
const qrcode = require('qrcode-terminal');
const pino = require('pino');
const GeminiChat = require('./gemini-chat');

// Initialize Gemini chat handler
const geminiChat = new GeminiChat();

// Logger configuration - set to silent to reduce noise
const logger = pino({ level: 'silent' });

async function startBot() {
    console.log('🚀 Starting LokSeva WhatsApp Bot...');
    console.log('📱 Make sure WhatsApp is installed on your phone for QR code scanning\n');
    
    // Use multi file auth state for session management
    const { state, saveCreds } = await useMultiFileAuthState('./auth_info_baileys');
    
    // Check if we have existing credentials
    if (state.creds && Object.keys(state.creds).length > 0) {
        console.log('🔑 Found existing session data. Attempting to connect...');
        console.log('💡 If connection fails, delete the "auth_info_baileys" folder and restart\n');
    } else {
        console.log('🆕 No existing session found. QR code will be generated...\n');
    }
    
    const sock = makeWASocket({
        auth: state,
        logger,
        defaultQueryTimeoutMs: 60000,
        keepAliveIntervalMs: 30000,
        connectTimeoutMs: 60000,
        generateHighQualityLinkPreview: true,
        syncFullHistory: false,
        markOnlineOnConnect: true,
    });

    // Event: Connection update
    sock.ev.on('connection.update', async (update) => {
        const { connection, lastDisconnect, qr } = update;
        
        console.log('🔄 Connection Update:', { connection, qr: qr ? 'QR_RECEIVED' : 'NO_QR' });
        
        if (qr) {
            console.log('\n📱 QR CODE GENERATED! Please scan with WhatsApp:');
            console.log('=' .repeat(50));
            console.log('📋 INSTRUCTIONS:');
            console.log('1. Open WhatsApp on your phone');
            console.log('2. Go to Settings > Linked Devices > Link a Device'); 
            console.log('3. Scan the QR code below');
            console.log('=' .repeat(50));
            
            try {
                // Generate QR code in terminal with different options
                qrcode.generate(qr, { small: false });
                console.log('=' .repeat(50));
                console.log('⏳ Waiting for QR code scan...');
                console.log('💡 QR code will refresh automatically if not scanned');
                console.log('=' .repeat(50) + '\n');
            } catch (qrError) {
                console.error('❌ Error generating QR code:', qrError);
                console.log('🔗 QR Code Data:', qr.substring(0, 100) + '...');
            }
        }
        
        if (connection === 'close') {
            const shouldReconnect = (lastDisconnect?.error instanceof Boom)
                ? lastDisconnect.error.output.statusCode !== DisconnectReason.loggedOut
                : true;
            
            const statusCode = lastDisconnect?.error?.output?.statusCode;
            
            console.log('❌ Connection closed:', {
                reason: lastDisconnect?.error?.message || 'Unknown reason',
                statusCode: statusCode,
                shouldReconnect: shouldReconnect
            });
            
            if (shouldReconnect) {
                console.log('🔄 Attempting to reconnect in 5 seconds...');
                setTimeout(() => {
                    startBot();
                }, 5000);
            } else {
                console.log('🛑 Bot logged out permanently.');
                console.log('💡 To reconnect: Delete auth_info_baileys folder and restart');
                console.log('🔧 Command: rmdir /s auth_info_baileys (Windows) or rm -rf auth_info_baileys (Mac/Linux)');
            }
        } else if (connection === 'open') {
            console.log('✅ LokSeva WhatsApp Bot Connected Successfully!');
            console.log('🤖 Bot is ready to help with government schemes information!');
            console.log('💬 Send a message to this number to test the bot\n');
        } else if (connection === 'connecting') {
            console.log('🔄 Connecting to WhatsApp...');
        }
    });

    // Save credentials whenever they're updated
    sock.ev.on('creds.update', saveCreds);

    // Event: New messages
    sock.ev.on('messages.upsert', async (m) => {
        const messages = m.messages;
        
        for (const message of messages) {
            // Only process messages that are not from us and not status updates
            if (!message.key.fromMe && message.key.remoteJid !== 'status@broadcast') {
                await handleMessage(sock, message);
            }
        }
    });

    return sock;
}

async function handleMessage(sock, message) {
    try {
        const from = message.key.remoteJid;
        const messageText = getMessageText(message);
        
        // Skip empty messages
        if (!messageText || !messageText.trim()) {
            return;
        }

        console.log(`📨 Message from ${from.split('@')[0]}: ${messageText}`);

        // Send typing indicator
        await sock.sendPresenceUpdate('composing', from);
        
        // Add a small delay to make it feel more natural
        await delay(1000);

        // Generate response using Gemini AI
        const response = await geminiChat.generateResponse(messageText);

        // Format the response message
        const botResponse = `🤖 *LokSeva AI Assistant*\n\n${response}\n\n_💡 Ask me about government schemes, scholarships, benefits, and policies!_`;

        // Send the response
        await sock.sendMessage(from, { 
            text: botResponse 
        });

        console.log(`✅ Response sent to ${from.split('@')[0]}\n`);

    } catch (error) {
        console.error('❌ Error handling message:', error.message);
        
        // Try to send error message to user
        try {
            await sock.sendMessage(message.key.remoteJid, { 
                text: "🔧 I'm experiencing technical difficulties. Please try again in a moment or visit your nearest government office for assistance." 
            });
        } catch (sendError) {
            console.error('❌ Error sending error message:', sendError.message);
        }
    }
}

// Helper function to extract text from different message types
function getMessageText(message) {
    if (message.message?.conversation) {
        return message.message.conversation;
    }
    
    if (message.message?.extendedTextMessage?.text) {
        return message.message.extendedTextMessage.text;
    }
    
    if (message.message?.imageMessage?.caption) {
        return message.message.imageMessage.caption;
    }
    
    if (message.message?.videoMessage?.caption) {
        return message.message.videoMessage.caption;
    }
    
    return null;
}

// Handle process termination gracefully
process.on('SIGINT', () => {
    console.log('\n🛑 Shutting down LokSeva WhatsApp Bot...');
    console.log('👋 Thank you for using LokSeva!');
    process.exit(0);
});

process.on('SIGTERM', () => {
    console.log('\n🛑 Shutting down LokSeva WhatsApp Bot...');
    process.exit(0);
});

// Handle uncaught exceptions
process.on('uncaughtException', (error) => {
    console.error('❌ Uncaught Exception:', error);
    console.log('� Restarting bot...');
    startBot();
});

// Start the bot
startBot().catch(error => {
    console.error('❌ Failed to start bot:', error);
    console.log('🔄 Retrying in 10 seconds...');
    setTimeout(() => startBot(), 10000);
});