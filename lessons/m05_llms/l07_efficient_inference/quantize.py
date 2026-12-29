"""Quantization by hand: store each weight as a small integer.

A float32 weight takes 32 bits. Quantization replaces it with an integer code
of a few bits and one shared number, the scale, so that ``weight ≈ code * scale``.
This file is the whole mechanism in NumPy: three ways to choose the scale, the
round trip back to floats, and how to measure the damage.

Run the demo from the repository root:

    uv run python -m lessons.m05_llms.l07_efficient_inference.quantize
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything

BLOCK = 32  # weights per block in the "block" scheme


# region: quantize
def quantize(w: np.ndarray, bits: int, axis: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Round every weight to the nearest of ``2**bits - 1`` evenly spaced levels around zero.

    Returns integer codes and the scale, with ``w ≈ codes * scale``. With ``axis=None`` the
    whole tensor shares one scale; with ``axis=1`` every row gets its own.
    """
    q_max = 2 ** (bits - 1) - 1  # the largest code: 127 for 8 bits, 7 for 4 bits, 1 for 2 bits
    max_abs = np.abs(w).max(axis=axis, keepdims=axis is not None)
    scale = np.where(max_abs == 0, 1.0, max_abs / q_max)  # the distance between two levels
    codes = np.clip(np.round(w / scale), -q_max, q_max).astype(np.int32)
    return codes, scale


def dequantize(codes: np.ndarray, scale: np.ndarray) -> np.ndarray:
    """Back to floats. This is all a runtime does before (or while) multiplying."""
    return (codes * scale).astype(np.float32)


# endregion


# region: schemes
def round_trip(w: np.ndarray, bits: int, scheme: str = "tensor") -> np.ndarray:
    """Quantize a matrix ``(rows, columns)`` and bring it back, with one of three schemes.

    ``tensor``: one scale for the whole matrix. One large weight stretches the grid for all.
    ``row``:    one scale per row (per output neuron). An outlier only hurts its own row.
    ``block``:  one scale per block of 32 consecutive weights, the idea behind the
                4-bit formats that local runtimes use.
    """
    if scheme == "tensor":
        return dequantize(*quantize(w, bits))
    if scheme == "row":
        return dequantize(*quantize(w, bits, axis=1))
    if scheme == "block":
        blocks = w.reshape(-1, BLOCK)  # (n_blocks, 32); row lengths here are multiples of 32
        return dequantize(*quantize(blocks, bits, axis=1)).reshape(w.shape)
    raise ValueError(f"unknown scheme {scheme!r}: use 'tensor', 'row' or 'block'")


def bits_per_weight(shape: tuple[int, int], bits: int, scheme: str) -> float:
    """Storage cost per weight, counting the scales (kept as 16-bit floats)."""
    rows, columns = shape
    n_scales = {"tensor": 1, "row": rows, "block": rows * columns // BLOCK}[scheme]
    return bits + 16 * n_scales / (rows * columns)


# endregion


# region: error
def signal_to_noise_db(w: np.ndarray, w_hat: np.ndarray) -> float:
    """How much larger the weights are than the rounding error, in decibels.

    Every extra bit halves the distance between levels, which adds about 6 dB.
    """
    noise = np.sum((w - w_hat) ** 2, dtype=np.float64)
    signal = np.sum(w**2, dtype=np.float64)
    return float(10 * np.log10(signal / noise)) if noise > 0 else float("inf")


def levels_used(codes: np.ndarray) -> int:
    """How many different codes appear. An outlier can leave most of the grid empty."""
    return len(np.unique(codes))


# endregion


def main() -> None:
    rng = seed_everything(0)
    w = np.array([0.12, -0.5, 0.33, 0.9])
    codes, scale = quantize(w, bits=3)
    print("By hand, 3 bits (7 levels: -3 … 3)")
    print(f"  weights   {w}")
    print(f"  scale     {float(scale):.2f}   (largest weight 0.9 / largest code 3)")
    print(f"  codes     {codes}")
    print(f"  restored  {np.round(dequantize(codes, scale), 2)}")
    print(f"  error     {np.round(dequantize(codes, scale) - w, 2)}\n")

    print("A matrix like a real one: 64 x 768 small weights and a single outlier")
    matrix = rng.normal(0, 0.05, size=(64, 768)).astype(np.float32)
    matrix[3, 100] = 2.0
    print("  bits  scheme  bits/weight  SNR (dB)  levels used")
    for bits in (8, 4):
        for scheme in ("tensor", "row", "block"):
            restored = round_trip(matrix, bits, scheme)
            used = levels_used(quantize(matrix, bits)[0]) if scheme == "tensor" else None
            print(
                f"  {bits:4d}  {scheme:6s}  {bits_per_weight(matrix.shape, bits, scheme):11.2f}"
                f"  {signal_to_noise_db(matrix, restored):8.1f}"
                + (f"  {used} of {2**bits - 1}" if used else "")
            )


if __name__ == "__main__":
    main()
