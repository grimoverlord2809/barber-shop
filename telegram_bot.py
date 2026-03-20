"""
Bot Telegram para agendamento na BarberShop.
Fluxo: /agendar → telefone → barbeiro → serviço → data → hora → confirmação.
"""

import logging
from datetime import datetime, timedelta

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
    ContextTypes,
)

logger = logging.getLogger(__name__)

# Estados da conversa
TELEFONE, BARBEIRO, SERVICO, DATA, HORA, CONFIRMAR = range(6)

# Horários disponíveis
HORARIOS = [
    "08:00", "08:30", "09:00", "09:30", "10:00", "10:30",
    "11:00", "11:30", "13:00", "13:30", "14:00", "14:30",
    "15:00", "15:30", "16:00", "16:30", "17:00", "17:30",
    "18:00", "18:30",
]


def _get_flask_app():
    from app import create_app
    return create_app()


# ── Comandos ─────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "✂️ *Bem-vindo à BARBERSHOP!*\n\n"
        "Aqui você agenda seu horário de forma rápida.\n\n"
        "📋 /agendar — Agendar um horário\n"
        "📅 /meushorarios — Ver seus agendamentos\n"
        "❌ /cancelar — Cancelar operação atual",
        parse_mode="Markdown",
    )


async def cmd_cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "Operação cancelada. Use /agendar para recomeçar.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ConversationHandler.END


# ── Fluxo de agendamento ────────────────────────────────────────────────────

