"""按管理员配置的权重，将本批生成条数分配到难度 1～5（最大余额法）。"""

from __future__ import annotations


def allocate_integers_by_weights(n_total: int, weights: list[float]) -> list[int]:
    """
    Largest remainder method：非负权重，至少一个为正；返回与 weights 等长的整数列表，和为 n_total。
    """
    if n_total < 0:
        raise ValueError("n_total must be non-negative")
    k = len(weights)
    if k == 0:
        return []
    w = [max(0.0, float(x)) for x in weights]
    s = sum(w)
    if s <= 0:
        w = [1.0] * k
        s = float(k)
    exact = [n_total * (wi / s) for wi in w]
    floors = [int(x) for x in exact]
    rem = n_total - sum(floors)
    order = sorted(range(k), key=lambda i: (exact[i] - floors[i]), reverse=True)
    for j in range(rem):
        floors[order[j]] += 1
    return floors


def difficulty_counts_1_to_5(batch_size: int, weights: list[float]) -> dict[int, int]:
    """难度 1～5 各生成几条。"""
    if len(weights) != 5:
        raise ValueError("difficulty weights must have length 5")
    counts = allocate_integers_by_weights(batch_size, weights)
    return {d + 1: counts[d] for d in range(5)}
