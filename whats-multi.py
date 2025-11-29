"""
Sistema de Automação Conversacional WHATSAPP com IA GRATUITA
Usando whatsapp-web.js via Python
Autor: Sistema Avançado de Automação WhatsApp
Versão: 3.0 - WhatsApp Edition
"""

import asyncio
import logging
import json
import os
from datetime import datetime
from typing import Dict, Optional, Any
from dataclasses import dataclass
from collections import deque
from pathlib import Path

# ==================== CONFIGURAÇÕES ====================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('whatsapp_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configurações de IA (escolha UMA opção)
AI_PROVIDER = "groq"  # "groq", "google", "ollama", "huggingface"

# Chaves de API GRATUITAS
GROQ_API_KEY = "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"  # console.groq.com
GOOGLE_API_KEY = "AIzaSyBkex_1E9LPWD2KvF1JP4xcuGYFYy5PZ94"  # ai.google.dev
HUGGINGFACE_TOKEN = "seu_token_hf_aqui"  # huggingface.co

# Configurações do Bot
MAX_RESPONSE_TIME = 5  # segundos máximo pra responder
TYPING_SIMULATION = True  # Simula digitação
AUTO_REPLY_ENABLED = True  # Responde automaticamente

# ==================== CLASSES DE CONTEXTO ====================

@dataclass
class WhatsAppContext:
    """Contexto de conversa do WhatsApp"""
    chat_id: str
    contact_name: str
    history: deque
    preferences: Dict[str, Any]
    last_interaction: datetime
    personality: str = "casual"
    engagement: int = 5
    
    def __post_init__(self):
        if not self.last_interaction:
            self.last_interaction = datetime.now()

# ==================== ENGINES DE IA ====================

class BaseAIEngine:
    """Classe base para IAs"""
    
    def __init__(self):
        self.personalities = {
            "profissional": "Você é profissional, objetivo e eficiente.",
            "amigavel": "Você é um amigo próximo, caloroso e empático.",
            "casual": "Você é descontraído, usa gírias brasileiras tipo 'mano', 'vei', 'slk'.",
            "consultor": "Você é especialista, analítico e detalhista.",
            "neutro": "Você é equilibrado e se adapta."
        }
    
    def _build_system_prompt(self, context: WhatsAppContext) -> str:
        personality = self.personalities.get(context.personality, self.personalities["casual"])
        
        return f"""{personality}

CONTEXTO:
- Contato: {context.contact_name}
- Engajamento: {context.engagement}/10

REGRAS CRÍTICAS PARA WHATSAPP:
1. Responda ULTRA NATURAL como pessoa real no WhatsApp
2. Use linguagem de WHATSAPP: gírias, abreviações (vc, tb, pq, tmj)
3. Mensagens CURTAS (WhatsApp é rápido e direto)
4. Use emojis sutilmente (1-2 no máximo) 😊
5. NUNCA diga que é bot/IA
6. Use "né", "tipo", "mano", "vei" ocasionalmente
7. Faça perguntas curtas pra engajar
8. Mostre memória da conversa
9. Seja imperfeito (erros de digitação leves às vezes)
10. Responda com energia do WhatsApp (rápido, direto)

IMPORTANTE: Suas respostas devem ter 1-3 linhas no máximo. WhatsApp é conversação rápida!"""
    
    def _format_history(self, history: deque, max_msg: int = 6) -> str:
        formatted = []
        for msg in list(history)[-max_msg:]:
            role = "Contato" if msg.get("is_user") else "Você"
            formatted.append(f"{role}: {msg.get('text', '')}")
        return "\n".join(formatted)
    
    async def generate_response(self, message: str, context: WhatsAppContext) -> str:
        raise NotImplementedError()


class GroqWhatsAppEngine(BaseAIEngine):
    """Groq otimizado para WhatsApp"""
    
    def __init__(self, api_key: str):
        super().__init__()
        from groq import Groq
        self.client = Groq(api_key=api_key)
        self.model = "llama-3.1-70b-versatile"
        logger.info("✅ Groq Engine (WhatsApp Mode)")
    
    async def generate_response(self, message: str, context: WhatsAppContext) -> str:
        try:
            history = self._format_history(context.history)
            system_prompt = self._build_system_prompt(context)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Histórico:\n{history}\n\nMensagem: {message}"}
                ],
                max_tokens=150,  # Respostas curtas pro WhatsApp
                temperature=0.9,  # Mais criativo/natural
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Erro Groq: {e}")
            return "slk bugou aqui, manda dnv"


