"""Hifenização de fim de linha: decide se o hífen no fim de uma linha é do vocábulo («pré-requisitos») ou só da
quebra de linha («opera-» / «ção»), para que a mesma palavra quebrada numa versão e inteira na outra não vire
diferença.
"""
import re


def nucleo(token):
    """A palavra sem a pontuação das pontas e em minúsculas, que é como o vocabulário a registra.

    Parâmetros:
        token: uma palavra do texto, com a pontuação que a acompanha («responsáveis,»).
    """
    return re.sub(r"^\W+|\W+$", "", token).casefold()


def vocabulario(tokens):
    """O conjunto das palavras (por `nucleo`) de uma lista de tokens.

    Parâmetros:
        tokens: as palavras do texto que NÃO foram quebradas no fim da linha: delas se sabe como a palavra se
            escreve de fato.
    """
    return {nucleo(t) for t in tokens}


def escolhe(com_hifen, sem_hifen, vocab):
    """Escolhe a grafia de uma palavra que foi quebrada com hífen no fim da linha.

    Mantém o hífen só se a palavra com hífen aparece inteira em outro ponto do texto (é um hífen do vocábulo,
    como em «pré-requisitos»). Senão o hífen é da quebra de linha e a palavra volta inteira.

    Parâmetros:
        com_hifen: a palavra como saiu do PDF, com o hífen («opera-ção»).
        sem_hifen: a mesma palavra sem o hífen («operação»).
        vocab: palavras do texto que não foram quebradas (veja `vocabulario`).

    Devolve:
        `com_hifen` ou `sem_hifen`.
    """
    return com_hifen if nucleo(com_hifen) in vocab else sem_hifen
