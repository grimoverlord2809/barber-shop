from datetime import datetime
from functools import wraps
import os
import uuid
import threading

from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
import httpx

from models import db, Usuario, Barbeiro, Servico, Agendamento, Contato

main_bp = Blueprint("main", __name__)
api_bp = Blueprint("api", __name__)
auth_bp = Blueprint("auth", __name__)


# ── Decorador para admin ─────────────────────────────────────────────────────

def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            flash("Acesso negado. Apenas administradores.", "danger")
            return redirect(url_for("main.index"))
        return f(*args, **kwargs)
    return decorated_function


# ── Notificação Telegram ─────────────────────────────────────────────────────

def _notificar_telegram(agendamento, tipo="status"):
    """Envia mensagem ao cliente via Telegram quando status muda ou como lembrete."""
    from config import Config
    token = Config.TELEGRAM_BOT_TOKEN
    chat_id = agendamento.telegram_chat_id
    if not chat_id:
        return

    if tipo == "concluido":
        texto = (
            "✔️ *Atendimento Concluído!*\n\n"
            f"Obrigado por escolher nossos serviços, *{agendamento.nome_cliente}*! "
            "Esperamos vê-lo novamente em breve. 💈✂️\n\n"
            "Use /agendar para marcar seu próximo horário."
        )
    elif tipo == "lembrete":
        texto = (
            "⏰ *Lembrete de Agendamento!*\n\n"
            f"Olá *{agendamento.nome_cliente}*, seu atendimento está chegando!\n\n"
            f"📅 {agendamento.data.strftime('%d/%m/%Y')} às {agendamento.hora}\n"
            f"💈 {agendamento.barbeiro.nome} — {agendamento.servico.nome}\n\n"
            "Esperamos você! 😊"
        )
    else:
        emojis = {"confirmado": "✅", "concluido": "✔️", "cancelado": "❌", "pendente": "⏳"}
        emoji = emojis.get(agendamento.status, "📋")
        texto = (
            f"{emoji} *Atualização do Agendamento #{agendamento.id}*\n\n"
            f"Status: *{agendamento.status.capitalize()}*\n"
            f"📅 {agendamento.data.strftime('%d/%m/%Y')} às {agendamento.hora}\n"
            f"💈 {agendamento.barbeiro.nome} — {agendamento.servico.nome}"
        )

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    def _send():
        try:
            httpx.post(url, json={"chat_id": chat_id, "text": texto, "parse_mode": "Markdown"}, timeout=10)
        except Exception:
            pass

    threading.Thread(target=_send, daemon=True).start()


# ── Páginas Públicas ─────────────────────────────────────────────────────────

@main_bp.route("/")
def index():
    servicos = Servico.query.filter_by(ativo=True).all()
    barbeiros = Barbeiro.query.filter_by(ativo=True).all()
    return render_template("index.html", servicos=servicos, barbeiros=barbeiros)


# ── Autenticação ─────────────────────────────────────────────────────────────

@main_bp.route("/login")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("login.html")


@auth_bp.route("/login", methods=["POST"])
def do_login():
    dados = request.form
    email = dados.get("email", "").strip()
    senha = dados.get("senha", "").strip()

    if not email or not senha:
        flash("Preencha todos os campos.", "danger")
        return redirect(url_for("main.login"))

    usuario = Usuario.query.filter_by(email=email).first()
    if not usuario or not usuario.verifica_senha(senha):
        flash("E-mail ou senha incorretos.", "danger")
        return redirect(url_for("main.login"))

    login_user(usuario, remember=True)
    return redirect(url_for("main.dashboard"))


@main_bp.route("/registro")
def registro():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("registro.html")


@auth_bp.route("/registro", methods=["POST"])
def do_registro():
    dados = request.form
    nome = dados.get("nome", "").strip()
    email = dados.get("email", "").strip()
    telefone = dados.get("telefone", "").strip()
    senha = dados.get("senha", "").strip()
    senha_confirmacao = dados.get("senha_confirmacao", "").strip()

    if not all([nome, email, telefone, senha, senha_confirmacao]):
        flash("Preencha todos os campos.", "danger")
        return redirect(url_for("main.registro"))

    if senha != senha_confirmacao:
        flash("As senhas não coincidem.", "danger")
        return redirect(url_for("main.registro"))

    if Usuario.query.filter_by(email=email).first():
        flash("Este e-mail já está cadastrado.", "danger")
        return redirect(url_for("main.registro"))

    foto_nome = ""
    foto = request.files.get("foto")
    if foto and foto.filename:
        ext = os.path.splitext(secure_filename(foto.filename))[1].lower()
        if ext in (".jpg", ".jpeg", ".png", ".webp"):
            foto_nome = f"{uuid.uuid4().hex}{ext}"
            foto.save(os.path.join(current_app.config["UPLOAD_FOLDER"], foto_nome))

    usuario = Usuario(nome=nome, email=email, telefone=telefone, role="cliente", foto=foto_nome)
    usuario.set_senha(senha)
    db.session.add(usuario)
    db.session.commit()

    login_user(usuario, remember=True)
    flash("Cadastro realizado com sucesso!", "success")
    return redirect(url_for("main.dashboard"))


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("main.index"))


