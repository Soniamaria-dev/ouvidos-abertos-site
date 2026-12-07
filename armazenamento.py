import os
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken


# --------------------------------------------------
# CONFIGURAÇÕES
# --------------------------------------------------

PASTA_PROJETO = Path(__file__).resolve().parent
CAMINHO_BANCO = PASTA_PROJETO / "banco.db"

CHAVE = os.environ.get("OUVIDOS_CHAVE_FERNET")

if not CHAVE:
    raise RuntimeError(
        "A variável OUVIDOS_CHAVE_FERNET não foi configurada."
    )

try:
    FERNET = Fernet(CHAVE.encode())
except Exception as erro:
    raise RuntimeError("A chave de criptografia é inválida.") from erro


# --------------------------------------------------
# CONEXÃO COM O BANCO
# --------------------------------------------------

def conectar():
    conexao = sqlite3.connect(CAMINHO_BANCO, timeout=10)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


# --------------------------------------------------
# CRIAÇÃO DAS TABELAS
# --------------------------------------------------

def inicializar_banco():
    with conectar() as banco:
        banco.executescript("""
            CREATE TABLE IF NOT EXISTS conversas (
                id TEXT PRIMARY KEY,
                status TEXT NOT NULL DEFAULT 'ativa',
                criada_em TEXT NOT NULL,
                encerrada_em TEXT
            );

            CREATE TABLE IF NOT EXISTS participantes (
                id TEXT PRIMARY KEY,
                papel TEXT NOT NULL,
                conversa_id TEXT,
                criado_em TEXT NOT NULL,
                FOREIGN KEY (conversa_id)
                    REFERENCES conversas(id)
            );

            CREATE TABLE IF NOT EXISTS mensagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversa_id TEXT NOT NULL,
                participante_id TEXT NOT NULL,
                conteudo TEXT NOT NULL,
                criada_em TEXT NOT NULL,
                FOREIGN KEY (conversa_id)
                    REFERENCES conversas(id),
                FOREIGN KEY (participante_id)
                    REFERENCES participantes(id)
            );

            CREATE TABLE IF NOT EXISTS avaliacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversa_id TEXT NOT NULL,
                ajudou INTEGER NOT NULL,
                criada_em TEXT NOT NULL,
                FOREIGN KEY (conversa_id)
                    REFERENCES conversas(id)
            );

            CREATE INDEX IF NOT EXISTS idx_participantes_fila
            ON participantes(papel, criado_em);

            CREATE INDEX IF NOT EXISTS idx_mensagens_conversa
            ON mensagens(conversa_id, id);
        """)


# --------------------------------------------------
# ENTRADA NA FILA E PAREAMENTO
# --------------------------------------------------

def entrar_fila(papel):
    if papel not in ("estudante", "ouvinte"):
        raise ValueError("Papel inválido.")

    participante_id = str(uuid.uuid4())
    agora = datetime.now(timezone.utc).isoformat()

    banco = conectar()

    try:
        banco.execute("BEGIN IMMEDIATE")

        outro_papel = (
            "ouvinte" if papel == "estudante" else "estudante"
        )

        aguardando = banco.execute("""
            SELECT id
            FROM participantes
            WHERE papel = ?
              AND conversa_id IS NULL
            ORDER BY criado_em ASC
            LIMIT 1
        """, (outro_papel,)).fetchone()

        if aguardando:
            conversa_id = str(uuid.uuid4())

            banco.execute("""
                INSERT INTO conversas (id, status, criada_em)
                VALUES (?, 'ativa', ?)
            """, (conversa_id, agora))

            banco.execute("""
                INSERT INTO participantes
                    (id, papel, conversa_id, criado_em)
                VALUES (?, ?, ?, ?)
            """, (participante_id, papel, conversa_id, agora))

            banco.execute("""
                UPDATE participantes
                SET conversa_id = ?
                WHERE id = ?
            """, (conversa_id, aguardando["id"]))

            # ADICIONA O PARTICIPANTE "SISTEMA" NA CONVERSA
            banco.execute("""
                INSERT INTO participantes
                    (id, papel, conversa_id, criado_em)
                VALUES ('sistema', 'sistema', ?, ?)
            """, (conversa_id, agora))

            banco.commit()

            return {
                "participante_id": participante_id,
                "conversa_id": conversa_id,
                "status": "ativa"
            }

        banco.execute("""
            INSERT INTO participantes
                (id, papel, conversa_id, criado_em)
            VALUES (?, ?, NULL, ?)
        """, (participante_id, papel, agora))

        banco.commit()

        return {
            "participante_id": participante_id,
            "conversa_id": None,
            "status": "aguardando"
        }

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()


# --------------------------------------------------
# CONSULTAR PARTICIPANTE
# --------------------------------------------------

