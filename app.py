from flask import Flask
from flask_login import LoginManager

from config import Config
from models import db, Usuario, Barbeiro, Servico

# Inicializar extensões
login_manager = LoginManager()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    # Configurar Flask-Login
    login_manager.init_app(app)
    login_manager.login_view = "main.login"
    login_manager.login_message = "Faça login para acessar esta página."

    @login_manager.user_loader
    def load_user(user_id):
        return Usuario.query.get(int(user_id))

    from routes import main_bp, api_bp, auth_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/auth")

    with app.app_context():
        db.create_all()
        _seed(db)

    return app


def _seed(database):
    """Insere dados iniciais se o banco estiver vazio."""
    if Barbeiro.query.first():
        return

    # Criar usuários
    admin = Usuario(nome="Administrador", email="admin@barbershop.com", telefone="(86) 99999-0000", role="admin")
    admin.set_senha("admin123")
    
    cliente = Usuario(nome="Valdiney Sousa", email="cliente@teste.com", telefone="86999504284", role="cliente")
    cliente.set_senha("cliente123")

    barbeiros = [
        Barbeiro(nome="Carlos Silva", especialidade="Corte Degradê, Barba"),
        Barbeiro(nome="Rafael Santos", especialidade="Corte Navalhado, Pigmentação"),
        Barbeiro(nome="Lucas Oliveira", especialidade="Corte Social, Sobrancelha"),
    ]
    servicos = [
        Servico(nome="Corte Masculino", descricao="Corte moderno com máquina e tesoura", preco=35.00, duracao_min=30),
        Servico(nome="Barba", descricao="Barba feita com navalha e toalha quente", preco=25.00, duracao_min=20),
        Servico(nome="Corte + Barba", descricao="Combo corte e barba completa", preco=55.00, duracao_min=50),
        Servico(nome="Sobrancelha", descricao="Design de sobrancelha masculina", preco=15.00, duracao_min=10),
        Servico(nome="Pigmentação", descricao="Pigmentação capilar para cobertura", preco=80.00, duracao_min=60),
        Servico(nome="Hidratação", descricao="Hidratação profunda para cabelos", preco=40.00, duracao_min=30),
    ]

    database.session.add_all([admin, cliente] + barbeiros + servicos)
    database.session.commit()


if __name__ == "__main__":
    import threading
    import time
    from datetime import datetime, timedelta
    from telegram_bot import run_bot
    from config import Config

    app = create_app()

    # ── Scheduler de lembretes Telegram ──
    def _rodar_lembretes(app_ref):
        """Verifica a cada 10 min se há agendamentos próximos e envia lembrete."""
        import httpx as _httpx
        token = Config.TELEGRAM_BOT_TOKEN
        url = f"https://api.telegram.org/bot{token}/sendMessage"

        while True:
            time.sleep(600)  # 10 minutos
            try:
                with app_ref.app_context():
                    from models import Agendamento as Ag
                    agora = datetime.now()
                    em_1h = agora + timedelta(hours=1)
                    hoje = agora.date()

                    if hoje != em_1h.date():
                        continue

                    hora_min = agora.strftime("%H:%M")
                    hora_max = em_1h.strftime("%H:%M")

                    proximos = Ag.query.filter(
                        Ag.data == hoje,
                        Ag.hora > hora_min,
                        Ag.hora <= hora_max,
                        Ag.status.in_(["pendente", "confirmado"]),
                        Ag.telegram_chat_id.isnot(None),
                        Ag.telegram_chat_id != "",
                    ).all()

                    for ag in proximos:
                        # Marcar como lembrete enviado usando campo status (evitar duplicatas)
                        cache_key = f"lembrete_{ag.id}_{hoje}"
                        if hasattr(_rodar_lembretes, '_enviados') and cache_key in _rodar_lembretes._enviados:
                            continue

                        texto = (
                            "⏰ *Lembrete de Agendamento!*\n\n"
                            f"Olá *{ag.nome_cliente}*, seu atendimento está chegando!\n\n"
                            f"📅 {ag.data.strftime('%d/%m/%Y')} às {ag.hora}\n"
                            f"💈 {ag.barbeiro.nome} — {ag.servico.nome}\n\n"
                            "Esperamos você! 😊"
                        )
                        try:
                            _httpx.post(url, json={
                                "chat_id": ag.telegram_chat_id,
                                "text": texto,
                                "parse_mode": "Markdown"
                            }, timeout=10)
                        except Exception:
                            pass

                        if not hasattr(_rodar_lembretes, '_enviados'):
                            _rodar_lembretes._enviados = set()
                        _rodar_lembretes._enviados.add(cache_key)

            except Exception:
                pass

    lembrete_thread = threading.Thread(
        target=_rodar_lembretes, args=(app,), daemon=True
    )
    lembrete_thread.start()
    print(" * Scheduler de lembretes Telegram ativo (verifica a cada 10 min)")

    # Rodar bot Telegram em thread separada
    bot_thread = threading.Thread(
        target=run_bot, args=(Config.TELEGRAM_BOT_TOKEN,), daemon=True
    )
    bot_thread.start()
    print(" * Bot Telegram rodando em segundo plano (@salaobarbearia_bot)")

    app.run(debug=True, use_reloader=False)
