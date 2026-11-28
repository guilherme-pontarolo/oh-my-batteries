# bateria-widget

Ícone na bandeja do Windows que mostra a bateria de periféricos sem fio — sem precisar abrir o software do fabricante.

*Tray icon for Windows showing the battery level of wireless peripherals (Redragon M711-PRO mouse; MCHOSE V9 Pro headset in progress), read directly over USB HID.*

![ícones](docs/icones.png)

## O que faz

- Porcentagem da bateria no ícone, com símbolo do aparelho colorido (verde / amarelo / vermelho).
- Raio amarelo quando está carregando.
- Previsão de **quando termina de carregar** e de **quanto ainda dura** (passe o mouse sobre o ícone).
  O widget aprende a velocidade de carga/descarga do seu aparelho e guarda em `estado.json`.
- Notificação do Windows com bateria baixa (≤ 20%) e ao terminar de carregar.
- Opção "Iniciar com o Windows" no menu do botão direito.
- O software oficial pode ficar fechado.

## Aparelhos suportados

| Aparelho | Status |
|---|---|
| Mouse Redragon M711-PRO (receptor 2.4 GHz e cabo) | ✅ |
| Fone MCHOSE V9 Pro | 🚧 em andamento |

## Instalação

Requer Windows e Python 3.10+.

```bat
py -m pip install -r requirements.txt
pyw bateria_widget.py
```

Para testar a leitura sem abrir o ícone: `py bateria_widget.py --teste`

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

Quer adicionar outro aparelho? Veja a seção acima: o caminho é capturar o tráfego do software oficial e
procurar a mensagem que muda quando a bateria muda. PRs são bem-vindos.

## Licença

MIT