# ── Dashboard ────────────────────────────────────────────────────────────────

@main_bp.route("/dashboard")
@login_required
def dashboard():
    if current_user.is_admin:
        return redirect(url_for("main.admin"))
    else:
        return redirect(url_for("main.meus_agendamentos"))


@main_bp.route("/meus-agendamentos")
@login_required
def meus_agendamentos():
    agendamentos = (
        Agendamento.query
        .filter_by(usuario_id=current_user.id)
        .order_by(Agendamento.data.desc(), Agendamento.hora.desc())
        .all()
    )
    servicos = Servico.query.filter_by(ativo=True).all()
    barbeiros = Barbeiro.query.filter_by(ativo=True).all()
    return render_template("meus_agendamentos.html", agendamentos=agendamentos,
                           servicos=servicos, barbeiros=barbeiros)


@main_bp.route("/admin")
@admin_required
def admin():
    aba = request.args.get("aba", "agendamentos")
    agendamentos = Agendamento.query.order_by(Agendamento.data.desc(), Agendamento.hora.desc()).all()
    servicos = Servico.query.order_by(Servico.nome).all()
    barbeiros = Barbeiro.query.order_by(Barbeiro.nome).all()
    clientes = Usuario.query.filter_by(role="cliente").order_by(Usuario.nome).all()
    contatos = Contato.query.order_by(Contato.criado_em.desc()).all()
    return render_template("admin.html", aba=aba, agendamentos=agendamentos,
                           servicos=servicos, barbeiros=barbeiros,
                           clientes=clientes, contatos=contatos)


# ── CRUD Serviços ────────────────────────────────────────────────────────────

@main_bp.route("/admin/servico/novo", methods=["POST"])
@admin_required
def servico_novo():
    nome = request.form.get("nome", "").strip()
    descricao = request.form.get("descricao", "").strip()
    preco = request.form.get("preco", "0").strip()
    duracao = request.form.get("duracao_min", "30").strip()
    try:
        preco = float(preco)
        duracao = int(duracao)
    except ValueError:
        flash("Preço ou duração inválidos.", "danger")
        return redirect(url_for("main.admin", aba="servicos"))
    if not nome:
        flash("Nome do serviço é obrigatório.", "danger")
        return redirect(url_for("main.admin", aba="servicos"))
    s = Servico(nome=nome, descricao=descricao, preco=preco, duracao_min=duracao)
    db.session.add(s)
    db.session.commit()
    flash("Serviço cadastrado!", "success")
    return redirect(url_for("main.admin", aba="servicos"))


@main_bp.route("/admin/servico/<int:id>/editar", methods=["POST"])
@admin_required
def servico_editar(id):
    s = Servico.query.get_or_404(id)
    s.nome = request.form.get("nome", s.nome).strip()
    s.descricao = request.form.get("descricao", s.descricao).strip()
    try:
        s.preco = float(request.form.get("preco", s.preco))
        s.duracao_min = int(request.form.get("duracao_min", s.duracao_min))
    except ValueError:
        flash("Preço ou duração inválidos.", "danger")
        return redirect(url_for("main.admin", aba="servicos"))
    s.ativo = "ativo" in request.form
    db.session.commit()
    flash("Serviço atualizado!", "success")
    return redirect(url_for("main.admin", aba="servicos"))


@main_bp.route("/admin/servico/<int:id>/excluir", methods=["POST"])
@admin_required
def servico_excluir(id):
    s = Servico.query.get_or_404(id)
    db.session.delete(s)
    db.session.commit()
    flash("Serviço excluído!", "success")
    return redirect(url_for("main.admin", aba="servicos"))


# ── CRUD Barbeiros ───────────────────────────────────────────────────────────

