import torch


def select_rows(rows: torch.Tensor, keep: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    if rows.ndim != 2 or keep.ndim != 1 or rows.shape[0] != keep.shape[0]:
        raise ValueError("expected a matrix and a mask of its row count")
    if keep.dtype != torch.bool:
        raise TypeError("keep must have dtype bool")
    indices = keep.nonzero().flatten()
    return rows.index_select(0, indices), indices
