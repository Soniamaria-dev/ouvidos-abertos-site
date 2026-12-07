import re
import unicodedata

CVV_TEXTO = (
    "Percebemos que você pode estar passando por um momento difícil. "
    "Você não precisa enfrentar isso sozinho. Procure um adulto de confiança "
    "ou alguém preparado para ajudar. No Brasil, o CVV atende pelo telefone 188 "
    "ou pelo chat em cvv.org.br."
)

PALAVRAS_OFENSIVAS = {
    "idiota",
    "burro",
    "burra",
    "imbecil",
    "estupido",
    "estupida",
    "otario",
    "otaria",
    "babaca",
    "desgracado",
    "desgracada",
    "lixo",
    "inutil",
}

SINAIS_DE_URGENCIA = {
    "estou em perigo",
    "preciso de ajuda urgente",
    "preciso de ajuda agora",
    "nao estou seguro",
    "nao me sinto seguro",
    "suicidio",
    "me matar",
    "quero morrer",
    "acabar com a minha vida",
    "tirar a minha vida",
    "nao quero mais viver",
    "desaparecer para sempre",
    "me machucar",
    "nao aguento mais",
    "morrer",
    "me cortar"
}


def normalizar(texto):
    texto = texto.lower().strip()

    # Remove acentos
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        caractere for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )

    # Remove espaços extras
    return re.sub(r"\s+", " ", texto)


def analisar(texto):
    texto_normalizado = normalizar(texto)

    # Separa as palavras para checar o abuso (evita achar "burro" dentro de "socorro")
    palavras = set(re.findall(r"\b\w+\b", texto_normalizado))

    abuso = any(
        palavra in palavras
        for palavra in PALAVRAS_OFENSIVAS
    )

    # Checa se alguma frase de urgência está DENTRO do texto
    risco = any(
        sinal in texto_normalizado
        for sinal in SINAIS_DE_URGENCIA
    )

    return {
        "abuso": abuso,
        "risco": risco
    }