class GeminiWhatsAppEngine(BaseAIEngine):
    """Google Gemini otimizado para WhatsApp"""
    
    def __init__(self, api_key: str):
        super().__init__()
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        logger.info("✅ Gemini Engine (WhatsApp Mode)")
    
    async def generate_response(self, message: str, context: WhatsAppContext) -> str:
        try:
            history = self._format_history(context.history)
            system_prompt = self._build_system_prompt(context)
            
            prompt = f"{system_prompt}\n\nHistórico:\n{history}\n\nMensagem: {message}\n\nSua resposta:"
            
            response = self.model.generate_content(prompt)
            return response.text
            
        except Exception as e:
            logger.error(f"Erro Gemini: {e}")
            return "eita deu ruim, manda ae dnv"


def create_ai_engine(provider: str) -> BaseAIEngine:
    """Factory de engines"""
    engines = {
        "groq": lambda: GroqWhatsAppEngine(GROQ_API_KEY),
        "google": lambda: GeminiWhatsAppEngine(GOOGLE_API_KEY),
    }
    
    if provider not in engines:
        raise ValueError(f"Provedor inválido: {provider}")
    
    return engines[provider]()


# ==================== GERENCIADOR DE CONVERSAS ====================

class WhatsAppConversationManager:
    """Gerencia contextos do WhatsApp"""
    
    def __init__(self, max_history: int = 30):
        self.contexts: Dict[str, WhatsAppContext] = {}
        self.max_history = max_history
        self.blocked_numbers = set()  # Números bloqueados
        
    def get_or_create_context(self, chat_id: str, contact_name: str) -> WhatsAppContext:
        if chat_id not in self.contexts:
            self.contexts[chat_id] = WhatsAppContext(
                chat_id=chat_id,
                contact_name=contact_name,
                history=deque(maxlen=self.max_history),
                preferences={},
                last_interaction=datetime.now()
            )
        else:
            self.contexts[chat_id].last_interaction = datetime.now()
        
        return self.contexts[chat_id]
    
    def add_message(self, chat_id: str, text: str, is_user: bool = True):
        if chat_id in self.contexts:
            self.contexts[chat_id].history.append({
                "text": text,
                "is_user": is_user,
                "timestamp": datetime.now().isoformat()
            })
    
    def is_blocked(self, chat_id: str) -> bool:
        return chat_id in self.blocked_numbers
    
    def block_contact(self, chat_id: str):
        self.blocked_numbers.add(chat_id)
        logger.info(f"🚫 Contato bloqueado: {chat_id}")
    
    def unblock_contact(self, chat_id: str):
        self.blocked_numbers.discard(chat_id)
        logger.info(f"✅ Contato desbloqueado: {chat_id}")


# ==================== SERVIDOR NODE.JS EMBUTIDO ====================

NODE_SERVER_CODE = '''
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
        console.log('\\n📱 ESCANEIE O QR CODE COM SEU WHATSAPP:\\n');
        qrcode.generate(qr, { small: true });
        console.log('\\n✨ Abra o WhatsApp > Aparelhos Conectados > Conectar aparelho\\n');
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
'''

PACKAGE_JSON = '''{
  "name": "whatsapp-ai-bot",
  "version": "1.0.0",
  "description": "Bot WhatsApp com IA",
  "main": "server.js",
  "dependencies": {
    "whatsapp-web.js": "^1.23.0",
    "qrcode-terminal": "^0.12.0",
    "express": "^4.18.2",
    "body-parser": "^1.20.2"
  }
}
'''

# ==================== BOT WHATSAPP PYTHON ====================

