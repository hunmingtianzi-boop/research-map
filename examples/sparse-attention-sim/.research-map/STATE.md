---
schema_version: "1.0"
mode: "state_md"
project_id: "proj-sparse-attn-sim"
domain: "compute_sim"
title: "Block-Sparse FlashAttention Triton Kernel Scaling & Numerical Stability"
north_star: "Can a hybrid sink + local-window + top-k block-sparse Triton attention kernel achieve >=1.75x H100 wall-clock speedup at 64K-128K context while keeping multi-seed perplexity degradation <=0.5% and zero FP16/BF16 overflow?"
cold_start_summary: "Completed precision stability sweep, Triton tile-size benchmarking on H100-80GB SXM5, and 5-seed downstream ablations at 64K context: (1) folded pure-FP16 accumulator branch due to log-sum-exp overflow above 32K (N-EXP-FP16) and folded 16x16 fine-block branch due to Tensor Core underutilization (N-H-SMALLTILE); (2) locked BF16-in/FP32-acc 64x64 block-sparse Triton v2 baseline at 1.84x speedup (N-BASE-TRITON, ADR-001) and locked 5-seed RULER/PG-19 quality parity at 87.5% sparsity (N-EXP-ABL, ADR-002); (3) currently profiling 128K ring-attention communication overlap (N-ACT-128K)."
sync_seq: 8
updated_at: "2026-11-27T17:15:00Z"
---

## L0 Pulse
64K H100 throughput target (1.84x vs FlashAttn-2 dense) and 5-seed PPL/RULER parity (+0.04 PPL, 98.7% recall) are locked; active frontier is 128K multi-GPU ring overlap.

## L1 Deltas (Max 3)
- [DELTA:lock] [NODE:N-EXP-ABL] Locked 5-seed (11..55) PG-19 & RULER-64K ablation: +0.04 PPL delta (0.38% rel) and 98.7% needle recall at 87.5% block sparsity [ANCHOR:ANC-SIM-03]
- [DELTA:fold] [NODE:N-H-SMALLTILE] Folded 16x16 fine-grained tile hypothesis after Nsight Compute confirmed 0.61x dense throughput from warp stall & bank conflicts [ANCHOR:ANC-SIM-04]
- [DELTA:advance] [NODE:N-ACT-128K] Launched 4xH100 NVLink ring-block-sparse overlap sweep at seq_len=131072 to eliminate routing gather tail latency [ANCHOR:ANC-SIM-05]

## Territories & Frontier Nodes
### [T-STAB] Precision & Online-Softmax Stability — Which accumulator & log-sum-exp rescaling precision guarantees zero NaN/Inf up to 128K tokens?
- [NODE:N-Q1] [STATUS:active] [KIND:question] **Long-Context Online-Softmax Precision & Rescaling Bound** (conf: 0.91) — Establish safe accumulator and KV quantization envelopes under high-magnitude rotary attention sink logits. [ANCHOR:ANC-SIM-01,ANC-SIM-02] [ADR:ADR-001]
- [NODE:N-EXPL-QUANT] [STATUS:exploring] [KIND:hypothesis] **Per-Block FP8 (E4M3) KV-Cache Dequantization Error Bound** (conf: 0.46) — Investigate per-64-token block scaling factor in E4M3 to halve 128K KV bandwidth while retaining FP32 softmax accumulation. [ANCHOR:-] [ADR:-]
### [T-QUALITY] Multi-Seed Long-Context Recall & PPL — Does sink + local + top-k routing preserve perplexity and multi-needle retrieval across random seeds?
- [NODE:N-ACT-128K] [STATUS:active] [KIND:experiment] **128K 4xH100 Ring-Block-Sparse KV Exchange Overlap Sweep** (conf: 0.68) — Extending locked single-GPU 64K kernel to 128K sequence length across 4xH100 with asynchronous NCCL P2P ring KV block prefetch. [ANCHOR:ANC-SIM-05] [ADR:-]

## Folded Dead-Ends (Archive)
- [NODE:N-EXP-FP16] [STATUS:folded] [TERRITORY:T-STAB] **Pure FP16 Accumulator & Exp2 Fast-Math Online Softmax Branch** | FoldReason: FP16 running denominator l_i overflowed (65504 max) at seq_len=32768 on attention-sink heads 3 and 19 across all 3 seeds, producing cascading NaNs in backward dQ/dK. | Salvage: Proved register savings from FP16 l_i (only 4 regs/thread) cannot justify overflow risk; mandated unconditional FP32 online log-sum-exp & output accumulation in all subsequent kernels. [ANCHOR:ANC-SIM-01] [LEDGER:L-002]
- [NODE:N-H-SMALLTILE] [STATUS:folded] [TERRITORY:T-THROUGHPUT] **Fine-Grained 16x16 Block-Sparse Mask for Higher Recall Efficiency** | FoldReason: 16x16 tiles starved H100 WGMMA (m64n64k16) instructions, dropping Tensor Core utilization to 24.8% and slowing wall-clock execution to 0.61x of dense FlashAttention-2 despite 87.5% theoretical FLOP reduction. | Salvage: Established hardware floor BM>=64, BN>=64 for H100 WGMMA Hopper kernels; fine-grained selectivity within a 64-token tile should use intra-tile bitmasks rather than 16x16 outer gathers. [ANCHOR:ANC-SIM-04] [LEDGER:L-004]

