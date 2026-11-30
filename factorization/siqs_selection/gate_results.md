# Norm-size screens on sixteen 96-bit streams

Every configured cutoff through 48 bits lost both earlier factorizations obtained with the unrestricted height-four search. The 48-bit cutoff did remove 93.23% of general smoothness checks across the full streams. It retained 29 of the 149 smooth unit quotients, and all sixteen streams then first factored at their native endpoint. With unrestricted height four, two endpoints moved earlier and the sum of coordinate positions fell from 14,243,400 to 14,052,750 (1.34%). These are coordinate and operation counts. [Per-stream endpoints](gate_streams.tsv) · [Aggregate counts](gate_summary.tsv)

| H=4 gate | General screens through each run's first split | Full-stream smooth unit quotients | Streams beating native |
|---|---:|---:|---:|
| At most the factor-base maximum | 0 | 0 | 0/16 |
| At most 32 or 36 bits | 0 | 0 | 0/16 |
| At most 40 bits | 23 | 1 | 0/16 |
| At most 44 bits | 412 | 3 | 0/16 |
| At most 48 bits | 6,466 | 29 | 0/16 |
| Unrestricted | 93,506 | 149 | 2/16 |

The exact small-norm theorem is valid, but the largest factor-base prime ranged from 2,221 to 2,689 and no generated quotient satisfied $0<|q|\le B$. For positive $q$ or negative $q$, the gate $|q|\le B$ requires the same narrow interval $Dy^2-rB\le x^2\le Dy^2+rB$. At larger cutoffs the cost of generating and sizing points persists. For example, through the first productive positions, the 48-bit policy generated 95,220 points to select its 6,466 general screens. [Proof and frozen grid](gate_protocol.md) · [Implementation](gate_replay.py)

The prespecified development rule selected the exact $B$ gate at height one and the unrestricted search at height four. Both historical improvements fell in the eight development streams. None of the eight reserved streams improved on native at either height even with unrestricted search. At height four, the reserved streams generated 47,035 points through the first native split. A 48-bit cutoff retained 1,831 of those screens, while the chosen unrestricted rule kept them all. Where the unrestricted method saves zero native positions, the retained-saving ratio in the ledger is defined as one by convention. The absolute saving there is zero. [Frozen split](gate_design.json) · [All cutoffs on each split](gate_summary.tsv)