class WhatsAppBot:
    """Bot WhatsApp controlado por Python"""
    
    def __init__(self, ai_engine: BaseAIEngine):
        self.ai_engine = ai_engine
        self.conversation_manager = WhatsAppConversationManager()
        self.server_url = "http://localhost:3000"
        self.running = False
        
    async def setup_node_server(self):
        """Configura servidor Node.js"""
        logger.info("⚙️  Configurando servidor WhatsApp...")
        
        # Criar arquivos
        Path("server.js").write_text(NODE_SERVER_CODE)
        Path("package.json").write_text(PACKAGE_JSON)
        
        logger.info("📦 Instalando dependências Node.js...")
        logger.info("Execute: npm install")
        
    async def start_listening(self):
        """Inicia escuta de mensagens"""
        logger.info("👂 Aguardando mensagens do WhatsApp...")
        self.running = True
        
        import aiohttp
        
        async with aiohttp.ClientSession() as session:
            while self.running:
                try:
                    # Buscar mensagens novas
                    async with session.get(f"{self.server_url}/messages") as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            
                            for msg_data in data.get("messages", []):
                                await self.handle_message(msg_data, session)
                    
                    await asyncio.sleep(1)  # Polling a cada 1 segundo
                    
                except aiohttp.ClientConnectorError:
                    logger.error("❌ Servidor Node.js não está rodando!")
                    logger.error("Execute: node server.js")
                    await asyncio.sleep(5)
                    
                except Exception as e:
                    logger.error(f"Erro no loop: {e}")
                    await asyncio.sleep(2)
    
    async def handle_message(self, msg_data: dict, session):
        """Processa mensagem recebida"""
        try:
            chat_id = msg_data["chatId"]
            text = msg_data["text"]
            contact_name = msg_data["contactName"]
            
            # IGNORAR STATUS DO WHATSAPP
            if chat_id == "status@broadcast":
                logger.info("🚫 Status ignorado")
                return
            
            # IGNORAR MENSAGENS VAZIAS
            if not text or text.strip() == "":
                logger.info(f"🚫 Mensagem vazia ignorada de {contact_name}")
                return
            
            # Verificar bloqueio
            if self.conversation_manager.is_blocked(chat_id):
                logger.info(f"🚫 Mensagem ignorada (bloqueado): {contact_name}")
                return
            
            # Comandos especiais
            if text.lower().startswith("/stop"):
                self.conversation_manager.block_contact(chat_id)
                await self.send_message(chat_id, "Ok, não vou mais responder 👋", session)
                return
            
            # Contexto
            context = self.conversation_manager.get_or_create_context(chat_id, contact_name)
            self.conversation_manager.add_message(chat_id, text, is_user=True)
            
            # Adaptar personalidade
            self._adapt_personality(context, text)
            
            # Gerar resposta IA
            logger.info(f"🤖 Gerando resposta para {contact_name}...")
            ai_response = await self.ai_engine.generate_response(text, context)
            
            # Adicionar ao histórico
            self.conversation_manager.add_message(chat_id, ai_response, is_user=False)
            
            # Enviar resposta
            await self.send_message(chat_id, ai_response, session)
            logger.info(f"✅ Resposta enviada para {contact_name}")
            
        except Exception as e:
            logger.error(f"Erro ao processar mensagem: {e}")
    
    async def send_message(self, chat_id: str, text: str, session):
        """Envia mensagem via API"""
        try:
            async with session.post(
                f"{self.server_url}/send",
                json={"chatId": chat_id, "text": text}
            ) as resp:
                if resp.status != 200:
                    logger.error(f"Erro ao enviar: {await resp.text()}")
                    
        except Exception as e:
            logger.error(f"Erro no envio: {e}")
    
    def _adapt_personality(self, context: WhatsAppContext, message: str):
        """Adapta personalidade"""
        msg_lower = message.lower()
        
        if any(word in msg_lower for word in ['urgente', 'rápido', 'agora']):
            context.personality = "profissional"
        elif any(word in msg_lower for word in ['kkk', 'kkkk', 'haha', 'rs', '😂', '🤣']):
            context.personality = "casual"
        elif any(word in msg_lower for word in ['ajuda', 'dúvida']):
            context.personality = "consultor"
    
    def stop(self):
        """Para o bot"""
        self.running = False
        logger.info("🛑 Bot parado")


# ==================== MAIN ====================

async def main():
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║        🤖 BOT WHATSAPP COM IA GRATUITA 🚀                ║
    ║                                                           ║
    ║  💚 WhatsApp Web Multi-Dispositivo                       ║
    ║  🧠 IA Gratuita (Groq/Gemini)                            ║
    ║  ⚡ Respostas ultra naturais                             ║
    ║  🎭 Personalidade adaptativa                             ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    # Escolher provedor IA
    print("\n🎯 Escolha o provedor de IA:")
    print("1. Groq (RECOMENDADO - rápido)")
    print("2. Google Gemini (excelente)")
    
    choice = input("\nEscolha (1-2): ").strip() or "1"
    provider = "groq" if choice == "1" else "google"
    
    try:
        # Criar engine
        ai_engine = create_ai_engine(provider)
        
        # Criar bot
        bot = WhatsAppBot(ai_engine)
        
        # Setup inicial
        await bot.setup_node_server()
        
        print("\n" + "="*60)
        print("📋 PRÓXIMOS PASSOS:")
        print("="*60)
        print("1. Abra outro terminal e execute:")
        print("   npm install")
        print("   node server.js")
        print("")
        print("2. Escaneie o QR Code com seu WhatsApp")
        print("3. Volte aqui e pressione ENTER")
        print("="*60)
        
        input("\nPressione ENTER quando o QR Code for escaneado...")
        
        # Iniciar bot
        logger.info("🚀 Iniciando bot WhatsApp...")
        await bot.start_listening()
        
    except KeyboardInterrupt:
        logger.info("⚠️ Bot interrompido")
        bot.stop()
    except Exception as e:
        logger.error(f"❌ Erro: {e}", exc_info=True)


if __name__ == "__main__":
    print("\n⚠️  REQUISITOS:")
    print("- Node.js instalado (nodejs.org)")
    print("- Python 3.8+")
    print("- Chave API configurada no código")
    print("- WhatsApp no celular\n")
    
    try:
        asyncio.run(main())
    except Exception as e:
        logger.critical(f"💥 Erro crítico: {e}")
