"""Ouvidos Abertos - Servidor Flask"""

import os
import secrets

from flask import (
    Flask, jsonify, redirect, render_template,
    request, session, url_for
)

import armazenamento as db
import moderacao

app = Flask(__name__)
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY", secrets.token_hex(32)
)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)

MAX_CARACTERES = 1000
MAX_ADVERTENCIAS = 3


def _eu():
    pid = session.get("pid")
    return db.obter_participante(pid) if pid else None


@app.after_request
def sem_cache(resp):
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/")
def inicio():
    return """
    <h1>Ouvidos Abertos</h1>
    <p>Servidor Flask funcionando!</p>
    """


@app.post("/entrar")
def entrar():
    papel = request.form.get("papel")

    if papel not in ("estudante", "ouvinte"):
        return redirect("/")

    resultado = db.entrar_fila(papel)

    session.clear()
    session["pid"] = resultado["participante_id"]
    session["avisos"] = 0

    return redirect(url_for("sala"))


@app.route("/sala")
def sala():
    eu = _eu()

    if not eu:
        return redirect("/")

    return render_template(
        "sala.html",
        papel=eu["papel"],
        apelido=eu["id"][:6].upper(),
        max_caracteres=MAX_CARACTERES
    )


@app.route("/privacidade")
def privacidade():
    return render_template("privacidade.html")


@app.get("/api/estado")
def api_estado():
    eu = _eu()

    if not eu:
        return jsonify(status="expirada")

    # ATUALIZA O BATIMENTO CARDÍACO DO USUÁRIO
    db.atualizar_acesso(eu["id"])

    conversa_id = eu["conversa_id"]

    if not conversa_id:
        return jsonify(status="aguardando")

    mensagens = db.obter_mensagens(
        conversa_id,
        eu["id"],
        request.args.get("depois", 0, type=int)
    )

    return jsonify(
        status="ativa",
        mensagens=mensagens
    )


@app.post("/api/enviar")
def api_enviar():
    eu = _eu()

    if not eu or not eu["conversa_id"]:
        return jsonify(erro="Você ainda não está em uma conversa."), 400

    dados = request.get_json(silent=True) or {}
    texto = dados.get("texto", "")

    if not isinstance(texto, str) or not texto.strip():
        return jsonify(erro="Mensagem vazia."), 400

    texto = texto.strip()

    if len(texto) > MAX_CARACTERES:
        return jsonify(erro="Mensagem muito longa."), 400

    analise = moderacao.analisar(texto)

    if analise["abuso"]:
        avisos = session.get("avisos", 0) + 1
        session["avisos"] = avisos

        if avisos >= MAX_ADVERTENCIAS:
            conversa_id = eu["conversa_id"]
            db.encerrar_conversa(conversa_id)
            session["avaliar_conversa"] = conversa_id
            session.pop("pid", None)

            return jsonify(
                erro="Conversa encerrada após mensagens ofensivas repetidas.",
                encerrada=True
            ), 422

        return jsonify(
            erro=f"Mensagem bloqueada. Aviso {avisos}/{MAX_ADVERTENCIAS}."
        ), 422

    db.salvar_mensagem(
        eu["conversa_id"],
        eu["id"],
        texto
    )

    if analise["risco"]:
        # Salva o aviso do CVV no banco como mensagem do sistema
        db.salvar_mensagem(
            eu["conversa_id"], 
            "sistema", 
            "⚠️ " + moderacao.CVV_TEXTO
        )

    return jsonify(ok=True)


@app.post("/api/encerrar")
def api_encerrar():
    eu = _eu()

    if eu and eu["conversa_id"]:
        conversa_id = eu["conversa_id"]
        db.encerrar_conversa(conversa_id)
        session["avaliar_conversa"] = conversa_id

    session.pop("pid", None)
    session.pop("avisos", None)

    return jsonify(ok=True)


@app.post("/api/avaliar")
def api_avaliar():
    dados = request.get_json(silent=True) or {}
    conversa_id = session.get("avaliar_conversa")

    if conversa_id and "ajudou" in dados:
        db.registrar_avaliacao(
            conversa_id,
            bool(dados["ajudou"])
        )
        session.pop("avaliar_conversa", None)

    return jsonify(ok=True)


@app.get("/api/avaliacoes")
def api_avaliacoes():
    return jsonify({
        "mensagem": "As avaliações são registradas anonimamente."
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False,
        threaded=True
    )