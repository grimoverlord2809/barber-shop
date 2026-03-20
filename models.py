from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class Usuario(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    telefone = db.Column(db.String(20))
    senha_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="cliente")  # "admin" ou "cliente"
    foto = db.Column(db.String(200), default="")
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)
    agendamentos = db.relationship("Agendamento", backref="usuario", lazy=True)

    def set_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def verifica_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)

    @property
    def is_admin(self):
        return self.role == "admin"


class Barbeiro(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    especialidade = db.Column(db.String(150))
    foto = db.Column(db.String(200), default="default.png")
    ativo = db.Column(db.Boolean, default=True)
    agendamentos = db.relationship("Agendamento", backref="barbeiro", lazy=True)


class Servico(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.String(250))
    preco = db.Column(db.Float, nullable=False)
    duracao_min = db.Column(db.Integer, nullable=False, default=30)
    ativo = db.Column(db.Boolean, default=True)
    agendamentos = db.relationship("Agendamento", backref="servico", lazy=True)


class Agendamento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=True)
    barbeiro_id = db.Column(db.Integer, db.ForeignKey("barbeiro.id"), nullable=False)
    servico_id = db.Column(db.Integer, db.ForeignKey("servico.id"), nullable=False)
    data = db.Column(db.Date, nullable=False)
    hora = db.Column(db.String(5), nullable=False)
    status = db.Column(db.String(20), default="pendente")
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)
    # Campos para agendamento via Telegram
    telegram_chat_id = db.Column(db.String(50))
    telegram_nome = db.Column(db.String(100))
    telegram_telefone = db.Column(db.String(20))
    origem = db.Column(db.String(20), default="web")  # "web" ou "telegram"

    @property
    def nome_cliente(self):
        if self.usuario:
            return self.usuario.nome
        return self.telegram_nome or "Telegram"

    @property
    def telefone_cliente(self):
        if self.usuario:
            return self.usuario.telefone
        return self.telegram_telefone or "—"


class Contato(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    telefone = db.Column(db.String(20))
    mensagem = db.Column(db.Text, nullable=False)
    lido = db.Column(db.Boolean, default=False)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)
