# Sons nos alertas

## Por quê
Duas coisas: dar **personalidade** ao app e fazer o alerta ser **notado** quando a atenção está em outro lugar
(o pop-up é discreto e some sozinho).

## Abordagens
- **Sons do Windows** (`Notification.Default` etc.): zero arquivos, mas genéricos — é exatamente o som que a
  gente aprende a ignorar. Descartado.
- **Sons próprios embutidos (`.wav`)** — escolhido: reconhecíveis como "a bateria", com tom diferente para o crítico.
- **Sintetizar em memória na hora**: `winsound` não toca `SND_MEMORY` de forma assíncrona (travaria a thread do
  tk). Descartado.

## Decisões
- Três sons originais sintetizados por `scripts/make_sounds.py` (só biblioteca padrão), versionados em
  `oh_my_batteries/sounds/` e incluídos no build pelo `.spec`:
  - `low.wav` — "plim" de duas notas (~0,85 s), níveis comuns;
  - `critical.wav` — três notas descendentes, duas vezes (~1,5 s), nível crítico;
  - `charged.wav` — notas subindo (~1 s), carregou.
  Timbre suave (tipo marimba/vidro): ataque macio, registro médio, leve eco e volume baixo (pico de -12 a -16 dBFS);
  a primeira versão, mais aguda e alta, soou estridente.
- Toca **quando o pop-up de alerta aparece** — se o alerta foi guardado durante tela cheia, o som espera junto.
  O resumo sob demanda não toca. Vários alertas juntos: toca o mais importante (crítico > baixo > carregou).
- `winsound.PlaySound(arquivo, SND_FILENAME | SND_ASYNC | SND_NODEFAULT)` em `sound.py`; qualquer erro é ignorado.
- Config `[sound]`: `enabled = true`; `low`, `critical`, `charged` opcionais com caminho de um `.wav` próprio.
  Item "Sons" (✓) no menu da bandeja regrava só a linha `enabled`. "Testar alerta" toca o som de aviso.
- `Alert` ganha `charged: bool` para distinguir o "carregou"; a escolha do som é função pura com teste.

## Fora do escopo
Controle de volume (o `winsound` não tem) e som por aparelho.
