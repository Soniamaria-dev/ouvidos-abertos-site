# Ouvidos Abertos — Rede Anônima de Apoio Emocional (MVP)

Hackathon · IFPI Campus Piripiri · Python (Flask) · SQLite em memória.

## Como executar
```bash
pip install -r requirements.txt
python app.py            # abre em http://127.0.0.1:5000
python testes.py         # testes automatizados
```
Para testar o chat sozinho, abra o site em **dois navegadores (ou uma aba anônima)**:
um como *Estudante* e outro como *Ouvinte*. O pareamento é automático.

## Mapa dos requisitos
| Requisito | Onde está |
|---|---|
| 3.1 Anonimato + ID temporário | `armazenamento.criar_participante` (UUID4); nenhuma coluna de dado pessoal |
| 3.2 Estudante / Ouvinte + mensagens | `app.py` (`/entrar`, `/api/enviar`, `/api/estado`), `templates/sala.html`, `static/sala.js` |
| 3.3 Bloqueio de abuso | `moderacao.analisar()["abuso"]` → HTTP 422, texto **não é gravado**; 3 avisos encerram a conversa |
| 3.3 Alerta de risco + CVV 188 / cvv.org.br | `moderacao.analisar()["risco"]` → modal imediato ao remetente + mensagem do sistema para ambos |
| 3.4 Armazenamento temporário + encerramento | SQLite `:memory:`; `armazenamento.encerrar_sessao()` apaga o histórico; `faxina()` limpa por ausência/inatividade |
| 4 Fila de pareamento | `armazenamento.parear()` (FIFO por papel oposto) |
| 4 Criptografia | Mensagens cifradas em repouso com Fernet (chave só na RAM) |
| 4 Avaliação anônima | `/api/avaliar` guarda apenas contadores agregados |

## Decisões de privacidade
- O cookie de sessão guarda só o UUID aleatório; a chave secreta é gerada a cada execução.
- Nada vai para disco; ao parar o servidor, tudo some.
- Ao fechar a aba sem encerrar, o servidor detecta a ausência (45 s) e apaga a conversa.
- Mensagens bloqueadas por ofensa nunca são armazenadas nem registradas em log.