def obter_participante(participante_id):
    with conectar() as banco:
        participante = banco.execute("""
            SELECT id, papel, conversa_id
            FROM participantes
            WHERE id = ?
        """, (participante_id,)).fetchone()

        return dict(participante) if participante else None


# --------------------------------------------------
# SALVAR MENSAGEM CRIPTOGRAFADA
# --------------------------------------------------

def salvar_mensagem(conversa_id, participante_id, texto):
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("A mensagem não pode estar vazia.")

    texto = texto.strip()

    if len(texto) > 2000:
        raise ValueError("A mensagem ultrapassa o limite permitido.")

    agora = datetime.now(timezone.utc).isoformat()
    mensagem_criptografada = FERNET.encrypt(
        texto.encode("utf-8")
    ).decode("utf-8")

    with conectar() as banco:
        participante = banco.execute("""
            SELECT id
            FROM participantes
            WHERE id = ? AND conversa_id = ?
        """, (participante_id, conversa_id)).fetchone()

        conversa = banco.execute("""
            SELECT id
            FROM conversas
            WHERE id = ? AND status = 'ativa'
        """, (conversa_id,)).fetchone()

        if not participante or not conversa:
            raise ValueError("Participante ou conversa inválida.")

        cursor = banco.execute("""
            INSERT INTO mensagens
                (conversa_id, participante_id, conteudo, criada_em)
            VALUES (?, ?, ?, ?)
        """, (
            conversa_id,
            participante_id,
            mensagem_criptografada,
            agora
        ))

        return cursor.lastrowid


# --------------------------------------------------
# RECUPERAR MENSAGENS
# --------------------------------------------------

def obter_mensagens(conversa_id, participante_id, depois_de=0):
    with conectar() as banco:
        conversa = banco.execute("""
            SELECT id
            FROM conversas
            WHERE id = ? AND status = 'ativa'
        """, (conversa_id,)).fetchone()

        if not conversa:
            raise ValueError("Acesso à conversa não permitido.")

        mensagens = banco.execute("""
            SELECT
                mensagens.id,
                mensagens.participante_id,
                mensagens.conteudo,
                CASE 
                    WHEN mensagens.participante_id = 'sistema' THEN 'sistema'
                    ELSE participantes.papel 
                END AS autor
            FROM mensagens
            LEFT JOIN participantes 
                ON participantes.id = mensagens.participante_id
            WHERE mensagens.conversa_id = ?
              AND mensagens.id > ?
            ORDER BY mensagens.id ASC
        """, (conversa_id, depois_de)).fetchall()

        resultado = []

        for mensagem in mensagens:
            try:
                texto = FERNET.decrypt(
                    mensagem["conteudo"].encode("utf-8")
                ).decode("utf-8")
            except InvalidToken:
                raise RuntimeError(
                    "Não foi possível descriptografar uma mensagem."
                )

            resultado.append({
                "id": mensagem["id"],
                "autor": mensagem["autor"],
                "texto": texto
            })

        return resultado


# --------------------------------------------------
# ENCERRAR CONVERSA E APAGAR MENSAGENS
# --------------------------------------------------

def encerrar_conversa(conversa_id):
    agora = datetime.now(timezone.utc).isoformat()

    banco = conectar()

    try:
        banco.execute("BEGIN IMMEDIATE")

        conversa = banco.execute("""
            SELECT id
            FROM conversas
            WHERE id = ? AND status = 'ativa'
        """, (conversa_id,)).fetchone()

        if not conversa:
            banco.rollback()
            return False

        banco.execute("""
            DELETE FROM mensagens
            WHERE conversa_id = ?
        """, (conversa_id,))

        banco.execute("""
            DELETE FROM participantes
            WHERE conversa_id = ?
        """, (conversa_id,))

        banco.execute("""
            UPDATE conversas
            SET status = 'encerrada', encerrada_em = ?
            WHERE id = ?
        """, (agora, conversa_id))

        banco.commit()
        return True

    except Exception:
        banco.rollback()
        raise

    finally:
        banco.close()


# --------------------------------------------------
# REGISTRAR AVALIAÇÃO
# --------------------------------------------------

def registrar_avaliacao(conversa_id, ajudou):
    if ajudou not in (True, False, 0, 1):
        raise ValueError("Avaliação inválida.")

    agora = datetime.now(timezone.utc).isoformat()

    with conectar() as banco:
        conversa = banco.execute("""
            SELECT id
            FROM conversas
            WHERE id = ? AND status = 'encerrada'
        """, (conversa_id,)).fetchone()

        if not conversa:
            raise ValueError("Conversa encerrada não encontrada.")

        banco.execute("""
            INSERT INTO avaliacoes
                (conversa_id, ajudou, criada_em)
            VALUES (?, ?, ?)
        """, (conversa_id, int(ajudou), agora))


# Cria as tabelas automaticamente ao importar o módulo.
inicializar_banco()