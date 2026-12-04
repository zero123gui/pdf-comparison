"""Palavras quebradas no fim da linha e espaços soltos no PDF não podem virar diferença falsa."""
import re
import tempfile
import unittest
from pathlib import Path

from pdfdiff import hifenizacao
from pdfdiff.extracao import extrai_linhas
from pdfdiff.paragrafos import resolve_hifenizacao
from tests.pdfs import compara_pdfs, pdf_com_conteudo, pdf_simples


def _paragrafo(tokens, quebras=None):
    return {"tokens": list(tokens), "chave": " ".join(tokens), "quebras": quebras or {}}


class TestEscolhaDoHifen(unittest.TestCase):
    def test_hifen_so_fica_se_a_palavra_com_hifen_existe_inteira_no_texto(self):
        vocab = hifenizacao.vocabulario(["Os", "pré-requisitos", "foram"])
        self.assertEqual(hifenizacao.escolhe("pré-requisitos,", "prérequisitos,", vocab), "pré-requisitos,")
        self.assertEqual(hifenizacao.escolhe("opera-ção", "operação", vocab), "operação")

    def test_pontuacao_e_caixa_nao_atrapalham(self):
        vocab = hifenizacao.vocabulario(["ITAIPU-BINACIONAL."])
        self.assertEqual(hifenizacao.escolhe("Itaipu-binacional,", "Itaipubinacional,", vocab), "Itaipu-binacional,")


class TestResolveHifenizacao(unittest.TestCase):
    def test_palavra_quebrada_numa_versao_fica_igual_a_inteira_da_outra(self):
        base = [_paragrafo(["os", "con-siderados", "aqui"], {1: "considerados"})]
        rev = [_paragrafo(["os", "considerados", "aqui"])]
        resolve_hifenizacao(base, rev)
        self.assertEqual(base[0]["chave"], rev[0]["chave"])
        self.assertEqual(base[0]["tokens"][1], "considerados")

    def test_hifen_do_vocabulo_e_mantido_nas_duas_versoes(self):
        base = [_paragrafo(["os", "pré-requisitos", "aqui"], {1: "prérequisitos"})]
        rev = [_paragrafo(["os", "pré-requisitos", "aqui"])]
        resolve_hifenizacao(base, rev)
        self.assertEqual(base[0]["chave"], rev[0]["chave"])
        self.assertEqual(base[0]["tokens"][1], "pré-requisitos")

    def test_quebrada_nas_duas_versoes_fica_igual_nas_duas(self):
        base = [_paragrafo(["a", "opera-ção"], {1: "operação"})]
        rev = [_paragrafo(["a", "ope-ração"], {1: "operação"})]
        resolve_hifenizacao(base, rev)
        self.assertEqual(base[0]["chave"], rev[0]["chave"])


class TestComparacaoDePdfs(unittest.TestCase):
    def itens(self, base, revisada):
        return compara_pdfs(pdf_simples(base, passo=13), pdf_simples(revisada, passo=13))["totais"]["itens"]

    def test_palavra_hifenizada_so_numa_versao_nao_e_diferenca(self):
        base = ["Os valores con-", "siderados no calculo sao os", "da tabela."]
        revisada = ["Os valores considerados no", "calculo sao os da tabela."]
        self.assertEqual(self.itens(base, revisada), 0)

    def test_hifenizacao_em_maiusculas(self):
        base = ["ASSESSORIA TUR-", "NO 50HZ"]
        revisada = ["ASSESSO-", "RIA TURNO 50HZ"]
        self.assertEqual(self.itens(base, revisada), 0)

    def test_palavra_com_hifen_proprio_quebrada_nele_nao_e_diferenca(self):
        base = ["Os pre-", "requisitos foram definidos."]
        revisada = ["Os pre-requisitos foram", "definidos."]
        self.assertEqual(self.itens(base, revisada), 0)

    def test_mudanca_de_verdade_perto_da_hifenizacao_continua_aparecendo(self):
        base = ["Os valores con-", "siderados no calculo sao os", "da tabela A."]
        revisada = ["Os valores considerados no", "calculo sao os da tabela B."]
        self.assertEqual(self.itens(base, revisada), 1)


class TestLadoALado(unittest.TestCase):
    """Cada diferença traz a base e a revisada separadas, para a tabela lado a lado."""

    def itens(self, base, revisada):
        html = compara_pdfs(pdf_simples(base), pdf_simples(revisada))["html"]
        return re.findall(r"<tr class='item'[^>]*>(.*?)</tr>", html)

    def test_modificado_traz_o_removido_so_na_base_e_o_inserido_so_na_revisada(self):
        itens = self.itens(["O sistema opera no modo CF."], ["O sistema opera no modo CFC."])
        self.assertEqual(len(itens), 1)
        base = re.search(r"<td class='c-b'[^>]*>(.*?)</td>", itens[0]).group(1)
        revisada = re.search(r"<td class='c-r'[^>]*>(.*?)</td>", itens[0]).group(1)
        self.assertIn("<del>CF.</del>", base)
        self.assertNotIn("<ins>", base)
        self.assertIn("<ins>CFC.</ins>", revisada)
        self.assertNotIn("<del>", revisada)
        self.assertIn("modo", base)      # os dois lados levam o contexto
        self.assertIn("modo", revisada)

    def test_adicionado_nao_tem_base_e_removido_nao_tem_revisada(self):
        itens = self.itens(["Primeira linha.", "Segunda linha."], ["Primeira linha.", "Segunda linha.", "Terceira nova."])
        self.assertIn("class='c-b sem-lado'", itens[0])
        itens = self.itens(["Primeira linha.", "Segunda linha.", "Terceira velha."], ["Primeira linha.", "Segunda linha."])
        self.assertIn("class='c-r sem-lado'", itens[0])


class TestEspacosSoltos(unittest.TestCase):
    def palavras(self, operadores):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "x.pdf"
            caminho.write_bytes(pdf_com_conteudo(operadores))
            _, linhas = extrai_linhas(str(caminho), 1)
        return [[w for w, _ in l["palavras"]] for l in linhas]

    def test_espaco_por_cima_das_letras_nao_parte_a_palavra(self):
        texto = "BT /F1 10 Tf 72 700 Td (INSPECAO DE TESTES) Tj ET"
        solto = "BT /F1 12 Tf 78 700 Td (   ) Tj ET"  # desenhado depois, em cima do «N» e do «S»
        self.assertEqual(self.palavras(texto + "\n" + solto), [["INSPECAO", "DE", "TESTES"]])

    def test_espaco_de_verdade_continua_separando_as_palavras(self):
        self.assertEqual(self.palavras("BT /F1 10 Tf 72 700 Td (INSPECAO DE TESTES) Tj ET"),
                         [["INSPECAO", "DE", "TESTES"]])

    def test_espaco_encoberto_pela_palavra_seguinte_continua_separando(self):
        # «3.12.1.» + «A» num recuo: o A começa dentro do espaço, que segue a letra anterior no fluxo
        # (em Helvetica 10 pt, «3.12.1.» ocupa de 72 a 102,6 e o espaço vai até 105,4)
        operadores = "BT /F1 10 Tf 72 700 Td (3.12.1. ) Tj ET\nBT /F1 10 Tf 103.5 700 Td (A preparacao) Tj ET"
        self.assertEqual(self.palavras(operadores)[0][:2], ["3.12.1.", "A"])


if __name__ == "__main__":
    unittest.main()
