import HubstryLean.Fichas.Marco1

/-!
# Teorema 1 — Composição de quantizadores de piso (`Q_m ∘ Q_n = Q_m ⇔ m ∣ n`)

Prova formal da Afirmação 1.1 do Marco 1 (`teorema1_piso_provado`), estabelecendo que,
para `m ≥ 1` e `n ≥ 1`, a composição dos quantizadores uniformes de piso `Q_m ∘ Q_n`
coincide pontualmente com `Q_m` em todo o intervalo `[0, 1)` se e somente se `m` divide `n`.

Referências no repositório:
- `quantum/quantizer_composition.py` (`floor_q`, `floor_equivalent`)
- `docs/research/quantizer-composition-2026-10.md` (Seções 2 e 3)
-/

noncomputable section

open Set

namespace HubstryLean

/-- Lema auxiliar: se `1 ≤ q` em `ℕ` e `y : ℝ`, então `⌊(⌊(q : ℝ) * y⌋ : ℝ) / (q : ℝ)⌋ = ⌊y⌋`.
Corresponde à identidade `⌊⌊q * y⌋ / q⌋ = ⌊y⌋` para inteiros positivos `q`. -/
lemma floor_floor_mul_div (y : ℝ) (q : ℕ) (hq : 1 ≤ q) :
    ⌊(⌊(q : ℝ) * y⌋ : ℝ) / (q : ℝ)⌋ = ⌊y⌋ := by
  have hq_pos : (0 : ℝ) < (q : ℝ) := by positivity
  rw [Int.floor_eq_iff]
  constructor
  · rw [le_div_iff₀ hq_pos]
    have h1 : (⌊y⌋ : ℝ) ≤ y := Int.floor_le y
    have h2 : ((q : ℤ) * ⌊y⌋ : ℝ) ≤ (q : ℝ) * y := by
      push_cast
      exact mul_le_mul_of_nonneg_left h1 (by positivity)
    have h3 : (q : ℤ) * ⌊y⌋ ≤ ⌊(q : ℝ) * y⌋ := Int.le_floor.mpr (by exact_mod_cast h2)
    have h4 : ((⌊y⌋ : ℝ) * (q : ℝ)) = (((q : ℤ) * ⌊y⌋ : ℤ) : ℝ) := by push_cast; ring
    rw [h4]
    exact_mod_cast h3
  · rw [div_lt_iff₀ hq_pos]
    have h1 : y < (⌊y⌋ : ℝ) + 1 := Int.lt_floor_add_one y
    have h2 : (q : ℝ) * y < (q : ℝ) * ((⌊y⌋ : ℝ) + 1) := mul_lt_mul_of_pos_left h1 hq_pos
    have h3 : (⌊(q : ℝ) * y⌋ : ℝ) ≤ (q : ℝ) * y := Int.floor_le ((q : ℝ) * y)
    linarith

/-- Direção da suficiência do Teorema 1: se `m ∣ n` (com `m ≥ 1`, `n ≥ 1`), então
`Q_n m (Q_n n x) = Q_n m x` para todo `x : ℝ`. -/
lemma q_comp_eq_of_dvd (m n : ℕ) (hm : 1 ≤ m) (hn : 1 ≤ n) (hdvd : m ∣ n) (x : ℝ) :
    Q_n m (Q_n n x) = Q_n m x := by
  rcases hdvd with ⟨q, rfl⟩
  have hq : 1 ≤ q := by
    by_contra h
    push_neg at h
    interval_cases q
    omega
  have hm_pos : (m : ℝ) ≠ 0 := by positivity
  have hq_pos : (q : ℝ) ≠ 0 := by positivity
  unfold Q_n
  congr 1
  congr 1
  have h_arg : (m : ℝ) * ((⌊((m * q : ℕ) : ℝ) * x⌋ : ℝ) / ((m * q : ℕ) : ℝ)) =
      (⌊(q : ℝ) * ((m : ℝ) * x)⌋ : ℝ) / (q : ℝ) := by
    push_cast
    have h_mul : (m : ℝ) * (q : ℝ) * x = (q : ℝ) * ((m : ℝ) * x) := by ring
    rw [h_mul]
    field_simp [hm_pos, hq_pos]
    ring
  rw [h_arg]
  exact floor_floor_mul_div ((m : ℝ) * x) q hq

