async function atualizarStatus(id, novoStatus) {
    try {
        const resp = await fetch(`/api/agendamentos/${id}/status`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: novoStatus }),
        });

        if (resp.ok) {
            location.reload();
        } else {
            const data = await resp.json();
            alert(data.erro || 'Erro ao atualizar status');
        }
    } catch {
        alert('Erro de conexão');
    }
}

/* ── Modais ── */
function abrirModalServico(id, nome, desc, preco, duracao, ativo) {
    document.getElementById('formEditarServico').action = `/admin/servico/${id}/editar`;
    document.getElementById('editServicoNome').value = nome;
    document.getElementById('editServicoDesc').value = desc;
    document.getElementById('editServicoPreco').value = preco;
    document.getElementById('editServicoDuracao').value = duracao;
    document.getElementById('editServicoAtivo').checked = ativo;
    document.getElementById('modalServico').classList.add('open');
}

function abrirModalBarbeiro(id, nome, esp, ativo) {
    document.getElementById('formEditarBarbeiro').action = `/admin/barbeiro/${id}/editar`;
    document.getElementById('editBarbeiroNome').value = nome;
    document.getElementById('editBarbeiroEsp').value = esp;
    document.getElementById('editBarbeiroAtivo').checked = ativo;
    document.getElementById('modalBarbeiro').classList.add('open');
}

function fecharModal(modalId) {
    document.getElementById(modalId).classList.remove('open');
}

/* Fechar modal ao clicar no overlay */
document.querySelectorAll('.modal-overlay').forEach(el => {
    el.addEventListener('click', e => {
        if (e.target === el) el.classList.remove('open');
    });
});


/* ── Criar Agendamento (Admin) ── */

const TODOS_HORARIOS = [
    '08:00','08:30','09:00','09:30','10:00','10:30','11:00','11:30',
    '13:00','13:30','14:00','14:30','15:00','15:30','16:00','16:30','17:00','17:30','18:00'
];

function abrirModalCriarAgendamento() {
    const dataInput = document.getElementById('criarAgData');
    const hoje = new Date().toISOString().split('T')[0];
    dataInput.setAttribute('min', hoje);
    dataInput.value = '';
    document.getElementById('criarAgCliente').value = '';
    document.getElementById('criarAgBarbeiro').value = '';
    document.getElementById('criarAgServico').value = '';
    const horaSelect = document.getElementById('criarAgHora');
    horaSelect.innerHTML = '<option value="">Selecione barbeiro e data</option>';
    document.getElementById('msgCriarAg').style.display = 'none';
    document.getElementById('modalCriarAgendamento').classList.add('open');
}

async function carregarHorariosAdmin() {
    const barbeiroId = document.getElementById('criarAgBarbeiro').value;
    const data = document.getElementById('criarAgData').value;
    const horaSelect = document.getElementById('criarAgHora');

    if (!barbeiroId || !data) {
        horaSelect.innerHTML = '<option value="">Selecione barbeiro e data</option>';
        return;
    }

    // Validar domingo
    const dt = new Date(data + 'T12:00:00');
    if (dt.getDay() === 0) {
        horaSelect.innerHTML = '<option value="">Domingo - não atendemos</option>';
        return;
    }

    try {
        const resp = await fetch(`/api/horarios-ocupados?barbeiro_id=${barbeiroId}&data=${data}`);
        const ocupados = await resp.json();

        horaSelect.innerHTML = '<option value="">Escolha o horário</option>';
        TODOS_HORARIOS.forEach(h => {
            const opt = document.createElement('option');
            opt.value = h;
            if (ocupados.includes(h)) {
                opt.textContent = `${h} — OCUPADO`;
                opt.disabled = true;
                opt.style.color = '#888';
            } else {
                opt.textContent = h;
            }
            horaSelect.appendChild(opt);
        });
    } catch {
        horaSelect.innerHTML = '<option value="">Erro ao carregar horários</option>';
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const criarAgBarbeiro = document.getElementById('criarAgBarbeiro');
    const criarAgData = document.getElementById('criarAgData');
    if (criarAgBarbeiro) criarAgBarbeiro.addEventListener('change', carregarHorariosAdmin);
    if (criarAgData) criarAgData.addEventListener('change', carregarHorariosAdmin);

    const formCriar = document.getElementById('formCriarAgendamento');
    if (formCriar) {
        formCriar.addEventListener('submit', async (e) => {
            e.preventDefault();
            const msgDiv = document.getElementById('msgCriarAg');

            const dados = {
                cliente_id: parseInt(document.getElementById('criarAgCliente').value),
                barbeiro_id: parseInt(document.getElementById('criarAgBarbeiro').value),
                servico_id: parseInt(document.getElementById('criarAgServico').value),
                data: document.getElementById('criarAgData').value,
                hora: document.getElementById('criarAgHora').value,
            };

            try {
                const resp = await fetch('/api/admin/agendar', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(dados),
                });
                const resultado = await resp.json();

                msgDiv.style.display = 'block';
                if (resp.ok) {
                    msgDiv.className = 'msg-feedback msg-sucesso';
                    msgDiv.textContent = resultado.mensagem;
                    setTimeout(() => location.reload(), 1500);
                } else {
                    msgDiv.className = 'msg-feedback msg-erro';
                    msgDiv.textContent = resultado.erro;
                }
            } catch {
                msgDiv.style.display = 'block';
                msgDiv.className = 'msg-feedback msg-erro';
                msgDiv.textContent = 'Erro de conexão.';
            }
        });
    }
});
