# Ajude a adicionar o seu aparelho

[English](add-a-device.md)

O Oh My Batteries lê a bateria direto pelo USB, então cada aparelho precisa do seu próprio "dicionário": qual mensagem
traz a bateria, e em qual byte. Isso só se descobre com o aparelho em mãos. Se o seu não é suportado, você consegue
gravar essas informações em cerca de 30 minutos, sem programar nada, e mandar numa issue.

Você precisa de: um PC com **Windows**, o aparelho e o **software oficial** dele (o app do fabricante que mostra a
bateria). A maioria dos softwares de fabricante só existe para Windows; se o seu roda no Linux, veja
[No Linux](#no-linux) no fim.

## 1. Anote o básico

1. **Modelo**: o nome exato da caixa ou da etiqueta do aparelho (por exemplo, *Redragon M711-PRO*).
2. **VID:PID**: abra o **Gerenciador de Dispositivos**, ache o aparelho (ou o receptor) em *Dispositivos de Interface
   Humana* ou *Controladores de som, vídeo e jogos*, clique com o botão direito → **Propriedades** → **Detalhes** →
   **IDs de hardware**. Vai aparecer algo como `USB\VID_25A7&PID_FA07`: o VID:PID é `25A7:FA07`.
   Faça isso para cada forma de conexão: receptor, cabo, base. Cada uma costuma ter o seu VID:PID.
3. **Software oficial**: nome e versão (normalmente em *Ajuda* ou *Sobre*).
4. **É um app Electron?** Abra a pasta onde ele está instalado (botão direito no atalho → *Abrir local do arquivo*).
   Se houver uma pasta `resources` com um arquivo `app.asar` ou uma pasta `app` dentro, conte isso na issue: o código
   ali costuma revelar o protocolo.

## 2. Instale o Wireshark com o USBPcap

1. Baixe o Wireshark em [wireshark.org](https://www.wireshark.org/download.html) (instalador Windows x64).
2. Durante a instalação, na tela de componentes, **marque "USBPcap"** (vem desmarcado) e aceite o instalador dele
   quando abrir.
3. **Reinicie o Windows.** O USBPcap só funciona depois de reiniciar.
4. Abra o Wireshark. A lista de interfaces agora mostra `USBPcap1`, `USBPcap2`… Uma por controlador USB.

## 3. Escolha só o seu aparelho (privacidade)

> **Importante:** o USBPcap grava tudo o que passa no controlador USB escolhido, inclusive o **teclado** se ele
> estiver no mesmo controlador. Uma captura descuidada pode conter o que você digitou, até senhas.
> Escolha só o seu aparelho abaixo e **não digite nada** enquanto grava.

1. No Wireshark, clique na **engrenagem** ao lado de uma interface `USBPcapN`. Abre a lista de aparelhos daquele
   controlador.
2. Ache o seu. Se não tiver certeza de qual é, desconecte o receptor/cabo, feche e abra a lista de novo: o item que
   sumiu é o seu. Se não estiver no `USBPcap1`, tente a engrenagem do `USBPcap2`, e assim por diante.
3. **Desmarque "Capture from all devices connected"** e marque só o seu aparelho. Marque também
   **"Inject already connected devices descriptors into capture data"** (mostra como o aparelho é organizado).
4. Clique em **Start**.

## 4. Grave

Grave **um arquivo por situação**. Em cada uma, anote a hora e o % de bateria que o software oficial mostra.

| Arquivo | O que fazer enquanto grava (uns 2–3 minutos cada) |
|---|---|
| `nivel-a.pcapng` | Abra o software oficial, vá na tela que mostra a bateria e deixe lá. Anote o %. |
| `nivel-b.pcapng` | A mesma coisa, **com a bateria em outro nível** (outro dia, ou depois de algumas horas de uso). A diferença entre os dois arquivos é o que revela o byte da bateria. |
| `cabo.pcapng` | Se ele carrega pelo USB: conecte o cabo com o software aberto. Anote se aparece "carregando". |
| `conectar.pcapng` | Com o software **fechado**: desligue o aparelho, comece a gravar, ligue, espere um minuto. Mostra se ele informa a bateria sozinho. |

Para parar e salvar: o quadrado vermelho **Stop**, depois **File → Save As**, formato `pcapng`.

Se alguma coisa no software oficial muda configurações (iluminação, DPI, equalizador…), **não mexa** enquanto grava:
só queremos as mensagens da bateria.

## 5. Opcional: como o nível anda com o tempo

Alguns aparelhos só informam em degraus (10%, 20%…) e ficam alternando entre dois valores perto de um degrau. Saber
disso evita avisos repetidos. Se puder, use o aparelho uma tarde com o software oficial aberto e anote de vez em
quando a hora e o % que ele mostra. Uma lista como `14:02 70%`, `15:30 60%`, `15:34 70%` ajuda muito.

## 6. Abra a issue

1. Coloque os arquivos `.pcapng` num **.zip** (o GitHub não aceita `.pcapng` direto).
2. Abra uma [issue de **New device**](../../../issues/new?template=new-device.yml) e preencha o formulário, anexando o zip.
   Pode escrever em português.

As capturas ficam públicas na issue. Se você seguiu o passo 3, elas só têm o tráfego do seu aparelho.

## No Linux

O Linux usa o `usbmon` no lugar do USBPcap, e ele não escolhe um aparelho só, apenas o barramento inteiro:

```bash
sudo modprobe usbmon
lsusb                 # ex.: "Bus 003 Device 007: ID 25a7:fa07 ..." -> barramento 3, aparelho 7
sudo wireshark        # grave no usbmon3 (o número do barramento acima)
```

Antes de salvar, digite `usb.device_address == 7` (o número do seu aparelho) na barra de filtro e use **File → Export
Specified Packets → Displayed**, para o arquivo ter só o tráfego do seu aparelho.