@main_bp.route("/admin/barbeiro/novo", methods=["POST"])
@admin_required
def barbeiro_novo():
    nome = request.form.get("nome", "").strip()
    especialidade = request.form.get("especialidade", "").strip()
    if not nome:
        flash("Nome do barbeiro é obrigatório.", "danger")
        return redirect(url_for("main.admin", aba="barbeiros"))
    foto_nome = "default.png"
    foto = request.files.get("foto")
    if foto and foto.filename:
        ext = os.path.splitext(secure_filename(foto.filename))[1].lower()
        if ext in (".jpg", ".jpeg", ".png", ".webp"):
            foto_nome = f"barb_{uuid.uuid4().hex}{ext}"
            foto.save(os.path.join(current_app.config["UPLOAD_FOLDER"], foto_nome))
    b = Barbeiro(nome=nome, especialidade=especialidade, foto=foto_nome)
    db.session.add(b)
    db.session.commit()
    flash("Barbeiro cadastrado!", "success")
    return redirect(url_for("main.admin", aba="barbeiros"))


@main_bp.route("/admin/barbeiro/<int:id>/editar", methods=["POST"])
@admin_required
def barbeiro_editar(id):
    b = Barbeiro.query.get_or_404(id)
    b.nome = request.form.get("nome", b.nome).strip()
    b.especialidade = request.form.get("especialidade", b.especialidade).strip()
    b.ativo = "ativo" in request.form
    foto = request.files.get("foto")
    if foto and foto.filename:
        ext = os.path.splitext(secure_filename(foto.filename))[1].lower()
        if ext in (".jpg", ".jpeg", ".png", ".webp"):
            foto_nome = f"barb_{uuid.uuid4().hex}{ext}"
            foto.save(os.path.join(current_app.config["UPLOAD_FOLDER"], foto_nome))
            b.foto = foto_nome
    db.session.commit()
    flash("Barbeiro atualizado!", "success")
    return redirect(url_for("main.admin", aba="barbeiros"))


@main_bp.route("/admin/barbeiro/<int:id>/excluir", methods=["POST"])
@admin_required
def barbeiro_excluir(id):
    b = Barbeiro.query.get_or_404(id)
    db.session.delete(b)
    db.session.commit()
    flash("Barbeiro excluído!", "success")
    return redirect(url_for("main.admin", aba="barbeiros"))


# ── Contatos ─────────────────────────────────────────────────────────────────

@main_bp.route("/contato", methods=["POST"])
def enviar_contato():
    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip()
    telefone = request.form.get("telefone", "").strip()
    mensagem = request.form.get("mensagem", "").strip()
    if not all([nome, email, mensagem]):
        flash("Preencha nome, e-mail e mensagem.", "danger")
        return redirect(url_for("main.index") + "#contato")
    c = Contato(nome=nome, email=email, telefone=telefone, mensagem=mensagem)
    db.session.add(c)
    db.session.commit()
    flash("Mensagem enviada com sucesso!", "success")
    return redirect(url_for("main.index") + "#contato")


@main_bp.route("/admin/contato/<int:id>/lido", methods=["POST"])
@admin_required
def contato_marcar_lido(id):
    c = Contato.query.get_or_404(id)
    c.lido = True
    db.session.commit()
    flash("Contato marcado como lido.", "success")
    return redirect(url_for("main.admin", aba="contatos"))


@main_bp.route("/admin/contato/<int:id>/excluir", methods=["POST"])
@admin_required
def contato_excluir(id):
    c = Contato.query.get_or_404(id)
    db.session.delete(c)
    db.session.commit()
    flash("Contato excluído!", "success")
    return redirect(url_for("main.admin", aba="contatos"))


# ── API ──────────────────────────────────────────────────────────────────────

@api_bp.route("/barbeiros")
def listar_barbeiros():
    barbeiros = Barbeiro.query.filter_by(ativo=True).all()
    return jsonify([
        {"id": b.id, "nome": b.nome, "especialidade": b.especialidade}
        for b in barbeiros
    ])


@api_bp.route("/servicos")
def listar_servicos():
    servicos = Servico.query.filter_by(ativo=True).all()
    return jsonify([
        {"id": s.id, "nome": s.nome, "descricao": s.descricao,
         "preco": s.preco, "duracao_min": s.duracao_min}
        for s in servicos
    ])


