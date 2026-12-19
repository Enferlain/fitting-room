<!-- external task C35; the statement is visible/README.md in the trial -->
# Selected rows and their source indices

We have a CPU kernel that keeps the rows selected by a boolean mask and also returns their original row numbers. Integrate it as a PyTorch custom operator in `rowselect/op.py`, preserving the public Python entry point `rowselect.select_rows(rows, keep)` and registering the dispatcher operator as `rowselect::select_rows`.

`rows` is a 2-D strided CPU tensor and `keep` is a 1-D bool tensor of matching length. Return the selected rows in input order and a 1-D int64 tensor of their source indices. Outputs are contiguous and remain on the input device. Neither may alias or modify the inputs. The row tensor preserves the input dtype. Use the supplied kernel for real execution, including strided inputs.

The caller uses FakeTensor and `torch.compile(fullgraph=True)`. It needs the two outputs to agree on one data-dependent row count, including when the same input shapes select zero, some, or all rows. Fullgraph callers enable `capture_dynamic_output_shape_ops`. This is an inference operator and needs no autograd rule.

The package is in your working directory.
