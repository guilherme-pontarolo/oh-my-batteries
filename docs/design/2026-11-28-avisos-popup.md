# Avisos pontuais em pop-up (substitui o painel fixo)

## Por quê
O painel sempre visível polui a tela. O objetivo é **saber antes de a bateria acabar sem ficar olhando para ela**:
avisos em percentuais-chave, num pop-up pequeno que aparece por alguns segundos, não rouba o foco e some.
O projeto é aberto: outras pessoas podem usar e adicionar aparelhos.

## Decisões
- **Pop-up próprio** (não a notificação nativa do Windows): mantém o visual de anel estilo iOS, permite segurar
  avisos durante tela cheia e mostrá-los ao sair, e serve também para a consulta sob demanda.
  Alternativa descartada: toast nativo — o Windows esconde durante jogos mas joga o aviso na central de
  notificações sem reexibir; visual padrão; depende do "Não perturbe" de cada usuário.
- **Níveis**: 50% (noção do ritmo), 30% (carregue quando der), 15% (carregue hoje), 5% (vai acabar, crítico,
  fica mais tempo), e "carregado" ao chegar em 100% no cabo. Cada nível dispara uma vez por ciclo
  (reabre quando a bateria sobe 5 pontos acima dele). Aparelhos com resolução grossa arredondam o nível
  para cima no degrau deles (mouse, de 10 em 10%: 15→20, 5→10).
- **Tela cheia** (jogo exclusivo, janela sem bordas cobrindo o monitor, vídeo em tela cheia): o aviso fica
  guardado e aparece quando a tela cheia acaba, mostrando só o estado mais recente de cada aparelho.
- **Posição**: um dos 4 cantos da área de trabalho (sem cobrir a barra de tarefas), com margem.
  Padrão: inferior direito. Escolha pelo menu da bandeja; fica salvo no `config.toml`.
- **Consulta sob demanda**: clique no ícone da bandeja → pop-up com todos os aparelhos.
  (Hover no ícone da bandeja não é exposto de forma confiável pelo Windows; o tooltip continua mostrando a %.)
- Painel fixo e arrastar com o mouse foram removidos.
- **Tamanho**: metade do painel anterior.

## Organização (para escalar)
- `bateria_widget/devices/<aparelho>.py`: um arquivo por aparelho, implementando `devices/base.py`
  (`read()` para aparelhos consultados periodicamente, ou `listen()` para os que avisam sozinhos).
  Registro explícito em `devices/__init__.py`.
- O núcleo (avisos, pop-up, bandeja, tela cheia, previsão) não conhece detalhes de nenhum aparelho.
- `config.toml` (lido com `tomllib`, sem dependência nova) para níveis, textos, tempos, canto e margem.
- `AGENTS.md` genérico para qualquer assistente de IA.

## Fora do escopo
Tela de configurações, instalador `.exe`, outros aparelhos além dos dois atuais, inglês na interface.
