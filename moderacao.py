
import re
import unicodedata

CVV_TEXTO = (
    "Percebemos que você pode estar passando por um momento difícil. "
    "Você não precisa enfrentar isso sozinho. Procure um adulto de confiança "
    "ou alguém preparado para ajudar. No Brasil, o CVV atende pelo telefone 188."
)

PALAVRAS_OFENSIVAS = {
    "idiota",
    "burro",
    "imbecil",
    "estupido",
    "otario",
    "babaca",
    "desgracado",
}

SINAIS_DE_URGENCIA = {
    "estou em perigo",
    "preciso de ajuda urgente",
    "preciso de ajuda agora",
    "nao estou seguro",
    "nao me sinto seguro",
    "quero morrer",
    "acabar com a minha vida",
    "tirar a minha vida",
    "nao quero mais viver",
    "desaparecer para sempre",
    "me machucar",
    "nao aguento mais"
}


def normalizar(texto):
    texto = texto.lower().strip()

    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        caractere for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )

    return re.sub(r"\s+", " ", texto)


def analisar(texto):
    texto = normalizar(texto)

    palavras = set(re.findall(r"\b\w+\b", texto))

    abuso = any(
        palavra in palavras
        for palavra in PALAVRAS_OFENSIVAS
    )

    risco = any(
        sinal in texto
        for sinal in SINAIS_DE_URGENCIA
    )

    return {
        "abuso": abuso,
        "risco": risco
    }