async def agendar_inicio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    context.user_data["chat_id"] = update.effective_chat.id
    context.user_data["telegram_nome"] = update.effective_user.full_name

    keyboard = [[KeyboardButton("📱 Enviar meu telefone", request_contact=True)]]
    await update.message.reply_text(
        "📱 Para começar, preciso do seu *número de telefone*.\n\n"
        "Toque no botão abaixo ou digite manualmente:",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return TELEFONE


async def receber_telefone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.contact:
        telefone = update.message.contact.phone_number
    else:
        telefone = update.message.text.strip()

    if len(telefone) < 8:
        await update.message.reply_text("Número inválido. Digite novamente:")
        return TELEFONE

    context.user_data["telefone"] = telefone
    await update.message.reply_text(
        f"✅ Telefone registrado: *{telefone}*",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove(),
    )

    # Mostrar barbeiros
    app = _get_flask_app()
    with app.app_context():
        from models import Barbeiro
        barbeiros = Barbeiro.query.filter_by(ativo=True).all()
        if not barbeiros:
            await update.message.reply_text("Nenhum barbeiro disponível no momento. Tente mais tarde.")
            return ConversationHandler.END

        botoes = [
            [InlineKeyboardButton(f"💈 {b.nome} — {b.especialidade or ''}", callback_data=f"barb_{b.id}")]
            for b in barbeiros
        ]
        await update.message.reply_text(
            "💈 *Escolha um barbeiro:*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(botoes),
        )
    return BARBEIRO


async def escolher_barbeiro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    barbeiro_id = int(query.data.replace("barb_", ""))

    app = _get_flask_app()
    with app.app_context():
        from models import Barbeiro, Servico
        barbeiro = Barbeiro.query.get(barbeiro_id)
        context.user_data["barbeiro_id"] = barbeiro.id
        context.user_data["barbeiro_nome"] = barbeiro.nome

        servicos = Servico.query.filter_by(ativo=True).all()
        if not servicos:
            await query.edit_message_text("Nenhum serviço disponível no momento.")
            return ConversationHandler.END

        botoes = [
            [InlineKeyboardButton(
                f"✂️ {s.nome} — R$ {s.preco:.2f} ({s.duracao_min}min)",
                callback_data=f"serv_{s.id}"
            )]
            for s in servicos
        ]
        await query.edit_message_text(
            f"Barbeiro: *{barbeiro.nome}* ✅\n\n"
            "📋 *Escolha o serviço:*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(botoes),
        )
    return SERVICO


async def escolher_servico(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    servico_id = int(query.data.replace("serv_", ""))

    app = _get_flask_app()
    with app.app_context():
        from models import Servico
        servico = Servico.query.get(servico_id)
        context.user_data["servico_id"] = servico.id
        context.user_data["servico_nome"] = servico.nome
        context.user_data["servico_preco"] = servico.preco

    # Mostrar datas (próximos 7 dias, exceto domingo)
    hoje = datetime.now().date()
    botoes = []
    row = []
    for i in range(1, 15):
        d = hoje + timedelta(days=i)
        if d.weekday() == 6:  # domingo
            continue
        dias_semana = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
        label = f"{d.strftime('%d/%m')} ({dias_semana[d.weekday()]})"
        row.append(InlineKeyboardButton(label, callback_data=f"data_{d.isoformat()}"))
        if len(row) == 3:
            botoes.append(row)
            row = []
    if row:
        botoes.append(row)

    await query.edit_message_text(
        f"Barbeiro: *{context.user_data['barbeiro_nome']}*\n"
        f"Serviço: *{context.user_data['servico_nome']}* — R$ {context.user_data['servico_preco']:.2f}\n\n"
        "📅 *Escolha a data:*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(botoes),
    )
    return DATA


async def escolher_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data_str = query.data.replace("data_", "")
    data_escolhida = datetime.strptime(data_str, "%Y-%m-%d").date()
    context.user_data["data"] = data_str
    context.user_data["data_fmt"] = data_escolhida.strftime("%d/%m/%Y")

    # Buscar horários já ocupados para este barbeiro nesta data
    app = _get_flask_app()
    with app.app_context():
        from models import Agendamento
        ocupados = {
            a.hora
            for a in Agendamento.query.filter_by(
                barbeiro_id=context.user_data["barbeiro_id"],
                data=data_escolhida,
            ).filter(Agendamento.status.notin_(["cancelado"])).all()
        }

    disponiveis = [h for h in HORARIOS if h not in ocupados]
    if not disponiveis:
        await query.edit_message_text(
            "😕 Não há horários disponíveis nesta data. Escolha outra data com /agendar."
        )
        return ConversationHandler.END

    botoes = []
    row = []
    for h in disponiveis:
        row.append(InlineKeyboardButton(f"🕐 {h}", callback_data=f"hora_{h}"))
        if len(row) == 4:
            botoes.append(row)
            row = []
    if row:
        botoes.append(row)

    await query.edit_message_text(
        f"Barbeiro: *{context.user_data['barbeiro_nome']}*\n"
        f"Serviço: *{context.user_data['servico_nome']}*\n"
        f"Data: *{context.user_data['data_fmt']}*\n\n"
        "🕐 *Escolha o horário:*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(botoes),
    )
    return HORA


async def escolher_hora(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    hora = query.data.replace("hora_", "")
    context.user_data["hora"] = hora

    botoes = [
        [
            InlineKeyboardButton("✅ Confirmar", callback_data="conf_sim"),
            InlineKeyboardButton("❌ Cancelar", callback_data="conf_nao"),
        ]
    ]

    await query.edit_message_text(
        "📋 *RESUMO DO AGENDAMENTO*\n"
        "━━━━━━━━━━━━━━━━━\n"
        f"👤 Nome: *{context.user_data['telegram_nome']}*\n"
        f"📱 Telefone: *{context.user_data['telefone']}*\n"
        f"💈 Barbeiro: *{context.user_data['barbeiro_nome']}*\n"
        f"✂️ Serviço: *{context.user_data['servico_nome']}*\n"
        f"💰 Valor: *R$ {context.user_data['servico_preco']:.2f}*\n"
        f"📅 Data: *{context.user_data['data_fmt']}*\n"
        f"🕐 Horário: *{hora}*\n"
        "━━━━━━━━━━━━━━━━━\n\n"
        "Deseja confirmar?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(botoes),
    )
    return CONFIRMAR


async def confirmar_agendamento(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "conf_nao":
        await query.edit_message_text("❌ Agendamento cancelado. Use /agendar para recomeçar.")
        context.user_data.clear()
        return ConversationHandler.END

    dados = context.user_data
    app = _get_flask_app()
    with app.app_context():
        from models import db, Agendamento
        agendamento = Agendamento(
            barbeiro_id=dados["barbeiro_id"],
            servico_id=dados["servico_id"],
            data=datetime.strptime(dados["data"], "%Y-%m-%d").date(),
            hora=dados["hora"],
            telegram_chat_id=str(dados["chat_id"]),
            telegram_nome=dados["telegram_nome"],
            telegram_telefone=dados["telefone"],
            origem="telegram",
        )
        db.session.add(agendamento)
        db.session.commit()
        agendamento_id = agendamento.id

    await query.edit_message_text(
        "✅ *AGENDAMENTO CONFIRMADO!*\n\n"
        f"🔖 Nº: *{agendamento_id}*\n"
        f"📅 {dados['data_fmt']} às {dados['hora']}\n"
        f"💈 {dados['barbeiro_nome']} — {dados['servico_nome']}\n\n"
        "Você receberá uma notificação quando o status for atualizado.\n"
        "Use /meushorarios para consultar seus agendamentos.",
        parse_mode="Markdown",
    )
    context.user_data.clear()
    return ConversationHandler.END


# ── Consultar agendamentos ──────────────────────────────────────────────────

async def cmd_meushorarios(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    app = _get_flask_app()
    with app.app_context():
        from models import Agendamento, Barbeiro, Servico
        agendamentos = (
            Agendamento.query
            .filter_by(telegram_chat_id=chat_id)
            .filter(Agendamento.status.notin_(["cancelado"]))
            .order_by(Agendamento.data.desc(), Agendamento.hora.desc())
            .limit(10)
            .all()
        )
        if not agendamentos:
            await update.message.reply_text(
                "Você não tem agendamentos. Use /agendar para marcar um horário."
            )
            return

        linhas = ["📅 *SEUS AGENDAMENTOS*\n━━━━━━━━━━━━━━━━━\n"]
        for a in agendamentos:
            status_emoji = {"pendente": "⏳", "confirmado": "✅", "concluido": "✔️"}.get(a.status, "❓")
            linhas.append(
                f"{status_emoji} *#{a.id}* — {a.data.strftime('%d/%m/%Y')} às {a.hora}\n"
                f"    💈 {a.barbeiro.nome} | ✂️ {a.servico.nome}\n"
                f"    Status: _{a.status.capitalize()}_\n"
            )
        await update.message.reply_text("\n".join(linhas), parse_mode="Markdown")


# ── Montar e rodar ──────────────────────────────────────────────────────────

def create_bot(token: str) -> Application:
    application = Application.builder().token(token).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("agendar", agendar_inicio)],
        states={
            TELEFONE: [
                MessageHandler(filters.CONTACT, receber_telefone),
                MessageHandler(filters.TEXT & ~filters.COMMAND, receber_telefone),
            ],
            BARBEIRO: [CallbackQueryHandler(escolher_barbeiro, pattern=r"^barb_")],
            SERVICO: [CallbackQueryHandler(escolher_servico, pattern=r"^serv_")],
            DATA: [CallbackQueryHandler(escolher_data, pattern=r"^data_")],
            HORA: [CallbackQueryHandler(escolher_hora, pattern=r"^hora_")],
            CONFIRMAR: [CallbackQueryHandler(confirmar_agendamento, pattern=r"^conf_")],
        },
        fallbacks=[CommandHandler("cancelar", cmd_cancelar)],
    )

    application.add_handler(CommandHandler("start", cmd_start))
    application.add_handler(CommandHandler("meushorarios", cmd_meushorarios))
    application.add_handler(conv_handler)

    return application


def run_bot(token: str):
    """Roda o bot em polling (bloqueante). Usar em thread separada ou standalone."""
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )
    bot_app = create_bot(token)
    logger.info("Bot Telegram iniciado (@salaobarbearia_bot)")
    bot_app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    from config import Config
    run_bot(Config.TELEGRAM_BOT_TOKEN)
