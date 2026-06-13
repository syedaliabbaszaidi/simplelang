================================================================================
  SimpleLang Syntax Analyzer – Project README
  Compiler Construction – Spring 2026
================================================================================

LANGUAGE: Python 3.x (no third-party libraries required)

FILES
─────
  simplelang_parser.py        Main implementation (Lexer + Parser + Driver)
  grammar_manual.txt          Formal grammar specification (BNF/EBNF + FIRST/FOLLOW)
  test1_valid.sl              Valid program using all constructs
  test2_missing_semicolon.sl  Error: missing ';' in declaration
  test3_missing_brace.sl      Error: missing closing '}'
  test4_invalid_assignment.sl Error: empty assignment RHS
  test5_bad_func_decl.sl      Error: function missing return type
  README.txt                  This file

HOW TO RUN
──────────

  Run all 5 built-in test cases:
      python3 simplelang_parser.py

  Parse a specific file:
      python3 simplelang_parser.py test1_valid.sl
      python3 simplelang_parser.py test2_missing_semicolon.sl
      python3 simplelang_parser.py test3_missing_brace.sl
      python3 simplelang_parser.py test4_invalid_assignment.sl
      python3 simplelang_parser.py test5_bad_func_decl.sl

ARCHITECTURE
────────────

  ┌──────────────┐       ┌──────────────┐       ┌──────────────┐
  │  Source Code │──────▶│    Lexer     │──────▶│   Parser     │
  │  (string)    │       │ (tokenizer)  │       │  (RD + LL1)  │
  └──────────────┘       └──────────────┘       └──────────────┘
                               │                      │
                          Token stream           VALID / error list
                                                 with line numbers

KEY IMPLEMENTATION TECHNIQUES
──────────────────────────────

  1. LEFT RECURSION ELIMINATION
     All left-recursive expression rules are transformed to use
     iterative tail-loops (while loops) instead of recursion.
     Example:
       AddExpr → AddExpr + MulExpr   (original, left-recursive)
       ⟹ parse_add_expr(): calls parse_mul_expr(), then loops on +/-

  2. LEFT FACTORING
     Ambiguous alternatives sharing a common prefix are factored:
       ID = Expr ;          ← assignment
       ID ( ArgList ) ;     ← function call
     Both start with ID. The parser consumes ID, then decides based
     on the NEXT token ( '=' or '(' ).

  3. PANIC-MODE ERROR RECOVERY
     On a syntax error the parser:
       a) Records the error with line number
       b) Skips tokens until ';', '}', or EOF
       c) Always advances at least one token (prevents infinite loops)
       d) Continues parsing to report further errors in a single pass

ERROR MESSAGE FORMAT
────────────────────
  Syntax Error at line <N>: <description>, but found '<token>'

  Example:
    Syntax Error at line 3: Expected ';' at end of variable declaration,
                             but found 'bool'

SIMPLELANG GRAMMAR (summary)
─────────────────────────────
  See grammar_manual.txt for the full formal specification including:
    • Raw BNF grammar
    • Step-by-step left recursion elimination
    • Step-by-step left factoring
    • FIRST and FOLLOW sets
    • LL(1) parse table
    • Error recovery strategy
================================================================================
