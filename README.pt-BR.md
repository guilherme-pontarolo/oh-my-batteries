<div align="center">

<img src="assets/icon.png" width="96" alt="">

# Oh My Batteries

**Avisos de bateria do seu mouse e fone sem fio no Windows — sem o software do fabricante.**

Um app pequeno na bandeja que lê a bateria dos periféricos direto pelo USB
e avisa nos momentos que importam, com um pop-up discreto no estilo do iOS.

![Pop-up de aviso e resumo dos aparelhos](docs/aviso.png)

[**⬇ Baixar para Windows**](../../releases/latest) · [English](README.md)

</div>

---

## ✨ O que faz

- **Avisos pontuais** em 50%, 30%, 15% e 5% (cada um uma vez por ciclo) e quando termina de carregar.
- **Não atrapalha**: um pop-up pequeno aparece num canto da tela por alguns segundos e some.
  Nunca rouba o foco; clique nele para fechar.
- **Respeita jogos**: com jogo ou vídeo em tela cheia, o aviso espera e aparece quando você sai.
- **Ícones de anel na bandeja**, um por aparelho. Clique para ver todos; passe o mouse para ver a % exata e a
  previsão (*cheio em ~40 min*, *dura ~3 dias*), aprendida com o seu uso.
- **Português e inglês**, seguindo o idioma do Windows.
- Sem software do fabricante, sem conta, sem internet, sem telemetria.

## 🎧 Aparelhos suportados

| Aparelho | Conexão | Bateria | Status de carga |
|---|---|:---:|:---:|
| Redragon M711-PRO (mouse) | receptor 2.4 GHz ou cabo | ✅ (de 10 em 10%) | ✅ |
| MCHOSE V9 Pro (fone) | receptor 2.4 GHz e/ou cabo USB | ✅ (de 1 em 1%) | ✅ (carregando pelo PC) |

Seu aparelho não está na lista? Veja [Meu aparelho não aparece](#-meu-aparelho-não-aparece).

## 📥 Instalação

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

## 🖱️ Como usar

| Ação | O que acontece |
|---|---|
| **Clicar** num ícone da bandeja | Pop-up com todos os aparelhos |
| **Passar o mouse** num ícone | % exata + previsão |
| **Botão direito** num ícone | Menu: posição do aviso, testar aviso, atualizar, abrir configurações, iniciar com o Windows, sair |
| **Clicar** no pop-up | Fecha o pop-up |

Cores do anel: verde acima de 30%, amarelo de 30% a 16%, vermelho em 15% ou menos. O raio ⚡ indica que está
carregando; o anel cinza vazio indica aparelho desligado ou fora de alcance.

## ⚙️ Configuração

Botão direito num ícone da bandeja → **Abrir configurações**. Isso abre o `config.toml`
(em `%APPDATA%\oh-my-batteries\`) no seu editor de texto. **As mudanças valem sozinhas ao salvar**; se o arquivo
tiver um erro de digitação, o app continua com as configurações anteriores até você corrigir.

| Opção | Padrão | O que faz |
|---|---|---|
| `language` | `"auto"` | `"auto"` segue o Windows; ou `"en"` / `"pt"` |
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
  por exemplo `VID_25A7&PID_FA07`).
- Quer adicionar um aparelho novo? Veja [Contribuindo](#-contribuindo).

## 🧩 Contribuindo

Cada aparelho é um arquivo em [`oh_my_batteries/devices/`](oh_my_batteries/devices). O passo a passo, inclusive como
descobrir o protocolo da bateria com o Wireshark, está no [AGENTS.md](AGENTS.md) (em inglês). Para rodar pelo
código-fonte, gerar o instalador ou traduzir, veja a seção *Contributing* do [README em inglês](README.md#-contributing).

## 📄 Licença

[MIT](LICENSE)
