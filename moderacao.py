import re
import unicodedata

CVV_TEXTO = (
    "Percebemos que você pode estar passando por um momento difícil. "
    "Você não precisa enfrentar isso sozinho. Procure um adulto de confiança "
    "ou alguém preparado para ajudar. No Brasil, o CVV atende pelo telefone 188 "
    "ou pelo chat em cvv.org.br."
)

# LISTA EXPANDIDA DE PALAVRAS OFENSIVAS (sem acentos, pois a função normalizar remove)
PALAVRAS_OFENSIVAS = {
    # Xingamentos gerais / Capacidade cognitiva
    "idiota", "burro", "burra", "imbecil", "estupido", "estupida", "otario", "otaria",
    "babaca", "desgracado", "desgracada", "lixo", "inutil", "retardado", "retardada",
    "mongol", "mongoloide", "demente", "tapado", "tapada", "lerdo", "lerda", "panaca",
    "anta", "jumento", "jumenta", "cabeçudo", "cabeçuda", "burro de carga", "trouxa",
    
    # Defeitos físicos / Aparência (Bullying)
    "feio", "feia", "gordo", "gorda", "baleia", "magrelo", "magrela", "caveira",
    "cabeçudo", "quatro-olhos", "cegueta", "surdo", "surda", "mudo", "muda",
    "aleijado", "aleijada", "defeituoso", "defeituosa", "nanico", "nanica",
    
    # Palavrões e baixaria geral
    "merda", "bosta", "porra", "caralho", "foda", "foder", "fodase", "fodido", "fodida",
    "puta", "puto", "putaria", "puto", "piranha", "vagabunda", "vagabundo", "vadia", "vadio",
    "prostituta", "prostituto", "safada", "safado", "cadela", "cachorra", "cachorro",
    "corno", "corna", "chifrudo", "chifruda", "escroto", "escrota", "arrombado", "arrombada",
    "fdp", "pqp", "vsf", "vtnc", "krl", "caralho", "cacete", "bosta", "cuzão"
    
    # Cunho sexual / Órgãos reprodutores (usados como insulto)
    "cu", "buceta", "xoxota", "perereca", "penis", "pinto", "rola", "pau", "testiculo",
    "saco", "bolas", "boquete", "punheta", "siririca", "trepada", "transar", "trepar",
    "orgia", "prostituicao", "tarado", "tarada", "pedofilo", "pedofila", "estuprador",
    "estupradora", "abuso sexual", "assediador", "assediadora",
    
    # Homofobia / Preconceito (Discurso de ódio)
    "viado", "viadao", "viadinho", "bicha", "bichinha", "boiola", "traveco",
    "sapatao", "sapatona", "caminhoneira", "marica", "maricas",
    
    # Racismo / Classismo / Xenofobia
    "macaco", "macaca", "crioulo", "crioula", "preto de alma", "favelado", "favelada",
    "pobre de merda", "lixo humano", "lixo da sociedade", "retirante", "analfabeto",
    "analfabeta", "nordestino burro", "nordestino lixo", "baiano preguiçoso",
    
    # Termos de violência / ameaça (que não são de risco próprio, mas risco ao outro)
    "vou te matar", "vou te bater", "vou te pegar", "vou te quebrar", "sua morte",
    "te matar", "te bater", "te quebrar", "te destruir", "morre", "morra", "se mata", "bebe veneno"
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
    "me cortar",
    "vou me matar",
    "tomei remedio",
    "tomei veneno",
    "vou tomar veneno",
    "pular da ponte",
    "cortar os pulsos"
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

    # Separa as palavras para checar o abuso
    # Usamos \b para garantir que estamos pegando a palavra inteira (ex: "cu" não pega "curioso")
    palavras = set(re.findall(r"\b\w+\b", texto_normalizado))

    abuso = any(
        palavra in palavras
        for palavra in PALAVRAS_OFENSIVAS
    )

    # Para os termos de violência e risco, verificamos se a frase está contida no texto
    # porque alguns termos como "vou te matar" são compostos por mais de uma palavra
    for termo in PALAVRAS_OFENSIVAS:
        if " " in termo and termo in texto_normalizado:
            abuso = True
            break

    # Checa se alguma frase de urgência está DENTRO do texto
    risco = any(
        sinal in texto_normalizado
        for sinal in SINAIS_DE_URGENCIA
    )

    return {
        "abuso": abuso,
        "risco": risco
    }