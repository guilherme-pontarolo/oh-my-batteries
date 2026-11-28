<div align="center">

# 🔋 bateria-widget

**Avisos de bateria dos seus periféricos sem fio no Windows — sem deixar o app do fabricante aberto.**

Um app pequeno na bandeja que lê a bateria do mouse e do fone direto pelo USB
e avisa nos momentos que importam com um pop-up discreto no estilo do iOS.

![Pop-up de aviso e resumo dos aparelhos](docs/aviso.png)

Português · [English](README.md)

</div>

---

## ✨ O que faz

- **Avisos pontuais** em 50%, 30%, 15% e 5% (cada um uma vez por ciclo) e quando termina de carregar.
- **Não atrapalha**: um pop-up pequeno aparece num canto por alguns segundos e some. Nunca rouba o foco;
  clique nele para fechar.
- **Respeita jogos**: com jogo ou vídeo em tela cheia, o aviso fica guardado e aparece quando você sai.
  Se acumularem vários, você vê só o estado mais recente de cada aparelho.
- **Ícones de anel na bandeja**, um por aparelho. Clique para ver todos; passe o mouse para ver a % exata e a
  previsão (*cheio em ~40 min*, *dura ~3 dias*), aprendida com o seu uso.
- **Escolha qualquer um dos 4 cantos** pelo menu da bandeja. A barra de tarefas nunca é coberta.
- **Português e inglês**, seguindo o idioma do Windows (ou escolhido por você).
- Tudo configurável num [`config.toml`](config.toml) simples: níveis, textos, duração, canto, margem.
- Sem software do fabricante, sem rede, sem telemetria.

## 🎧 Aparelhos suportados

| Aparelho | Conexão | Bateria | Status de carga |
|---|---|:---:|:---:|
| Redragon M711-PRO (mouse) | receptor 2.4 GHz ou cabo | ✅ (de 10 em 10%) | ✅ |
| MCHOSE V9 Pro (fone) | receptor 2.4 GHz e/ou cabo USB | ✅ (de 1 em 1%) | ✅ (carregando pelo PC) |

## 🚀 Como usar

Requer **Windows 10/11** e **Python 3.11+**.

```bat
git clone https://github.com/<seu-usuario>/bateria-widget.git
cd bateria-widget
py -m pip install -r requirements.txt
pyw iniciar.pyw
```

Depois, clique com o botão direito num ícone da bandeja e marque **Iniciar com o Windows**.

| Comando | O que faz |
|---|---|
| `pyw iniciar.pyw` | Roda o app sem janela de console |
| `py -m bateria_widget` | Roda com console (bom para ver erros) |
| `py -m bateria_widget --test` | Lê os aparelhos uma vez e sai |
| `py -m unittest discover tests` | Roda os testes (não precisa de hardware) |

## ⚙️ Configuração

Abra pelo menu da bandeja (**Abrir configurações**) ou edite o [`config.toml`](config.toml) — as mudanças valem sozinhas ao salvar.
Os nomes das opções estão em inglês; os comentários do arquivo explicam cada uma.
Para usar seu próprio texto num aviso, adicione `text = "..."` no nível desejado.

## 🧩 Adicionando um aparelho

Cada aparelho é um arquivo em [`bateria_widget/devices/`](bateria_widget/devices). O passo a passo — inclusive
como descobrir o protocolo da bateria com o Wireshark — está no [AGENTS.md](AGENTS.md).

## 📄 Licença

[MIT](LICENSE)