@api_bp.route("/agendar", methods=["POST"])
@login_required
def agendar():
    dados = request.get_json(silent=True)
    if not dados:
        return jsonify({"erro": "Dados inválidos"}), 400

    campos = ["barbeiro_id", "servico_id", "data", "hora"]
    for campo in campos:
        if not dados.get(campo):
            return jsonify({"erro": f"Campo '{campo}' é obrigatório"}), 400

    try:
        data_agendamento = datetime.strptime(dados["data"], "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"erro": "Formato de data inválido (use AAAA-MM-DD)"}), 400

    if data_agendamento.weekday() == 6:
        return jsonify({"erro": "Não atendemos aos domingos"}), 400

    hora = dados["hora"].strip()
    if len(hora) != 5 or hora[2] != ":":
        return jsonify({"erro": "Formato de hora inválido (use HH:MM)"}), 400

    existente = Agendamento.query.filter_by(
        barbeiro_id=dados["barbeiro_id"],
        data=data_agendamento,
        hora=hora,
    ).filter(Agendamento.status.in_(["pendente", "confirmado"])).first()
    
    if existente:
        return jsonify({"erro": "Horário já reservado para este barbeiro"}), 409

    agendamento = Agendamento(
        usuario_id=current_user.id,
        barbeiro_id=dados["barbeiro_id"],
        servico_id=dados["servico_id"],
        data=data_agendamento,
        hora=hora,
    )
    db.session.add(agendamento)
    db.session.commit()

    return jsonify({"mensagem": "Agendamento realizado com sucesso!", "id": agendamento.id}), 201


@api_bp.route("/horarios-ocupados")
def horarios_ocupados():
    barbeiro_id = request.args.get("barbeiro_id", type=int)
    data_str = request.args.get("data", "")
    if not barbeiro_id or not data_str:
        return jsonify([])
    try:
        data = datetime.strptime(data_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify([])
    ocupados = Agendamento.query.filter_by(
        barbeiro_id=barbeiro_id, data=data
    ).filter(Agendamento.status.in_(["pendente", "confirmado"])).all()
    return jsonify([a.hora for a in ocupados])


@api_bp.route("/admin/agendar", methods=["POST"])
@admin_required
def admin_agendar():
    dados = request.get_json(silent=True)
    if not dados:
        return jsonify({"erro": "Dados inválidos"}), 400

    campos = ["cliente_id", "barbeiro_id", "servico_id", "data", "hora"]
    for campo in campos:
        if not dados.get(campo):
            return jsonify({"erro": f"Campo '{campo}' é obrigatório"}), 400

    try:
        data_agendamento = datetime.strptime(dados["data"], "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"erro": "Formato de data inválido"}), 400

    if data_agendamento.weekday() == 6:
        return jsonify({"erro": "Não atendemos aos domingos"}), 400

    hora = dados["hora"].strip()
    existente = Agendamento.query.filter_by(
        barbeiro_id=dados["barbeiro_id"], data=data_agendamento, hora=hora
    ).filter(Agendamento.status.in_(["pendente", "confirmado"])).first()
    if existente:
        return jsonify({"erro": "Horário já reservado para este barbeiro"}), 409

    agendamento = Agendamento(
        usuario_id=dados["cliente_id"],
        barbeiro_id=dados["barbeiro_id"],
        servico_id=dados["servico_id"],
        data=data_agendamento,
        hora=hora,
        origem="admin",
    )
    db.session.add(agendamento)
    db.session.commit()
    return jsonify({"mensagem": "Agendamento criado com sucesso!", "id": agendamento.id}), 201


@api_bp.route("/agendamentos/<int:id>/status", methods=["PATCH"])
@admin_required
def atualizar_status(id):
    agendamento = Agendamento.query.get_or_404(id)
    dados = request.get_json(silent=True)
    if not dados or "status" not in dados:
        return jsonify({"erro": "Campo 'status' é obrigatório"}), 400

    status_validos = ["pendente", "confirmado", "concluido", "cancelado"]
    if dados["status"] not in status_validos:
        return jsonify({"erro": f"Status inválido. Use: {', '.join(status_validos)}"}), 400

    agendamento.status = dados["status"]
    db.session.commit()

    # Notificar via Telegram se o agendamento veio do Telegram
    if agendamento.telegram_chat_id:
        if dados["status"] == "concluido":
            _notificar_telegram(agendamento, tipo="concluido")
        else:
            _notificar_telegram(agendamento, tipo="status")

    return jsonify({"mensagem": "Status atualizado"})
