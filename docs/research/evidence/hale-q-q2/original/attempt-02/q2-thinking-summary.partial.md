I'm planning a concise Portuguese report of roughly 2000 to 3000 words, organized into 17 sections that can be grouped, and I want to be careful with the math. Next I'm working out the primal problem: maximizing t subject to each trace term being at least t, with the measurement operators positive semidefinite and summing to the identity, and setting up the Lagrangian for it.

I'm now working through the dual of the problem, minimizing Tr Y subject to Y dominating each weighted state, and checking weak duality, which follows from the trace chain. For strong duality I'm using Slater's condition: the maximally mixed choice E_k = I/n is strictly feasible, so there's no gap and the dual is attained. I'm also noting that the minimax theorem, via Sion, lets me swap the max over measurements with the min over the weights.

I'm checking the case where Y is singular: a positive weight on a state is only allowed when that state lies along the same ray as Y's null-free direction, so the support of the weights is constrained to states sharing one ray.

Now I'm checking the singular case against the n=4 example: if the collision class {1,3} gets weight 1/2 each with Y set to ρ₁/2, the trace is 1/2, and I'm asking whether that value is actually dual-optimal for four states, which means comparing it against the primal minimax value.

Now I'm checking whether the singular-Y collision class at n=4 can actually reach 1/2 as the dual optimum. Each of the two collision states is bounded by 1/2 on its own, so the minimax value is at most 1/2, and I'm testing whether E₁+E₃ can hit trace 1 against ρ₁ while the remaining operators still clear the threshold.

I'm working out the n=4 minimax bound directly: the two collision states give a combined trace against the shared ray, and I'm checking whether the remaining operators can still clear the threshold.

I'm testing a symmetric choice of dual weights, giving the two identical collision states the same weight and the remaining pair equal weight, so the constraints reduce to a two-parameter problem. I'm also noting that merging the two equal states lets me fold their measurement operators together.

I'm working out the 3-outcome minimax for this qubit case, writing the dual objective as a trace over the weighted states and taking the symmetric weights a on the two outer states and b on the collision state. I'm setting up the Bloch-vector form of the dual constraints to compare the candidate values.

Now I'm checking the case where the weight on the two outer states is zero and the collision state carries the full weight, which gives c = 1/2 at the symmetric point. I'm asking whether some non-symmetric choice of weights can push the minimum below that, and I'm still comparing the trace bound against the minimax value for a general weighting.

I'm now comparing the minimax value for the four-state case against a lower bound from a projective measurement in the basis of ψ1 and its orthogonal complement, assigning ψ1 to whichever of the two weights is larger.

Now I'm checking whether the four-state minimax value can actually reach 1/2: that would require F = E1+E3 to fix ψ1, so G = I − F annihilates ψ1 and has to be a multiple of its projector on the complement.

I'm checking whether the four-state case can really reach 1/2: a projective measurement already shows that's impossible, since the overlap constraints with the rank-one remainder force a contradiction. So the minimax value has to be strictly below 1/2, and I still need to pin down the actual number.

I'm looking for a symmetry that swaps the states ψ₁ and ψ₃, which would let me reduce the n=4 minimax problem. The reflection x→−x on the Bloch sphere looks promising, since it can be realized as complex conjugation followed by a π rotation about z.

I'm checking that the reflection's action on the states works out: the conjugated, z-rotated version of each state lands on its mirror partner, and the map T(A) = σ_z Aᵀ σ_z keeps positivity, the identity, and the trace pairing intact.

I'm reasoning that the symmetry map T(A) = σ_z Aᵀ σ_z preserves positivity, the identity and the trace pairing, so I can replace any POVM by its mirror image and average the two, which can only help the minimum. The same averaging works on the dual side, so I can take the dual Y symmetric under T, which forces its Bloch vector to have no x-component.

I'm now considering whether the optimal weights are equalized across the support of the distribution, and I'm noting the complementarity condition that ties each positive weight to the same optimal trace value. Next I'm rewriting the general dual in Bloch-vector form, with the constraint that the trace bound must dominate each weighted state's contribution, and I'm recording that the minimax value reduces to a minimization over the weights and the Bloch vector of the dual operator.

I'm reducing the dual to a minimization over the weights and a Bloch vector w, with each state's constraint being p_k + |w − p_k b_k|. With uniform weights that gives an easy upper bound of 2/n, and I'm now turning to n=3 to look for an exact value.

I'm setting the symmetric dual weights for three states, with the remaining vector components fixed by the reflection symmetry. Then I'm writing the primal success conditions for the three Bloch vectors and using complementarity: each active outcome's dual constraint must hold with equality, so I can test the equalized guess.

Now I'm writing the completeness conditions for the three-state case: the kernel directions of each weighted constraint, the requirement that the POVM weights sum to 2 with their Bloch vectors cancelling, and the equal-success condition for the states with positive weight.

I'm setting the three-state symmetry conditions: the outer vector's y and z parts have to be antiparallel to the middle states' projections, so the POVM weights balance. Then I'm equating the two success probabilities, which ties α0 to α1, and I'm noting that dual optimality follows from complementarity once the primal value matches the dual value c.

I'm going to try solving the four-state case exactly, since the three-state case looks too messy to close in closed form. With b0 and b2 on the z-axis and b1 and b3 on the y-axis, I'll set the symmetric dual weights so that the outer pair has weight a0 and a2 and the y-axis pair shares weight b.

I'm checking whether a symmetry swaps the two outer states while fixing the middle one. A rotation by π about the y-axis does exactly that for the four-state set, so I can assume the two outer weights are equal and the dual vector has no z-component.

