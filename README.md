# bateria-widget

Ícones na bandeja do Windows (um por aparelho) que mostram a bateria de periféricos sem fio — sem precisar abrir o software do fabricante.

*Tray icons for Windows showing the battery level of wireless peripherals (Redragon M711-PRO mouse, MCHOSE V9 Pro headset), read directly over USB HID.*

![aviso](docs/aviso.png)

## O que faz

- **Avisos pontuais** em 50%, 30%, 15% e 5% (cada nível uma vez por ciclo) e quando termina de carregar.
- Pop-up pequeno no estilo do widget "Baterias" do iPhone, num canto da tela, por alguns segundos —
  **sem roubar o foco**. Clique nele para fechar.
- **Respeita jogos e vídeos em tela cheia**: o aviso fica guardado e aparece quando você sai.
- Ícone de anel na bandeja para cada aparelho; **clique** nele para ver todos os aparelhos,
  passe o mouse para ver % e previsão (quando termina de carregar / quanto ainda dura).
- Menu (botão direito no ícone): posição do aviso (4 cantos), testar aviso, abrir configurações,
  iniciar com o Windows.
- Tudo ajustável em `config.toml` (níveis, textos, tempo na tela, canto, margem).
- O software oficial pode ficar fechado.

## Aparelhos suportados

| Aparelho | Status |
|---|---|
| Mouse Redragon M711-PRO (receptor 2.4 GHz e cabo) | ✅ |
| Fone MCHOSE V9 Pro (receptor 2.4 GHz) | ✅ bateria · 🚧 status de carga ainda não mapeado |

## Instalação

Requer Windows e Python 3.11+.

```bat
py -m pip install -r requirements.txt
pyw iniciar.pyw
```

Depois marque **Iniciar com o Windows** no menu do ícone. Para testar a leitura sem abrir o app:
`py -m bateria_widget --teste`.

## Contribuindo / adicionando aparelhos

Cada aparelho é um arquivo em `bateria_widget/devices/`. O passo a passo (incluindo como descobrir o protocolo)
está no [AGENTS.md](AGENTS.md) — escrito para pessoas e para assistentes de IA.

## Protocolo (Redragon M711-PRO)

Descoberto capturando o tráfego USB do software oficial com Wireshark + USBPcap.

- USB `25A7:FA07` (receptor) ou `25A7:FA08` (cabo), interface 1.
- **Pedido**: feature report de 17 bytes na coleção HID com usage page `0xFF02`:
  `08 04 00 00 00 00 00 00 00 00 00 00 00 00 00 00 49`
- **Resposta**: input report na coleção `0xFF01`:
  `09 04 00 00 00 02 NN CC … checksum`
  - `NN` = nível de 0 a 10 (×10 = %); o aparelho só informa em degraus de 10%.
  - `CC` = `01` carregando, `00` não.
- **Checksum** (último byte): `(0x55 - soma dos 16 bytes anteriores) & 0xFF`.

## Protocolo (MCHOSE V9 Pro)

O fone não responde a perguntas de bateria: ele **avisa sozinho** quando conecta ou quando o nível muda.
O widget fica escutando e guarda o último valor em `estado.json`.

- USB `291D:385D`, interface 0, coleção HID com usage page `0xFF90` (input reports de 64 bytes).
- `55 65 PP 02` → fone ligado, bateria `PP` em % (ex.: `5a` = 90%).
- `55 65 00 1a` → fone desligado / fora de alcance.
- `55 11 02` → fone conectou ao receptor.
- Com só o cabo (sem o receptor) o fone não aparece para o PC.
- Mensagens desconhecidas são gravadas em `eventos_fone.log` — ajuda a mapear o status de carga.

Quer adicionar outro aparelho? Veja a seção acima: o caminho é capturar o tráfego do software oficial e
procurar a mensagem que muda quando a bateria muda. PRs são bem-vindos.

## Licença

MIT