/-- Direção da necessidade do Teorema 1: se `Q_n m (Q_n n x) = Q_n m x` para todo `x ∈ [0, 1)`
(com `m ≥ 1`, `n ≥ 1`), então `m ∣ n`. -/
lemma dvd_of_q_comp_eq (m n : ℕ) (hm : 1 ≤ m) (hn : 1 ≤ n)
    (h : ∀ x ∈ Ico (0 : ℝ) 1, Q_n m (Q_n n x) = Q_n m x) : m ∣ n := by
  have hm_pos : (0 : ℝ) < (m : ℝ) := by positivity
  have hn_pos : (0 : ℝ) < (n : ℝ) := by positivity
  have hm_ne : (m : ℝ) ≠ 0 := ne_of_gt hm_pos
  have hn_ne : (n : ℝ) ≠ 0 := ne_of_gt hn_pos
  by_contra hndvd
  have hrem_pos : 0 < n % m := Nat.pos_of_ne_zero (fun h0 => hndvd (Nat.dvd_of_mod_eq_zero h0))
  have hrem_lt : n % m < m := Nat.mod_lt n (by omega)
  have hdiv_mod : m * (n / m) + n % m = n := Nat.div_add_mod n m
  set x0 : ℝ := 1 / (m : ℝ)
  by_cases hm1 : m = 1
  · subst hm1
    exact hndvd ( one_dvd n )
  · have hm2 : 2 ≤ m := by omega
    have hx0_mem : x0 ∈ Ico (0 : ℝ) 1 := by
      refine ⟨by positivity, ?_⟩
      rw [div_lt_iff₀ hm_pos]
      have : (1 : ℝ) < (m : ℝ) := by exact_mod_cast hm2
      linarith
    have hx0_eq := h x0 hx0_mem
    unfold Q_n at hx0_eq
    have h_rhs_floor : ⌊(m : ℝ) * x0⌋ = 1 := by
      have : (m : ℝ) * x0 = 1 := mul_one_div_cancel hm_ne
      rw [this, Int.floor_one]
    have h_nx0_floor : ⌊(n : ℝ) * x0⌋ = (n / m : ℕ) := by
      rw [Int.floor_eq_iff]
      constructor
      · change ((n / m : ℕ) : ℝ) ≤ (n : ℝ) * (1 / (m : ℝ))
        rw [mul_one_div, le_div_iff₀ hm_pos]
        have : (n / m) * m ≤ n := Nat.div_mul_le_self n m
        exact_mod_cast this
      · change (n : ℝ) * (1 / (m : ℝ)) < ((n / m : ℕ) : ℝ) + 1
        rw [mul_one_div, div_lt_iff₀ hm_pos]
        have : n < (n / m + 1) * m := by
          calc n = m * (n / m) + n % m := hdiv_mod.symm
            _ < m * (n / m) + m := by omega
            _ = (n / m + 1) * m := by ring
        exact_mod_cast this
    have h_lhs_floor : ⌊(m : ℝ) * ((⌊(n : ℝ) * x0⌋ : ℝ) / (n : ℝ))⌋ = 0 := by
      rw [h_nx0_floor]
      rw [Int.floor_eq_iff]
      constructor
      · simp only [Int.cast_zero]
        positivity
      · simp only [Int.cast_zero, zero_add]
        have h_lt : (m : ℝ) * ((n / m : ℕ) : ℝ) < (n : ℝ) := by
          have : m * (n / m) < n := by omega
          exact_mod_cast this
        rw [ ← mul_div_assoc, div_lt_iff₀ hn_pos, one_mul]
        exact h_lt
    rw [h_lhs_floor, h_rhs_floor] at hx0_eq
    have : (0 : ℝ) = 1 := by
      have h_mul := congr_arg (· * (m : ℝ)) hx0_eq
      dsimp at h_mul
      rw [div_mul_cancel₀ _ hm_ne, div_mul_cancel₀ _ hm_ne] at h_mul
      exact_mod_cast h_mul
    norm_num at this

/-- **Teorema 1 (Afirmação 1.1):** Para grades de tamanhos `m ≥ 1` e `n ≥ 1`, a composição dos
quantizadores de piso `Q_m ∘ Q_n` coincide pontualmente com `Q_m` em todo o intervalo `[0, 1)`
se e somente se `m` divide `n`.

Formaliza a Afirmação 1.1 da ficha `HubstryLean/Fichas/Marco1.lean`, correspondente a:
- `quantum/quantizer_composition.py` (`floor_q`, `floor_equivalent`, docstring *"Theorem 1 (floor): Q_m o Q_n = Q_m pointwise <=> m | n"*);
- `docs/research/quantizer-composition-2026-10.md`, Seção 2 (*Definições*) e Seção 3 (*Resultados e situação*, tabela *"Teorema 1 (piso): Q_m∘Q_n = Q_m ⇔ m divide n"*). -/
theorem teorema1_piso_provado (m n : ℕ) (hm : 1 ≤ m) (hn : 1 ≤ n) :
    (∀ x ∈ Ico (0 : ℝ) 1, Q_n m (Q_n n x) = Q_n m x) ↔ m ∣ n :=
  ⟨dvd_of_q_comp_eq m n hm hn, fun hdvd x _ => q_comp_eq_of_dvd m n hm hn hdvd x⟩

end HubstryLean
