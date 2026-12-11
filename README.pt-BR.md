<div align="center">

<img src="assets/icon.png" width="96" alt="">

# Oh My Batteries

**Avisos de bateria do seu mouse e fone sem fio no Windows e no Linux — sem o software do fabricante.**

Um app pequeno na bandeja que lê a bateria dos periféricos direto pelo USB
e avisa nos momentos que importam, com um pop-up discreto no estilo do iOS.

![Pop-up de aviso e resumo dos aparelhos](docs/aviso.png)

[**⬇ Baixar para Windows**](../../releases/latest) · [**Instalar no Linux**](#linux) · [English](README.md)

</div>

---

## ✨ O que faz

- **Avisos pontuais** em 50%, 30%, 15% e 5% (cada um uma vez por ciclo) e quando termina de carregar.
- **Não atrapalha**: um pop-up pequeno aparece num canto da tela por alguns segundos e some.
  Nunca rouba o foco; clique nele para fechar.
- **Respeita jogos**: com jogo ou vídeo em tela cheia, o aviso espera e aparece quando você sai.
- **Ícones de anel na bandeja**, um por aparelho. Clique para ver todos; passe o mouse (no Linux, abra o menu) para ver a % exata e a
  previsão (*cheio em ~40 min*, *dura ~3 dias*), aprendida com o seu uso.
- **Português e inglês**, seguindo o idioma do sistema.
- Sem software do fabricante, sem conta, sem internet, sem telemetria.

## 🎧 Aparelhos suportados

| Aparelho | Conexão | Bateria | Status de carga |
|---|---|:---:|:---:|
| Redragon M711-PRO (mouse) | receptor 2.4 GHz ou cabo | ✅ (de 10 em 10%) | ✅ |
| MCHOSE V9 Pro (fone) | receptor 2.4 GHz e/ou cabo USB | ✅ (de 10 em 10%) | ✅ (carregando pelo PC) |

Seu aparelho não está na lista? Veja [Meu aparelho não aparece](#-meu-aparelho-não-aparece).

## 📥 Instalação

### Windows

1. Baixe o **`OhMyBatteries-Setup-<versão>.exe`** na [versão mais recente](../../releases/latest).
2. Abra o arquivo. O Windows pode mostrar uma tela azul **"O Windows protegeu o computador"**, porque o instalador
   não tem assinatura digital (que é paga, e este é um projeto gratuito). Clique em
   **Mais informações → Executar assim mesmo**.
3. Escolha o idioma e **onde os avisos devem aparecer** (o padrão é o canto inferior direito), deixe
   **Iniciar com o Windows** marcado e clique em **Instalar**.
4. Pronto. Os ícones de anel aparecem na bandeja, perto do relógio. Se não aparecerem, clique na setinha **^** e
   arraste-os para a barra de tarefas.

Não precisa de senha de administrador: o app é instalado só para o seu usuário.

**Desinstalar:** Configurações do Windows → *Aplicativos → Aplicativos instalados* → **Oh My Batteries** →
*Desinstalar*. Ele pergunta se você quer apagar também as configurações e o histórico de bateria.

### Linux

Testado no **Ubuntu 24.04 com sessão X11**. Precisa do Python 3.11 ou mais novo, então o Ubuntu 22.04 não serve.

1. Abra um terminal (**Ctrl+Alt+T**), cole este comando e aperte Enter:

   ```sh
   wget -qO- https://raw.githubusercontent.com/guilherme-pontarolo/oh-my-batteries/main/scripts/install-linux.sh | sh
   ```

2. Digite sua senha quando ele pedir. Ela serve para instalar alguns pacotes do sistema com o `apt` e uma regra do udev,
   que permite ao seu usuário ler os aparelhos suportados sem ser root. O app em si é instalado só para o seu usuário,
   com o `pipx`.
3. Desconecte e reconecte os receptores.
4. Abra o **Oh My Batteries** pelo menu de aplicativos. Os ícones de anel aparecem na barra superior.
5. Para abrir junto com a sessão, clique num ícone de anel e marque **Iniciar com a sessão**.

- **Atualizar:** feche o app e rode o mesmo comando de novo.
- **Quer ler antes?** O script é o [`scripts/install-linux.sh`](scripts/install-linux.sh). Ele também roda de uma cópia
  do repositório (`sh scripts/install-linux.sh`) e, nesse caso, instala essa cópia.
- **Outras distribuições:** o script lista os pacotes necessários; instale os equivalentes e rode de novo.
  No GNOME sem as extensões do Ubuntu, os ícones da bandeja precisam da extensão *AppIndicator*.
- **Wayland:** não testado. Os avisos não esperam apps em tela cheia que rodam nativamente no Wayland.

**Desinstalar:** desmarque **Iniciar com a sessão**, feche o app e rode:

```sh
pipx uninstall oh-my-batteries
rm ~/.local/share/applications/oh-my-batteries.desktop ~/.local/share/icons/hicolor/256x256/apps/oh-my-batteries.png
sudo rm /etc/udev/rules.d/70-oh-my-batteries.rules
rm -r ~/.config/oh-my-batteries      # configurações e histórico de bateria (opcional)
```

## 🖱️ Como usar

| Ação | O que acontece |
|---|---|
| **Clicar** num ícone da bandeja | Pop-up com todos os aparelhos |
| **Passar o mouse** num ícone | % exata + previsão |
| **Botão direito** num ícone | Menu: posição do aviso, testar aviso, atualizar, abrir configurações, iniciar com o Windows, sair |
| **Clicar** no pop-up | Fecha o pop-up |

No Linux, clicar num ícone da bandeja abre o menu. A primeira linha traz a % e a previsão, e **Mostrar baterias** abre o
pop-up.

Cores do anel: verde acima de 30%, amarelo de 30% a 16%, vermelho em 15% ou menos. O raio ⚡ indica que está
carregando; o anel cinza vazio indica aparelho desligado ou fora de alcance.

## ⚙️ Configuração

Botão direito num ícone da bandeja → **Abrir configurações**. Isso abre o `config.toml`
(em `%APPDATA%\oh-my-batteries\`, ou `~/.config/oh-my-batteries/` no Linux) no seu editor de texto. **As mudanças valem sozinhas ao salvar**; se o arquivo
tiver um erro de digitação, o app continua com as configurações anteriores até você corrigir.

| Opção | Padrão | O que faz |
|---|---|---|
| `language` | `"auto"` | `"auto"` segue o sistema; ou `"en"` / `"pt"` |
| `poll_interval` | `60` | Segundos entre leituras dos aparelhos que precisam ser consultados (o mouse) |
| `alert_when_charged` | `true` | Avisa quando um aparelho termina de carregar |
| `[popup] corner` | `"bottom-right"` | `bottom-right`, `bottom-left`, `top-right` ou `top-left` (também no menu da bandeja) |
| `[popup] margin` | `16` | Distância das bordas da tela, em pixels. A barra de tarefas nunca é coberta |
| `[popup] duration` | `5` | Segundos que um aviso normal fica na tela |
| `[popup] critical_duration` | `10` | Segundos que um aviso crítico (5%) fica na tela |
| `[popup] hold_while_fullscreen` | `true` | Segura os avisos durante jogos/vídeos em tela cheia e mostra depois |
| `[sound] enabled` | `true` | Toca um som curto quando um aviso aparece (também no menu da bandeja) |
| `[sound] low` | `""` | Seu próprio `.wav` para os avisos de 50/30/15%. Use aspas simples em caminhos do Windows: `'C:\Sons\low.wav'` |
| `[sound] critical` | `""` | Seu próprio `.wav` para avisos críticos |
| `[sound] charged` | `""` | Seu próprio `.wav` para o aviso de carga completa |
| `[[alert]] level` | 50, 30, 15, 5 | Níveis de bateria (%) que disparam aviso. Adicione ou remova blocos `[[alert]]` à vontade |
| `[[alert]] text` | traduzido | Mensagem própria para aquele nível (opcional) |
| `[[alert]] critical` | `true` no 5% | Avisos críticos ficam mais tempo na tela |
| `[devices] <id>` | `true` | Desliga um aparelho (`false`) que você não tem |

**Exemplos**

```toml
# Avisar só em 20% e 5%, com meu próprio texto
[[alert]]
level = 20
text = "Carregue hoje à noite"

[[alert]]
level = 5
critical = true
```

```toml
# Só tenho o fone
[devices]
redragon_m711 = false
mchose_v9pro = true
```

Aparelhos que só informam a bateria em degraus arredondam os níveis para cima: o mouse informa de 10 em 10%,
então 15 → 20 e 5 → 10.

## ❓ Meu aparelho não aparece

- Confira se o aparelho está **ligado** e se o receptor ou o cabo está conectado. O fone só informa a bateria quando
  conecta ou quando o nível muda: desligue e ligue uma vez.
- Outras unidades do mesmo modelo podem ter outra identificação USB. [Abra uma issue](../../issues) com o nome do
  aparelho e o **VID:PID** (Gerenciador de Dispositivos → o aparelho → *Detalhes* → *IDs de hardware*,
  por exemplo `VID_25A7&PID_FA07`; no Linux, `lsusb`).
- No Linux, desconecte e reconecte o receptor depois de instalar: é aí que o seu usuário ganha permissão para ler o
  aparelho. `oh-my-batteries --test` num terminal mostra o que o app consegue ler.
- **O seu modelo não é suportado?** Dá para gravar o que é preciso em cerca de 30 minutos, sem programar: siga
  [Ajude a adicionar o seu aparelho](docs/add-a-device.pt-BR.md) e mande numa
  [issue de New device](../../issues/new?template=new-device.yml).
- Quer adicionar um aparelho novo? Veja [Contribuindo](#-contribuindo).

## 🧩 Contribuindo

Cada aparelho é um arquivo em [`oh_my_batteries/devices/`](oh_my_batteries/devices). O passo a passo, inclusive como
descobrir o protocolo da bateria com o Wireshark, está no [AGENTS.md](AGENTS.md) (em inglês). Para rodar pelo
código-fonte, gerar o instalador ou traduzir, veja a seção *Contributing* do [README em inglês](README.md#-contributing).
Não programa? Também dá para ajudar: [grave o seu aparelho](docs/add-a-device.pt-BR.md) e abra uma
[issue de New device](../../issues/new?template=new-device.yml).

## 📄 Licença

[MIT](LICENSE)
