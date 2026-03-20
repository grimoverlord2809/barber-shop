document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('formAgendar');
    const msgDiv = document.getElementById('msgAgendamento');

    if (!form) return;

    const inputData = document.getElementById('data');
    const selectBarbeiro = document.getElementById('barbeiro_id');
    const selectHora = document.getElementById('hora');

    const TODOS_HORARIOS = [
        '08:00','08:30','09:00','09:30','10:00','10:30','11:00','11:30',
        '13:00','13:30','14:00','14:30','15:00','15:30','16:00','16:30','17:00','17:30','18:00'
    ];

    // Define a data mínima como hoje
    if (inputData) {
        const hoje = new Date().toISOString().split('T')[0];
        inputData.setAttribute('min', hoje);
    }

    // Carregar horários disponíveis quando barbeiro ou data mudam
    async function carregarHorarios() {
        const barbeiroId = selectBarbeiro ? selectBarbeiro.value : '';
        const data = inputData ? inputData.value : '';

        if (!barbeiroId || !data) {
            resetHorarios();
            return;
        }

        // Validar domingo
        const dt = new Date(data + 'T12:00:00');
        if (dt.getDay() === 0) {
            selectHora.innerHTML = '<option value="">Domingo - não atendemos</option>';
            return;
        }

        try {
            const resp = await fetch(`/api/horarios-ocupados?barbeiro_id=${barbeiroId}&data=${data}`);
            const ocupados = await resp.json();

            selectHora.innerHTML = '<option value="">Escolha o horário</option>';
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
                selectHora.appendChild(opt);
            });
        } catch {
            selectHora.innerHTML = '<option value="">Erro ao carregar horários</option>';
        }
    }

    function resetHorarios() {
        if (selectHora) {
            selectHora.innerHTML = '<option value="">Selecione barbeiro e data primeiro</option>';
        }
    }

    if (selectBarbeiro) selectBarbeiro.addEventListener('change', carregarHorarios);
    if (inputData) inputData.addEventListener('change', carregarHorarios);

    // Inicializar com placeholder
    resetHorarios();

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        msgDiv.style.display = 'none';

        const dados = {
            servico_id: parseInt(form.servico_id.value),
            barbeiro_id: parseInt(form.barbeiro_id.value),
            data: form.data.value,
            hora: form.hora.value,
        };

        try {
            const resp = await fetch('/api/agendar', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(dados),
            });

            const resultado = await resp.json();

            msgDiv.style.display = 'block';
            if (resp.ok) {
                msgDiv.className = 'msg-feedback msg-sucesso';
                msgDiv.textContent = resultado.mensagem;
                form.reset();
                resetHorarios();
                
                // Redirecionar para meus agendamentos após 2 segundos
                setTimeout(() => {
                    window.location.href = '/meus-agendamentos';
                }, 2000);
            } else {
                msgDiv.className = 'msg-feedback msg-erro';
                msgDiv.textContent = resultado.erro;
            }
        } catch (err) {
            msgDiv.style.display = 'block';
            msgDiv.className = 'msg-feedback msg-erro';
            msgDiv.textContent = 'Erro de conexão. Tente novamente.';
        }

        // Esconde mensagem após 5s
        setTimeout(() => {
            msgDiv.style.display = 'none';
        }, 5000);
    });
});