## Locked Claims & ADRs
- [NODE:N-BASE-TRITON] [STATUS:locked] [TERRITORY:T-THROUGHPUT] [KIND:milestone] **BF16-In / FP32-Acc 64x64 Block-Sparse Triton v2 Kernel Baseline** — 2-sink + 8-local + top-6 routed 64x64 tiles (87.5% sparsity at 64K) achieving 1.84x fwd+bwd speedup over FlashAttention-2 dense on H100. [ANCHOR:ANC-SIM-02(primary,verified),ANC-SIM-06(primary,verified)] [ADR:ADR-001(accepted)]
  - Bound: Speedup (1.84x) and numerical parity (max_abs_err <= 6.2e-4) are verified on NVIDIA H100-SXM5 (Hopper sm90, head_dim in {64,128}, sparsity >= 80%, seq_len >= 32K); Ampere sm80 GPUs or sparsity < 65% require separate crossover benchmarking.
- [NODE:N-EXP-ABL] [STATUS:locked] [TERRITORY:T-QUALITY] [KIND:experiment] **5-Seed PG-19 Perplexity & RULER-64K Multi-Needle Ablation** — Evaluated locked 64x64 hybrid mask across seeds {11,22,33,44,55}: PG-19 PPL 10.46±0.02 vs dense 10.42±0.02 (+0.38% rel) and RULER-64K 98.7%±0.3%. [ANCHOR:ANC-SIM-03(primary,verified)] [ADR:ADR-002(accepted)]
  - Bound: Validated on 1.3B-parameter autoregressive causal LMs up to 64K context across 5 seeds; tasks requiring dense global aggregation (e.g. full-context sorting of >20% tokens) fall outside the top-6 block routing budget.

## Recent Ledger Tail
| ledger_id | timestamp | node_id | phase | action | input_or_edition | outcome_or_metric | decision_impact | anchor_id |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| L-001 | 2026-11-22T09:00:00Z | N-Q1 | init | Establish dense FlashAttention-2 & FP64 reference harness | PyTorch 2.5 + CUDA 12.4 on H100-SXM5, seq_len=8K..64K | Dense FA2 64K fwd+bwd=27.28±0.11ms; FP64 golden outputs cached | Set baseline wall-clock and 1e-3 numerical accuracy bar |  |
| L-002 | 2026-11-23T14:05:00Z | N-EXP-FP16 | experiment | Stress-test FP16 running sum-of-exponentials kernel v0.3 | PG-19 long sequences, seq_len=16K/32K/64K, seeds=42,43,44 | Overflow to Inf/NaN at seq_len=32768 on sink heads 3 & 19 (3/3 seeds) | Folded N-EXP-FP16; mandated FP32 m_i/l_i online softmax | ANC-SIM-01 |
| L-003 | 2026-11-25T18:30:00Z | N-BASE-TRITON | experiment | Benchmark BF16-in/FP32-acc 64x64 Triton v2 kernel across 5 seeds | commit 9f4c2e8a1b7d, BM=64, BN=64, sparsity=87.5%, seeds=42..46 | 14.82±0.09ms (1.84x speedup, 512 TFLOPS), max_abs_err=6.2e-4, 0 NaN | Passed throughput & stability gates; locked N-BASE-TRITON via ADR-001 | ANC-SIM-02 |
| L-004 | 2026-11-26T11:10:00Z | N-H-SMALLTILE | ablation | Profile 16x16 fine-grained block mask under Nsight Compute | BM=16, BN=16, sparsity=87.5%, seq_len=65536 on H100 | 44.71ms (0.61x dense speed), Tensor Core active 24.8%, 3.4x bank conflicts | Folded N-H-SMALLTILE; set BM>=64 hardware constraint | ANC-SIM-04 |
| L-005 | 2026-11-27T13:20:00Z | N-EXP-ABL | ablation | Run 5-seed PG-19 PPL & RULER-64K retrieval comparison | 1.3B causal LM, seeds=11,22,33,44,55, Dense vs Local vs Hybrid-64x64 | Hybrid PPL 10.46±0.02 (+0.38% rel vs 10.42), RULER-64K recall 98.7%±0.3% | Locked N-EXP-ABL via ADR-002 | ANC-SIM-03 |
| L-006 | 2026-11-27T16:50:00Z | N-ACT-128K | experiment | Profile 128K 4xH100 contiguous ring-block-sparse baseline | 4xH100 NVLink900, seq_len=131072, async P2P KV ring | Rank-3 causal imbalance 1.68x rank-0; exposed NCCL wait=19.4% | Queued striped ring partitioning on N-ACT-128K | ANC-SIM-05 |
