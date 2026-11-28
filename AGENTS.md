# AGENTS.md

Guia para assistentes de IA (e pessoas) que vão mexer neste projeto.

## O que é
App de bandeja para **Windows** que lê a bateria de periféricos sem fio direto pelo USB HID (sem o software do
fabricante) e avisa em níveis-chave com um pop-up discreto no estilo do widget "Baterias" do iOS.
Python 3.11+, dependências em `requirements.txt` (`hidapi`, `pystray`, `pillow`; `tkinter` vem com o Python).

## Mapa do código
| Arquivo | Papel |
|---|---|
| `iniciar.pyw` | lançador sem console (usado pelo "Iniciar com o Windows") |
| `bateria_widget/app.py` | liga tudo: threads por aparelho, ícones da bandeja, menu |
| `bateria_widget/devices/` | **um arquivo por aparelho** + `base.py` (contrato) + `__init__.py` (registro `ALL`) |
| `bateria_widget/alerts.py` | quando avisar (lógica pura, testada) |
| `bateria_widget/popup.py` | janela do pop-up (tkinter), fila de avisos, segurar em tela cheia |
| `bateria_widget/render.py` | desenho dos anéis, símbolos (`GLYPHS`) e do cartão do pop-up |
| `bateria_widget/winutil.py` | chamadas do Windows via `ctypes` (tela cheia, área de trabalho, sem foco) |
| `bateria_widget/state.py` | `estado.json`: última leitura, avisos já disparados, previsão aprendida |
| `bateria_widget/config.py` | lê `config.toml` com valores padrão |
| `config.toml` | configuração do usuário (níveis, textos, tempos, canto, aparelhos ligados) |
| `docs/design/` | decisões de design e o porquê |

`estado.json` e `eventos_fone.log` são gerados em tempo de execução e não vão para o git.

## Como rodar e testar
```bat
py -m pip install -r requirements.txt
py -m bateria_widget            :: com console (vê erros)
pyw iniciar.pyw                 :: sem console
py -m bateria_widget --teste    :: lê os aparelhos "poll" uma vez e sai
py -m unittest discover tests   :: testes (não precisam de hardware nem de Windows)
```
Só um processo por vez deve rodar (feche pelo menu da bandeja → Sair).

## Adicionar um aparelho
1. **Descubra o protocolo.** Com Wireshark + USBPcap, grave o tráfego USB enquanto o software oficial mostra a
   bateria (de preferência em dois níveis diferentes e com/sem cabo). Procure a mensagem cujo valor muda com a
   bateria. Alguns aparelhos respondem a um pedido (feature/output report); outros avisam sozinhos (input report).
   Se o software oficial for Electron, o JavaScript em `resources/app` pode revelar o protocolo.
2. **Crie `bateria_widget/devices/<fabricante>_<modelo>.py`** com uma subclasse de `Device` (`devices/base.py`):
   - `id` (estável, vira chave no `config.toml` e no `estado.json`), `name`, `glyph`, `step` (resolução em %),
   - `mode = "poll"` + `read()` que retorna `Reading(pct, charging)` ou `None`, **ou**
   - `mode = "listen"` + `listen(on_reading, on_offline, stop)` que bloqueia escutando.
   Documente o protocolo na docstring do módulo (VID:PID, interface, usage page, bytes) — veja os dois existentes.
3. **Registre** a classe em `ALL` em `devices/__init__.py` e adicione `<id> = true` em `[aparelhos]` no `config.toml`.
4. Se precisar de outro desenho, adicione uma função em `render.GLYPHS` (assinatura `(draw, cx, cy, size, color, width)`).
5. Atualize a tabela de aparelhos no `README.md`.

**Não mande comandos HID adivinhados** para um aparelho: um comando errado pode mudar configurações ou entrar em
modo de atualização de firmware. Reproduza só o que o software oficial envia.

## Convenções
- Interface, mensagens e documentação em **português**; nomes no código em inglês.
- O núcleo não pode conhecer detalhes de aparelhos: tudo que é específico fica em `devices/`.
- Nada de chamadas de rede. Nada de dependência nova sem necessidade (prefira a biblioteca padrão).
- Lógica que não depende de hardware vai para módulos puros com teste em `tests/`.
- Threads de aparelho nunca podem derrubar o app: capture exceções no loop e mostre no tooltip.
- O pop-up nunca pode roubar o foco nem ficar por cima de jogos em tela cheia (veja `popup.py`/`winutil.py`).
