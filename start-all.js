const { spawn } = require('child_process');
const path = require('path');

console.log('🚀 Starting LokSeva 2.0 - Multi-Platform Assistant');
console.log('📱 WhatsApp Bot + 🌐 Web Application\n');

// Function to start a process with colored output
function startProcess(command, args, label, color) {
    const process = spawn(command, args, { 
        stdio: ['ignore', 'pipe', 'pipe'],
        shell: true,
        cwd: __dirname
    });
    
    const colorCode = {
        blue: '\x1b[34m',
        green: '\x1b[32m',
        yellow: '\x1b[33m',
        red: '\x1b[31m',
        reset: '\x1b[0m'
    };
    
    process.stdout.on('data', (data) => {
        const lines = data.toString().split('\n').filter(line => line.trim());
        lines.forEach(line => {
            console.log(`${colorCode[color]}[${label}]${colorCode.reset} ${line}`);
        });
    });
    
    process.stderr.on('data', (data) => {
        const lines = data.toString().split('\n').filter(line => line.trim());
        lines.forEach(line => {
            console.log(`${colorCode.red}[${label} ERROR]${colorCode.reset} ${line}`);
        });
    });
    
    process.on('close', (code) => {
        console.log(`${colorCode[color]}[${label}]${colorCode.reset} Process exited with code ${code}`);
    });
    
    return process;
}

// Start Flask web application
console.log('🌐 Starting Web Application...');
const flaskProcess = startProcess('python', ['app.py'], 'WEB', 'blue');

// Wait a moment then start WhatsApp bot
setTimeout(() => {
    console.log('📱 Starting WhatsApp Bot...');
    const whatsappProcess = startProcess('node', ['whatsapp-bot.js'], 'WHATSAPP', 'green');
}, 3000);

// Handle process termination
process.on('SIGINT', () => {
    console.log('\n🛑 Shutting down all services...');
    process.exit(0);
});

console.log('\n📋 Services Status:');
console.log('🌐 Web App: http://localhost:5000');
console.log('📱 WhatsApp: Scan QR code when displayed');
console.log('\n🔧 Press Ctrl+C to stop all services\n');