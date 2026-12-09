"""Tarefas longas (laudo, atualização com documentos) numa thread, para a interface continuar usável.

No Streamlit, cada clique reroda o script inteiro e interrompe o que estava rodando nele: trocar de tela no meio
de um laudo jogava fora minutos de pesquisa. A tarefa roda fora do script e só anota o que acontece (etapas e
eventos); a interface lê essas anotações a cada poucos segundos. A thread nunca chama o Streamlit nem lê o
session_state: tudo o que ela precisa é capturado antes de começar.
"""

import threading
import time


class Tarefa:
    def __init__(self, tipo, rotulo, trabalho, formatar):
        """`trabalho(tarefa)` roda na thread e devolve o resultado; `formatar(tipo, nome, dados)` transforma um
        evento dos agentes em (tipo_da_linha, texto) ou None."""
        self.tipo, self.rotulo, self._formatar = tipo, rotulo, formatar
        self.etapas = []  # [{"nome": etapa, "linhas": [(tipo_da_linha, texto)]}]
        self.resultado = self.erro = self.fim = None
        self.inicio = time.time()
        self._trava = threading.Lock()
        threading.Thread(target=self._rodar, args=(trabalho,), daemon=True, name=f"chao-{tipo}").start()

    # chamados pelos agentes, de dentro da thread
    def ao_etapa(self, nome):
        with self._trava:
            self.etapas.append({"nome": nome, "linhas": []})

    def ao_evento(self, tipo, nome, dados):
        linha = self._formatar(tipo, nome, dados)
        if linha:
            with self._trava:
                if not self.etapas:
                    self.etapas.append({"nome": None, "linhas": []})
                self.etapas[-1]["linhas"].append(linha)

    def _rodar(self, trabalho):
        try:
            self.resultado = trabalho(self)
        except BaseException as e:  # o erro vai para a interface, que mostra a mensagem certa
            self.erro = e
        finally:
            self.fim = time.time()

    # lidos pela interface
    @property
    def terminou(self):
        return self.fim is not None

    def minutos(self):
        return int(((self.fim or time.time()) - self.inicio) // 60)

    def copia_etapas(self):
        with self._trava:
            return [{"nome": e["nome"], "linhas": list(e["linhas"])} for e in self.etapas]
