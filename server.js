
// Servidor WhatsApp Web com whatsapp-web.js
const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const express = require('express');
const bodyParser = require('body-parser');

const app = express();
app.use(bodyParser.json());

let client;
let isReady = false;
let messageQueue = [];

// Inicializar cliente WhatsApp
function initWhatsApp() {
    client = new Client({
        authStrategy: new LocalAuth({
            dataPath: './whatsapp_session'
        }),
        puppeteer: {
            args: ['--no-sandbox', '--disable-setuid-sandbox']
        }
    });

    // QR Code para autenticação
    client.on('qr', (qr) => {
        console.log('\n📱 ESCANEIE O QR CODE COM SEU WHATSAPP:\n');
        qrcode.generate(qr, { small: true });
        console.log('\n✨ Abra o WhatsApp > Aparelhos Conectados > Conectar aparelho\n');
    });

    // Cliente pronto
    client.on('ready', () => {
        console.log('✅ WhatsApp conectado com sucesso!');
        isReady = true;
    });

    // Receber mensagens
    client.on('message', async (msg) => {
        if (msg.fromMe) return; // Ignora mensagens próprias
        
        const contact = await msg.getContact();
        const chatId = msg.from;
        const text = msg.body;
        const contactName = contact.pushname || contact.number;
        
        console.log(`📨 Mensagem de ${contactName}: ${text}`);
        
        // Envia para Python processar
        messageQueue.push({
            chatId: chatId,
            text: text,
            contactName: contactName,
            timestamp: Date.now()
        });
    });

    client.on('disconnected', (reason) => {
        console.log('❌ WhatsApp desconectado:', reason);
        isReady = false;
    });

    client.initialize();
}

// API REST para Python se comunicar

// Pegar mensagens novas
app.get('/messages', (req, res) => {
    const messages = [...messageQueue];
    messageQueue = [];
    res.json({ messages: messages, ready: isReady });
});

// Enviar mensagem
app.post('/send', async (req, res) => {
    try {
        const { chatId, text } = req.body;
        
        if (!isReady) {
            return res.status(503).json({ error: 'WhatsApp não conectado' });
        }
        
        // Simula digitação
        const chat = await client.getChatById(chatId);
        await chat.sendStateTyping();
        
        // Delay humano
        await new Promise(resolve => setTimeout(resolve, 1000 + Math.random() * 2000));
        
        // Envia mensagem
        await client.sendMessage(chatId, text);
        
        console.log(`✅ Mensagem enviada para ${chatId}`);
        res.json({ success: true });
        
    } catch (error) {
        console.error('❌ Erro ao enviar:', error);
        res.status(500).json({ error: error.message });
    }
});

// Status do bot
app.get('/status', (req, res) => {
    res.json({ 
        ready: isReady,
        queueSize: messageQueue.length 
    });
});

// Iniciar servidor
const PORT = 3000;
app.listen(PORT, () => {
    console.log(`🚀 Servidor rodando na porta ${PORT}`);
    initWhatsApp();
});
