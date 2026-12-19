# C10 · Lark · Isolate cursors across speculative parser branches

## Baseline research

**Source and date.** Lark [#1641](https://github.com/lark-parser/lark/commit/b974caecc8fcffa014afa22ee15b1fdb4a24e489) · Aug 27.

**Area.** Parser ownership. **Size.** Small. **Grading.** `new_test`.

**C10 · lark-parser/lark** · Snapshot [`9a4fb9c7458e8155636773a3cded0016d52516da`](https://github.com/lark-parser/lark/commit/9a4fb9c7458e8155636773a3cded0016d52516da) (2026-08-27). Source event [Fix InteractiveParser.copy() sharing the lexer thread with the original (#1641)](https://github.com/lark-parser/lark/commit/b974caecc8fcffa014afa22ee15b1fdb4a24e489) (2026-08-27). [`lexer.py`](https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/lark/lexer.py#L457) · [`lalr_interactive_parser.py`](https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/lark/parsers/lalr_interactive_parser.py) · [`lalr_parser_state.py`](https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/lark/parsers/lalr_parser_state.py) · [`test_parser.py`](https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/tests/test_parser.py).

**Baseline setup.** Python.

**Audit disposition.** Drop the current injection from authoring.

The upstream patch made the copied parser state and its interactive wrapper refer to the same new lexer thread. The thread copies the lexer state while sharing the lexer implementation. `LexerState.__copy__` separately copies its mutable line counter and preserves source text and last token. [copy fix](https://github.com/lark-parser/lark/commit/b974caecc8fcffa014afa22ee15b1fdb4a24e489) · [lexer state](https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/lark/lexer.py#L457) · [interactive API](https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/lark/parsers/lalr_interactive_parser.py) · [parser state](https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/lark/parsers/lalr_parser_state.py) · [parser tests](https://github.com/lark-parser/lark/blob/9a4fb9c7458e8155636773a3cded0016d52516da/tests/test_parser.py)

| Realism | Verifiability | Transfer | Contamination resistance | Setup cost | Diversity |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 3 | 4 | 3 | 1 | 1 | 2 |

Public event risk **high**. Proposed variant risk **high**. Setup cost runs from 1 (light) to 5 (heavy).
