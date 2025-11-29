from telethon.sync import TelegramClient
from telethon.tl.functions.messages import GetDialogsRequest

# Sua chave de API
api_id = 20732314
api_hash = "7e7885bdb8ed9898d87cbd3cfde17dcb"

# Nome do arquivo de sessão (poderá ser solicitado durante a execução)
session_name = "meu_bot"

# Número do telefone ou nome do grupo
phone_number = "+5551980336256"

# Iniciar o cliente
client = TelegramClient(session_name, api_id, api_hash)
client.start()

# Obter diálogos (conversas)
dialogs = client(GetDialogsRequest(
    offset=0,
    offset_date=None,
    add_offset=0,
    hash=0,
    limit=200,
    filter=True,
    search="",
    qrcode=False,
    string="",
    users=None,
    mpeg=None
)).dialogs

# Exibir as conversas disponíveis
for dialog in dialogs:
    print(dialog.title)

# Exemplo de como enviar uma mensagem
try:
    client.send_message(entity=phone_number, message="Olá, mundo!")
    print("Mensagem enviada com sucesso!")
except Exception as e:
    print(f"Erro ao enviar mensagem: {str(e)}")

# Encerrar o cliente
client.disconnect()