I'm reducing the four-state case using the symmetry that swaps the two outer states, so the two outer weights are equal and the dual has no z-component. That leaves a one-variable optimization over the outer weight a, with the middle weight fixed by the normalization constraint. I'm setting the two competing constraint terms equal to find the optimal w, and then reading off the resulting minimax value.

I'm substituting s = 1 − 3a into the expression for c and simplifying, and the algebra collapses to a constant: the s-terms cancel, leaving c = 2/9 for the four-state case.

I'm minimizing the expression over the outer weight, which gives a derivative condition that lands on s = 1/2, and then I'm checking that the resulting weights and w satisfy the ordering constraints. With those values, the first constraint term comes out to 4/9 and I'm now evaluating the second one, b + |w − b|.

I've got the dual value for n=4 at 4/9, achieved with a = 1/6, b = 1/3, and w = 2/9. Now I'm checking whether restricting to the symmetric set is really safe: the objective is convex and the reduction is symmetric, so a symmetric minimizer should exist. For negative w the first constraint is unchanged while the second gets worse, so I can drop that region; for w beyond b I still need to confirm the maximum stays minimized at the crossing point.

I'm now checking the four-state dual point by looking for a matching primal POVM: the kernel directions for the outer states are (0, −4/5, ±3/5), and the middle states both point along the y-axis.

I'm working out the four-state primal: with the outer POVM elements kernel-aligned to the dual and the middle ones along the y-axis, completeness gives α0 = 5/9 and β = 4/9. Each state's success then checks out at 4/9, so the minimax value for n=4 is exactly 4/9, matched by a primal POVM.

I'm checking whether the minimax POVM for n=4 is unique by applying complementarity: each positive-weight state's dual constraint must be tight on its support, so every optimal POVM element has to be proportional to the kernel projector for its state.

I'm checking the n=4 POVM against complementarity, which pins down the outer elements at α=5/9 and the middle ones at 4/9. Now I'm turning to n=3 and setting up symmetric unknowns: the weight q on the two side states, the dual vector w, and the constraints that tie each state's success to the common value.

Now I'm setting up the three-state primal conditions: the outer vector's y and z components, the weighted completeness sums for the two side states, and the equal-success requirement that ties the weights together.

I'm trying to pin down the n=3 case, where the symmetric unknowns are too tangled to solve in closed form. I'll aim for bounds instead: a concrete POVM for a lower bound, and a dual choice of weights for an upper bound.

Now I'm checking the n=3 case numerically with the standard measurement: the outcome probabilities come out to about 0.829 for the first state and 0.5295 for each of the other two, so that measurement gives a minimum of roughly 0.5295. I'm now testing whether a different weighting of the dual can push the bound higher, starting from a uniform split that gives about 0.6315.

I'm testing a different dual weighting for the three-state case, with p0 set to 0.2 and q to 0.4, and checking how the two constraint terms trade off as I vary the dual vector.

I'm testing a few more trial values for the shift u and v in the three-state dual, comparing the two constraint terms, and the best I get so far is about 0.6015.

I'm trying a few weightings for the three-state dual, moving p0 and q around to see how the two constraint terms trade off. Raising p0 to 0.25 or lowering it to 0.15 makes the bound worse, so the best region seems to sit near p0 ≈ 0.2. I'll fine-tune with p0 = 0.21 and q = 0.395.

I'm testing a shifted dual vector for the three-state case, with the y-component at 0.25 and the z-component at −0.11, and the two constraint terms come out to about 0.593 and 0.616. Moving the components the other way, toward 0.26 and −0.13, makes the second term worse, so I'm trying a smaller y-shift instead.

I'm testing a slightly different dual point for the three-state case, with p0 = 1/5 and q = 2/5 and the y-shift at 1/4, and the first constraint term works out to about 0.606. The second term lands near 0.590, so the maximum of the two is about 0.606, which gives a rational upper bound that I still need to make exact.

I'm checking the three-state dual point with p0 = 1/5 and q = 2/5, with w = (0, 1/4, −1/10), and the second constraint term works out to about 0.5905, so the bound is set by the first term near 0.6062. I'm now verifying the squared distance terms for the first constraint by hand, and they add up to 17/400, which confirms that value.

I've verified the n=3 dual certificate exactly: the squared distances work out to 17/400 and 61/400, so the bound is 2/5 + √17/20. Next I'm weighing whether to try building a matching primal POVM for n=3 from complementarity, and I'm leaning toward leaving that open for now.

I'm noting the general bounds now: the lower bound is 4/(3n) from the symmetric measurement, and the upper bound is the optimal discrimination probability, so the asymptotic scaling sits between those two.

I'm noting that the equatorial case has minimax value 2/n, since the upper bound follows from the optimal discrimination probability being at most 2/n, though the covariance argument still needs to be spelled out. For the asymptotic picture I'm leaving open whether n times the minimax value converges or can be bounded below 2 by a fixed margin, and I can only state for now that it lies between 4/3 and 2.

I'm now checking the equatorial case: the upper bound comes from the fact that the summed success probabilities can't exceed 2, so the minimum is at most the average of 2/n, and the lower bound comes from a covariant POVM whose elements sum to the identity because the phases cancel. I'm also noting that the n=2 POVM is unique, and that n=1 is trivial.

I'm checking the bounds for the general case now: the lower bound of 4/(3n) from the symmetric measurement holds for every n of at least 3, and the upper bound is the optimal discrimination probability. I'm also noting that the hashes and certificate references come from the manifest rather than from the blobs themselves, and that the uniqueness assumption behind the "strictly lower" claim for n=3 still needs to be consistent with the rest of the analysis.

I'm now settling on the write-up: it's going to be in Portuguese, concise, with classification tags and the Q2b protocol, closing on the end marker.

