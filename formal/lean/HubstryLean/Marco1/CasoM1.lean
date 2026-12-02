import HubstryLean.Fichas.Marco1

/-!
# Caso `m = 1` — Composição do quantizador de arredondamento (`R_1 ∘ R_n = R_1`)

Prova formal da Afirmação 1.2 do Marco 1 (`r1_comp_rn_intervalo_provado` e
`r1_comp_rn_circulo_provado`), estabelecendo que, para `m = 1` e todo `n ≥ 1`,
o quantizador de arredondamento `R_1` é constante igual a `0` tanto no intervalo `[0, 1)`
quanto no círculo `AddCircle (1 : ℝ)`, de modo que `R_1 ∘ R_n = R_1` em todo ponto.

Referências no repositório:
- `quantum/quantizer_composition.py` (`round_interval`, `round_circle`, `round_equivalent`)
- `docs/research/quantizer-composition-2026-10.md` (Seções 2 e 3)
-/

noncomputable section

open Set

namespace HubstryLean

/-- Lema auxiliar: para `n ≥ 1` e `x ≥ 0`, `R_n_intervalo n x ≥ 0`. -/
lemma r_n_intervalo_nonneg (n : ℕ) (hn : 1 ≤ n) {x : ℝ} (hx : 0 ≤ x) :
    0 ≤ R_n_intervalo n x := by
  unfold R_n_intervalo
  have hn_pos : (0 : ℝ) < (n : ℝ) := by positivity
  apply div_nonneg _ (le_of_lt hn_pos)
  have h1 : (0 : ℤ) ≤ ⌊(n : ℝ) * x + 1 / 2⌋ := by
    rw [Int.le_floor]
    push_cast
    positivity
  have h2 : (0 : ℤ) ≤ (n : ℤ) - 1 := by omega
  have hmin : (0 : ℤ) ≤ min ⌊(n : ℝ) * x + 1 / 2⌋ ((n : ℤ) - 1) := le_min h1 h2
  exact_mod_cast hmin

/-- Lema auxiliar: para todo `y ≥ 0`, `R_n_intervalo 1 y = 0`.
Em particular, `R_1` é constante igual a `0` em `[0, 1)`. -/
lemma r1_intervalo_eq_zero {y : ℝ} (hy : 0 ≤ y) :
    R_n_intervalo 1 y = 0 := by
  unfold R_n_intervalo
  simp only [Nat.cast_one, one_mul, sub_self, div_one]
  have h1 : (0 : ℤ) ≤ ⌊y + 1 / 2⌋ := by
    rw [Int.le_floor]
    push_cast
    linarith
  have hmin : min ⌊y + 1 / 2⌋ 0 = 0 := min_eq_right h1
  exact_mod_cast hmin

/-- **Caso `m = 1` no intervalo (Afirmação 1.2a):** Para `m = 1` e todo `n ≥ 1`, `R_1` é
constante igual a `0` em `[0, 1)`, de modo que `R_1 ∘ R_n = R_1` em todo ponto de `[0, 1)`.

Formaliza a Afirmação 1.2a da ficha `HubstryLean/Fichas/Marco1.lean`, correspondente a:
- `quantum/quantizer_composition.py` (`round_interval`, `round_equivalent`, docstring *"For m = 1, R_1 is constant, so R_1 o R_n = R_1 for every n"*);
- `docs/research/quantizer-composition-2026-10.md`, Seção 2 (*Definições*) e Seção 3 (*Resultados e situação*, tabela *"Caso m = 1: R_1 é constante; R_1∘R_n = R_1 para todo n"*). -/
theorem r1_comp_rn_intervalo_provado (n : ℕ) (hn : 1 ≤ n) :
    ∀ x ∈ Ico (0 : ℝ) 1, R_n_intervalo 1 (R_n_intervalo n x) = R_n_intervalo 1 x := by
  intro x hx
  have hx0 : 0 ≤ x := hx.1
  have hrn0 : 0 ≤ R_n_intervalo n x := r_n_intervalo_nonneg n hn hx0
  rw [r1_intervalo_eq_zero hrn0, r1_intervalo_eq_zero hx0]

/-- Lema auxiliar: para todo `x : ℝ`, a projeção de `R_n_real 1 x` em `AddCircle (1 : ℝ)` é `0`,
pois `R_n_real 1 x = ⌊x + 1/2⌋` é um inteiro. -/
lemma r1_real_coe_addCircle (x : ℝ) :
    ((R_n_real 1 x : ℝ) : AddCircle (1 : ℝ)) = 0 := by
  unfold R_n_real
  simp only [Nat.cast_one, one_mul, div_one]
  rw [QuotientAddGroup.eq_zero_iff, AddSubgroup.mem_zmultiples_iff]
  exact ⟨⌊x + 1 / 2⌋, by simp [zsmul_one]⟩

/-- Lema auxiliar: para todo `x : AddCircle (1 : ℝ)`, `R_n_circulo 1 x = 0`. -/
lemma r1_circulo_eq_zero (x : AddCircle (1 : ℝ)) :
    R_n_circulo 1 x = 0 := by
  unfold R_n_circulo AddCircle.liftIco
  simp only [Function.comp_apply, restrict_apply]
  exact r1_real_coe_addCircle _

/-- **Caso `m = 1` no círculo (Afirmação 1.2b):** Para `m = 1` e todo `n ≥ 1`, `R_1` é
constante igual a `0` no círculo `AddCircle (1 : ℝ)`, de modo que `R_1 ∘ R_n = R_1` em todo
ponto de `AddCircle (1 : ℝ)`.

Formaliza a Afirmação 1.2b da ficha `HubstryLean/Fichas/Marco1.lean`, correspondente a:
- `quantum/quantizer_composition.py` (`round_circle`, `round_equivalent`, docstring *"For m = 1, R_1 is constant, so R_1 o R_n = R_1 for every n"*);
- `docs/research/quantizer-composition-2026-10.md`, Seção 2 (*Definições*) e Seção 3 (*Resultados e situação*, tabela *"Caso m = 1: R_1 é constante; R_1∘R_n = R_1 para todo n"*). -/
theorem r1_comp_rn_circulo_provado (n : ℕ) (hn : 1 ≤ n) :
    ∀ x : AddCircle (1 : ℝ), R_n_circulo 1 (R_n_circulo n x) = R_n_circulo 1 x := by
  have _ := hn
  intro x
  rw [r1_circulo_eq_zero, r1_circulo_eq_zero]

end HubstryLean
