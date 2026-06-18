# fomc-quant

**Como um quant lê a decisão do FOMC.** Uma ferramenta open-source que transforma
um comunicado do Fed + o *Summary of Economic Projections* (o dot plot) em sinais
de decisão: a assimetria moda-vs-mediana dos pontos, o juro real ex-ante (Fisher),
a regra de Taylor a partir do SEP, e a remoção do *forward guidance* medida no
texto — e ainda escreve sozinha o thread pronto pra publicar.

> *A quant's lens on an FOMC decision. Levels in, decision-grade signals out — the
> dot plot's hawkish skew, an ex-ante real policy rate, a Taylor benchmark, and
> forward-guidance removal as a measurable text signal — plus an auto-generated
> thread. Zero runtime dependencies.*

```
$ pytest tests/
=========================== 85 passed in 0.16s ============================
```

> **Verificado antes de uma linha de código.** Cada identidade algébrica e cada
> *golden vector* abaixo passou por um workflow multi-agente adversarial — um
> painel de design em 3 ângulos, síntese numa spec canônica, e **um verificador
> cético por identidade** tentando refutá-la — *antes* de a implementação existir.
> Depois, um segundo workflow revisou o código (math / numérico / API / testes /
> integridade), com cada achado verificado antes de aplicado.

## A decisão do FOMC em 10 segundos

Oito vezes por ano o Fed decide a faixa-alvo dos *fed funds*; quatro vezes publica
o **SEP**, cujo centro é o *dot plot* — a projeção de cada dirigente para o juro de
fim de ano. O mercado lê o nível ("o Fed manteve"). Um quant lê a **distribuição**:
onde a mediana difere da moda, quão restritiva a política realmente é, e o que o
comunicado parou de dizer.

## A leitura de 17/06/2026 (saída real da ferramenta)

Decisão: **manutenção** da faixa em **3,50–3,75%** (ponto médio 3,625%), voto
**12–0**, unânime. Comunicado curto que **removeu o forward guidance** e fecha em
*"The Committee will deliver price stability."*

| SEP (mediana) | 2026 | 2027 | 2028 | Longo prazo |
|---|---|---|---|---|
| **PIB %** | 2,2 | 2,3 | 2,2 | 2,0 |
| **Desemprego %** | 4,3 | 4,3 | 4,2 | 4,2 |
| **PCE %** | 3,6 | 2,3 | 2,0 | 2,0 |
| **Fed funds % (impresso)** | 3,8 | 3,6 | 3,4 | 3,1 |

**1. O dot plot é assimétrico — a moda é HOLD, a mediana já é ALTA**
Em 2026 a **moda** é 3,625% (8 dirigentes, manutenção) mas a **mediana precisa** é
**3,750%** — um aperto já embutido. Em torno do juro atual: **9 acima, 8 no nível,
1 abaixo** → skew hawkish **+0,44**. A manchete cita a moda; a mediana precifica
+12,5bp até o fim de 2026.

**2. "Hawkish", mas não restritiva**
Ponto médio 3,625% deflacionado pelo PCE do SEP (3,6%) = **+0,02% real** (Fisher) —
perto de ZERO. Contra o CPI realizado de 4,2% (mesa, Bloomberg): **−0,55% real,
NEGATIVO**. A regra de Taylor (r\* = 1,0625 tirado do dot de longo prazo) prescreve
**~7,2%** (PCE); o juro atual está **+3,5pp ABAIXO** da própria regra. O aperto foi
retórico, não está no nível.

**3. O Fed largou o forward guidance**
Comunicado de **114 palavras** vs ~225 do template da era do guidance (~49% mais
curto), com **8** frases de orientação futura removidas — um sinal *hawkish por
omissão* que dá pra contar.

> **Rebanho vs quant:** o rebanho lê "o Fed manteve e soou duro". O quant vê uma
> distribuição de pontos cuja **mediana já é alta**, um juro real **perto de zero**,
> um nível **abaixo da própria regra de Taylor**, e um comunicado que trocou
> orientação por contundência. A dureza estava na comunicação — e o *forward
> guidance* virou improviso.

## As métricas (e o conceito por trás)

| Função | Fórmula | Conceito |
|---|---|---|
| `fisher_real_rate(i, π)` | (1+i)/(1+π) − 1 | Equação de Fisher (juro real ex-ante) — CFA Nível I |
| `precise_median(dots)` | mediana exata (Fraction) | Tendência central do dot plot, sem perda de precisão |
| `printed_median(dots)` | half-up p/ 1 casa (Decimal) | Reproduz a mediana **impressa** do SEP (3,8/3,6/3,4/3,1) |
| `hawkish_skew(dots, pivô)` | (acima − abaixo)/n | Assimetria hawkish/dovish dos pontos ∈ [−1, 1] |
| `neutral_real_rate(LR, π*)` | dot de longo prazo − meta | Juro neutro real r\* implícito no SEP |
| `taylor_rate(π, r*, hiato)` | r\* + π + 1,5(π−π\*) + 0,5·hiato | Regra de Taylor (benchmark de política) |
| `taylor_gap(atual, i*)` | i\* − atual | Postura vs regra (+ = mais frouxo que a regra) |
| `implied_move_bp(med, atual)` | (mediana − atual)·100 | Caminho implícito do dot, em bp |
| `forward_guidance_score(texto)` | contagem do léxico | Intensidade de orientação futura (texto) |

Cada uma é aritmética exata, testada por **identidade algébrica** (ex.:
`naive − fisher == fisher·π/100`; `printed_median` arredonda a mediana precisa de
volta ao SEP impresso; skew 100% acima → +1; Taylor com π=meta e hiato=0 →
neutro+meta) mais *golden values* desta reunião.

## Começando

