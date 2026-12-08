const mensagens = document.getElementById("mensagens");
const statusChat = document.getElementById("status");
const formulario = document.getElementById("form-mensagem");
const campoTexto = document.getElementById("texto");
const botaoEnviar = document.getElementById("enviar");
const botaoEncerrar = document.getElementById("encerrar");
const avaliacao = document.getElementById("avaliacao");

const meuPapel = document.body.dataset.papel;

let ultimaMensagem = 0;
let conversaAtiva = false;
let finalizada = false;
let buscandoEstado = false;

function adicionarMensagem(mensagem) {
    // Impede que a mensagem seja duplicada na tela
    if (document.getElementById("msg-" + mensagem.id)) {
        return; 
    }

    const elemento = document.createElement("div");
    elemento.id = "msg-" + mensagem.id;
    elemento.classList.add("mensagem");

    if (mensagem.autor === "sistema") {
        elemento.classList.add("sistema");
    } else if (mensagem.autor === meuPapel) {
        elemento.classList.add("minha");
    } else {
        elemento.classList.add("outra");
    }

    const autor = document.createElement("span");
    autor.classList.add("autor");

    if (mensagem.autor === "sistema") {
        autor.textContent = "Sistema";
    } else if (mensagem.autor === meuPapel) {
        autor.textContent = "Você";
    } else {
        const nomeFormatado = mensagem.autor.charAt(0).toUpperCase() + mensagem.autor.slice(1);
        autor.textContent = nomeFormatado;
    }

    const texto = document.createElement("div");
    texto.classList.add("texto");
    texto.textContent = mensagem.texto;

    elemento.appendChild(autor);
    elemento.appendChild(texto);

    mensagens.appendChild(elemento);
    mensagens.scrollTop = mensagens.scrollHeight;
}

async function verificarEstado() {
    if (finalizada || buscandoEstado) return;
    
    buscandoEstado = true;

    try {
        const resposta = await fetch(
            `/api/estado?depois=${ultimaMensagem}`,
            { cache: "no-store" }
        );

        const dados = await resposta.json();

        if (dados.status === "aguardando") {
            statusChat.textContent = "Aguardando participante disponível...";
            return;
        }

        if (dados.status === "ativa") {
            if (!conversaAtiva) {
                conversaAtiva = true;
                statusChat.textContent = "Conversa conectada!";
                campoTexto.disabled = false;
                botaoEnviar.disabled = false;

                const inicial = document.getElementById("mensagem-inicial");
                if (inicial) inicial.remove();
            }

            dados.mensagens.forEach(mensagem => {
                adicionarMensagem(mensagem);
                ultimaMensagem = Math.max(ultimaMensagem, mensagem.id);
            });

            return;
        }

        if (dados.status === "encerrada") {
            finalizarInterface("A conversa foi encerrada.");
            return;
        }

        if (dados.status === "expirada") {
            finalizarInterface("Sua sessão expirou. Volte ao início para participar novamente.");
        }

    } catch (erro) {
        statusChat.textContent = "Não foi possível atualizar a conversa. Tentando novamente...";
    } finally {
        buscandoEstado = false;
    }
}

formulario.addEventListener("submit", async function(evento) {
    evento.preventDefault();

    const texto = campoTexto.value.trim();
    if (!texto || !conversaAtiva || finalizada) return;

    botaoEnviar.disabled = true;

    try {
        const resposta = await fetch("/api/enviar", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ texto })
        });

        const dados = await resposta.json();

        if (!resposta.ok) {
            alert(dados.erro || "Não foi possível enviar a mensagem.");
            if (dados.encerrada) finalizarInterface("A conversa foi encerrada.");
            return;
        }

        campoTexto.value = "";

        // A mensagem de risco agora é salva no banco e puxada automaticamente
        await verificarEstado();

    } catch (erro) {
        alert("Erro ao enviar a mensagem. Tente novamente.");
    } finally {
        if (!finalizada && conversaAtiva) botaoEnviar.disabled = false;
    }
});

function finalizarInterface(mensagem) {
    finalizada = true;
    conversaAtiva = false;
    statusChat.textContent = mensagem;
    campoTexto.disabled = true;
    botaoEnviar.disabled = true;
    botaoEncerrar.disabled = true;
    avaliacao.hidden = false;
}

botaoEncerrar.addEventListener("click", async function() {
    const confirmar = confirm("Tem certeza de que deseja encerrar a conversa?");
    if (!confirmar || finalizada) return;

    botaoEncerrar.disabled = true;

    try {
        await fetch("/api/encerrar", { method: "POST" });
        finalizarInterface("Você encerrou a conversa.");
    } catch (erro) {
        alert("Não foi possível encerrar a conversa.");
        botaoEncerrar.disabled = false;
    }
});

avaliacao.querySelectorAll("button").forEach(botao => {
    botao.addEventListener("click", async function() {
        const ajudou = botao.dataset.ajudou === "true";
        try {
            await fetch("/api/avaliar", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ ajudou })
            });
            avaliacao.innerHTML = "<h2>Obrigado pela sua avaliação!</h2><p>Sua opinião é importante para o projeto.</p>";
        } catch (erro) {
            alert("Não foi possível registrar sua avaliação.");
        }
    });
});

verificarEstado();
setInterval(verificarEstado, 1500);

// Verifica a conversa a cada 1,5 segundo.
verificarEstado();
setInterval(verificarEstado, 1500);

// AVISA O SERVIDOR QUANDO A ABA FOR FECHADA
window.addEventListener('beforeunload', function () {
    navigator.sendBeacon('/api/encerrar');
});