```bash
pip install -r requirements.txt          # núcleo sem dependências; pytest p/ testes
pytest tests/                            # 85 passed
PYTHONPATH=. python examples/decode_decision.py     # brief + thread + post EN
PYTHONPATH=. python examples/dotplot_ascii.py       # o dot plot em ASCII
PYTHONPATH=. python examples/real_rate_vs_taylor.py # juro real & gap de Taylor
```

## A API em 30 segundos

```python
import fomc
snap = fomc.load_snapshot("data/fomc_2026-06-17.json")

fomc.precise_median(snap.dots_for("2026"))     # Fraction(15, 4)  -> 3.75
fomc.printed_median(snap.dots_for("2026"))     # 3.8  (== SEP impresso)
fomc.hawkish_skew(snap.dots_for("2026"), 3.625)  # 0.4444  (9 acima, 1 abaixo)
fomc.fisher_real_rate(3.625, 3.6)              # +0.0241  (juro real ~ 0)
print(fomc.render_markdown(snap))              # o brief didático
print(fomc.render_all(snap))                   # thread PT + post EN
```

## As identidades que de fato testamos

* **Round-trip do SEP (keystone):** `printed_median(dots)` (Decimal half-up)
  reproduz a mediana **impressa** do Fed (3,8/3,6/3,4/3,1) a partir da mediana
  precisa por Fraction — se uma contagem de pontos estivesse errada, o
  arredondamento não fecharia.
* **Cross-term de Fisher:** `naive − fisher == fisher·π/100` exato; e o limite
  **não** é o ingênuo "fisher ≤ naive" (com juro real negativo, inverte) — só vale
  a forma direcional `sign(naive−fisher)==sign(fisher·π)`.
* **Conservação da partição:** `acima + nível + abaixo == n`; skew ∈ [−1, 1]; e o
  sinal segue a **mediana**, não a média (em 2027 o skew é 0 mas a média < pivô).
* **Caminho implícito:** usa a mediana **precisa**, nunca a impressa — a impressa
  corromperia o caminho (vira +17,5/−2,5/−22,5 e troca o sinal de 2027).
* **Decimal half-up ≠ `round()`:** 3,05→3,1, 2,675→2,68 (o `round()` do Python dá
  3,0 e 2,67).
* **Texto exato:** cada frase do léxico de *forward guidance* aparece 0× no
  comunicado de junho e 1× no template; contagem de palavras 114 vs 225.

## Como isto foi construído

1. **Spec adversarial.** Um workflow multi-agente: painel de design em 3 ângulos
   (econ/CFA, numérico, mesa) → síntese numa spec canônica (módulos + identidades
   + golden vectors) → **um verificador cético por identidade** tentando refutá-la.
   Das 17 identidades, 9 passaram intactas, 7 foram corrigidas e 1 refutada — *antes*
   de existir código (ex.: o limite de Fisher foi trocado pela forma direcional; o
   sinal do skew foi atrelado à mediana, não à média; tolerâncias relativas viraram
   combinadas onde havia cancelamento).
2. **Implementação contra a spec verificada**, com os literais pré-conferidos
   contra a implementação real antes de escrever os testes.
3. **Code review adversarial.** Um segundo workflow revisou o código em cinco
   dimensões (math / numérico / API / testes / integridade); dos 15 achados, os
   15 foram confirmados por um cético independente e aplicados — entre eles, um
   rótulo "NEGATIVO" do juro real que estava fixo no texto em vez de seguir o
   sinal, e dois *offsets* do corredor que eram digitados à mão em vez de
   derivados do snapshot.

## O que **não** está aqui (ainda)

* **v0.2.0** — parser direto do PDF do comunicado + da tabela do SEP (hoje o
  snapshot é conferido à mão em `data/*.json`).
* **v0.2.0 alt** — série histórica de dots para *z-scores* de revisão entre reuniões
  (quão incomum é este skew?).
* **v0.3.0** — saída em gráfico (dot plot renderizado, leque do caminho implícito).
* **Mercado** — encaixar a curva de *fed funds futures* contra a mediana do dot (o
  prêmio que a mesa precifica vs o que o comitê projeta).

## Repositórios relacionados

Parte de um portfólio de ferramentas quant from-scratch, testadas por identidade
e verificadas por um workflow multi-agente adversarial. Irmão aplicado do
[`focus-quant`](https://github.com/sauloduttra/focus-quant) (o Boletim Focus do
Banco Central). Pilar de juros:
[`tvm-lab`](https://github.com/sauloduttra/tvm-lab) ·
[`fixedalt-lab`](https://github.com/sauloduttra/fixedalt-lab) ·
[`shortrate-lab`](https://github.com/sauloduttra/shortrate-lab) ·
[`g2pp-lab`](https://github.com/sauloduttra/g2pp-lab) ·
[`credit-lab`](https://github.com/sauloduttra/credit-lab)

## Referências

* FOMC statement & Implementation Note, 17 jun 2026 (Federal Reserve).
* Summary of Economic Projections (dot plot), jun 2026 (Federal Reserve).
* J. B. Taylor, *Discretion versus policy rules in practice* (1993) — o `taylor_rate`
  usa por padrão um peso **agressivo** de 1,5 no hiato de inflação (passe
  `inflation_weight=0.5` para a regra original de 1993).
* I. Fisher, *The Theory of Interest* (1930) — equação de Fisher.

## Aviso

`fomc-quant` é uma ferramenta **educacional e analítica**. As projeções do SEP são
do **FOMC**; CPI realizado, DXY e precificação de mercado citados são **observações
de mesa (Bloomberg), não oficiais do Fed**; o comunicado-base é um **template
representativo** da era do *forward guidance*, não uma publicação histórica
literal. Nada aqui é **recomendação de investimento**.

## Licença
MIT.
