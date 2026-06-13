"""
===============================================================================
  SimpleLang Syntax Analyzer
  Compiler Construction – Spring 2026
===============================================================================

  Author  : CCP Assignment
  Language: SimpleLang (simplified instructional language)
  Technique: Recursive Descent Parsing (LL(1) compatible)

  Grammar Techniques Applied
  --------------------------
  1. LEFT RECURSION ELIMINATION
       Original:  Expr → Expr + Term | Term
       Fixed:     Expr → Term Expr'
                  Expr' → + Term Expr' | ε

  2. LEFT FACTORING
       Original:  Stmt → ID = Expr ;
                       | ID ( ArgList ) ;
       Factored:  Stmt → ID StmtTail ;
                  StmtTail → = Expr | ( ArgList )

  Full grammar is documented in grammar_manual.txt
===============================================================================
"""

import re
import sys
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Optional


# ─────────────────────────────────────────────────────────────────────────────
# 1. TOKEN TYPES
# ─────────────────────────────────────────────────────────────────────────────

class TokenType(Enum):
    # Keywords
    KW_INT    = auto()
    KW_BOOL   = auto()
    KW_STRING = auto()
    KW_VOID   = auto()
    KW_IF     = auto()
    KW_ELSE   = auto()
    KW_FOR    = auto()
    KW_WHILE  = auto()
    KW_RETURN = auto()
    KW_TRUE   = auto()
    KW_FALSE  = auto()
    # Literals
    NUMBER    = auto()
    STR_LIT   = auto()
    ID        = auto()
    # Arithmetic operators
    PLUS      = auto()
    MINUS     = auto()
    STAR      = auto()
    SLASH     = auto()
    # Relational operators
    LT        = auto()
    GT        = auto()
    LEQ       = auto()
    GEQ       = auto()
    EQ_EQ     = auto()
    NEQ       = auto()
    # Logical operators
    AND_AND   = auto()
    OR_OR     = auto()
    NOT       = auto()
    # Assignment
    ASSIGN    = auto()
    # Punctuation
    SEMICOLON = auto()
    LBRACE    = auto()
    RBRACE    = auto()
    LPAREN    = auto()
    RPAREN    = auto()
    COMMA     = auto()
    # Special
    EOF       = auto()


# ─────────────────────────────────────────────────────────────────────────────
# 2. TOKEN DATACLASS
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Token:
    ttype  : TokenType
    lexeme : str
    line   : int

    def __str__(self):
        return f"Token({self.ttype.name}, '{self.lexeme}', line={self.line})"


# ─────────────────────────────────────────────────────────────────────────────
# 3. LEXER  (Tokenizer)
# ─────────────────────────────────────────────────────────────────────────────

KEYWORDS = {
    'int'    : TokenType.KW_INT,
    'bool'   : TokenType.KW_BOOL,
    'string' : TokenType.KW_STRING,
    'void'   : TokenType.KW_VOID,
    'if'     : TokenType.KW_IF,
    'else'   : TokenType.KW_ELSE,
    'for'    : TokenType.KW_FOR,
    'while'  : TokenType.KW_WHILE,
    'return' : TokenType.KW_RETURN,
    'true'   : TokenType.KW_TRUE,
    'false'  : TokenType.KW_FALSE,
}

TYPE_KEYWORDS = {TokenType.KW_INT, TokenType.KW_BOOL,
                 TokenType.KW_STRING, TokenType.KW_VOID}


class LexerError(Exception):
    def __init__(self, msg, line):
        super().__init__(msg)
        self.line = line


class Lexer:
    """
    Converts a SimpleLang source string into a flat list of Tokens.
    Handles: keywords, identifiers, integers, string literals,
             single-char and two-char operators, whitespace, // comments.
    """

    def __init__(self, source: str):
        self.source  = source
        self.pos     = 0
        self.line    = 1
        self.tokens: List[Token] = []

    # ── helpers ───────────────────────────────────────────────────────────────

    def _peek(self, offset=0) -> str:
        idx = self.pos + offset
        return self.source[idx] if idx < len(self.source) else ''

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
        return ch

    def _add(self, ttype: TokenType, lexeme: str):
        self.tokens.append(Token(ttype, lexeme, self.line))

    # ── main tokenize loop ────────────────────────────────────────────────────

    def tokenize(self) -> List[Token]:
        while self.pos < len(self.source):
            ch = self._peek()

            # Whitespace
            if ch in ' \t\r\n':
                self._advance()
                continue

            # Single-line comment  //
            if ch == '/' and self._peek(1) == '/':
                while self.pos < len(self.source) and self._peek() != '\n':
                    self._advance()
                continue

            # String literal  "..."
            if ch == '"':
                self._read_string()
                continue

            # Number  [0-9]+
            if ch.isdigit():
                self._read_number()
                continue

            # Identifier / Keyword  [a-zA-Z_][a-zA-Z0-9_]*
            if ch.isalpha() or ch == '_':
                self._read_ident()
                continue

            # Two-char operators
            two = ch + self._peek(1)
            if two == '&&':
                self._advance(); self._advance()
                self._add(TokenType.AND_AND, '&&')
                continue
            if two == '||':
                self._advance(); self._advance()
                self._add(TokenType.OR_OR, '||')
                continue
            if two == '<=':
                self._advance(); self._advance()
                self._add(TokenType.LEQ, '<=')
                continue
            if two == '>=':
                self._advance(); self._advance()
                self._add(TokenType.GEQ, '>=')
                continue
            if two == '==':
                self._advance(); self._advance()
                self._add(TokenType.EQ_EQ, '==')
                continue
            if two == '!=':
                self._advance(); self._advance()
                self._add(TokenType.NEQ, '!=')
                continue

            # Single-char symbols
            SINGLE = {
                '+': TokenType.PLUS,
                '-': TokenType.MINUS,
                '*': TokenType.STAR,
                '/': TokenType.SLASH,
                '<': TokenType.LT,
                '>': TokenType.GT,
                '=': TokenType.ASSIGN,
                ';': TokenType.SEMICOLON,
                '{': TokenType.LBRACE,
                '}': TokenType.RBRACE,
                '(': TokenType.LPAREN,
                ')': TokenType.RPAREN,
                ',': TokenType.COMMA,
                '!': TokenType.NOT,
            }
            if ch in SINGLE:
                self._advance()
                self._add(SINGLE[ch], ch)
                continue

            raise LexerError(
                f"Lexer Error at line {self.line}: "
                f"Unexpected character '{ch}'", self.line)

        self.tokens.append(Token(TokenType.EOF, '', self.line))
        return self.tokens

    def _read_string(self):
        start_line = self.line
        self._advance()          # consume opening "
        chars = []
        while self.pos < len(self.source) and self._peek() != '"':
            if self._peek() == '\n':
                raise LexerError(
                    f"Lexer Error at line {start_line}: "
                    "Unterminated string literal", start_line)
            chars.append(self._advance())
        if self.pos >= len(self.source):
            raise LexerError(
                f"Lexer Error at line {start_line}: "
                "Unterminated string literal", start_line)
        self._advance()          # consume closing "
        self._add(TokenType.STR_LIT, ''.join(chars))

    def _read_number(self):
        digits = []
        while self.pos < len(self.source) and self._peek().isdigit():
            digits.append(self._advance())
        self._add(TokenType.NUMBER, ''.join(digits))

    def _read_ident(self):
        chars = []
        while self.pos < len(self.source) and (self._peek().isalnum() or self._peek() == '_'):
            chars.append(self._advance())
        word = ''.join(chars)
        ttype = KEYWORDS.get(word, TokenType.ID)
        self._add(ttype, word)


# ─────────────────────────────────────────────────────────────────────────────
# 4. PARSE ERRORS
# ─────────────────────────────────────────────────────────────────────────────

class SyntaxError_(Exception):
    """Custom syntax error carrying a line number."""
    def __init__(self, msg: str, line: int):
        super().__init__(msg)
        self.line = line


# ─────────────────────────────────────────────────────────────────────────────
# 5. PARSER  (Recursive Descent, LL(1) compatible)
# ─────────────────────────────────────────────────────────────────────────────
#
#  GRAMMAR (after Left-Recursion Elimination & Left Factoring)
#  ────────────────────────────────────────────────────────────
#
#  Program      → Item*  EOF
#  Item         → FuncDecl | Statement
#
#  FuncDecl     → Type ID ( ParamList ) Block
#
#  ParamList    → ε | Param (, Param)*
#  Param        → Type ID
#
#  Statement    → VarDeclStmt
#               | IfStmt
#               | ForStmt
#               | WhileStmt
#               | ReturnStmt
#               | Block
#               | IDStmt           ← LEFT-FACTORED: starts with ID
#
#  IDStmt       → ID IDStmtTail ;          ← LEFT FACTORING applied here
#  IDStmtTail   → = Expr                   (assignment)
#               | ( ArgList )              (function call)
#
#  VarDeclStmt  → Type ID VarDeclTail ;    ← LEFT FACTORING
#  VarDeclTail  → = Expr | ε
#
#  IfStmt       → if ( Expr ) Block (else Block)?
#  ForStmt      → for ( ForInit ; Expr ; ForUpdate ) Block
#  ForInit      → Type ID = Expr | ID = Expr   ← LEFT FACTORING on ForInit
#  ForUpdate    → ID = Expr
#  WhileStmt    → while ( Expr ) Block
#  ReturnStmt   → return Expr ;
#  Block        → { Statement* }
#
#  ArgList      → ε | Expr (, Expr)*
#
#  ── Expression hierarchy (LEFT RECURSION ELIMINATED) ──────────────────────
#
#  Expr         → AndExpr Expr'
#  Expr'        → || AndExpr Expr' | ε
#
#  AndExpr      → RelExpr AndExpr'
#  AndExpr'     → && RelExpr AndExpr' | ε
#
#  RelExpr      → AddExpr RelExpr'
#  RelExpr'     → RelOp AddExpr | ε
#  RelOp        → < | > | <= | >= | == | !=
#
#  AddExpr      → MulExpr AddExpr'
#  AddExpr'     → (+ | -) MulExpr AddExpr' | ε
#
#  MulExpr      → Primary MulExpr'
#  MulExpr'     → (* | /) Primary MulExpr' | ε
#
#  Primary      → NUMBER | STR_LIT | true | false
#               | ( Expr )
#               | ID PrimaryTail          ← LEFT FACTORING: ID then ( or ε
#  PrimaryTail  → ( ArgList ) | ε

class Parser:
    """
    Recursive Descent Parser for SimpleLang.

    The parser consumes a flat token list and raises SyntaxError_ with
    a descriptive message and line number on any grammatical violation.
    """

    def __init__(self, tokens: List[Token]):
        self.tokens  = tokens
        self.pos     = 0
        self.errors: List[str] = []     # accumulated error messages
        self._panic  = False            # in panic-mode recovery

    # ── token stream helpers ──────────────────────────────────────────────────

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self, offset=1) -> Token:
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else self.tokens[-1]

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def _check(self, *ttypes) -> bool:
        return self._current().ttype in ttypes

    def _match(self, *ttypes) -> Optional[Token]:
        if self._check(*ttypes):
            return self._advance()
        return None

    def _expect(self, ttype: TokenType, description: str) -> Token:
        """Consume the expected token or raise a descriptive SyntaxError_."""
        if self._current().ttype == ttype:
            return self._advance()
        tok = self._current()
        raise SyntaxError_(
            f"Syntax Error at line {tok.line}: "
            f"Expected {description}, but found '{tok.lexeme}'",
            tok.line)

    def _is_type_keyword(self) -> bool:
        return self._current().ttype in TYPE_KEYWORDS

    # ──────────────────────────────────────────────────────────────────────────
    # PROGRAM ENTRY
    # ──────────────────────────────────────────────────────────────────────────

    def parse_program(self) -> bool:
        """
        Program → Item* EOF

        Returns True if parsing succeeded with no errors.
        Uses panic-mode error recovery to continue after a bad statement.
        """
        while not self._check(TokenType.EOF):
            try:
                self._parse_item()
            except SyntaxError_ as e:
                self.errors.append(str(e))
                self._recover()           # skip to next safe synchronisation point

        return len(self.errors) == 0

    def _recover(self):
        """
        Panic-mode recovery: skip tokens until we reach a statement-level
        synchronisation point: ';', '}', or EOF.
        Always advances at least one token so the parser cannot loop forever.
        """
        # Always advance at least one token to guarantee progress
        if not self._check(TokenType.EOF):
            self._advance()

        SYNC = {TokenType.SEMICOLON, TokenType.RBRACE, TokenType.EOF}

        while not self._check(TokenType.EOF):
            ttype = self._current().ttype
            if ttype == TokenType.SEMICOLON:
                self._advance()    # consume ';' so next statement can start
                break
            if ttype == TokenType.RBRACE:
                break              # leave '}' for the enclosing block parser
            self._advance()

    # ──────────────────────────────────────────────────────────────────────────
    # ITEM  (top-level: either a function declaration or a statement)
    # ──────────────────────────────────────────────────────────────────────────

    def _parse_item(self):
        """
        Item → FuncDecl | Statement

        Decision: if current token is a type keyword AND the token two
        positions ahead is '(', it is a FuncDecl; otherwise a Statement.

        This is the LEFT FACTORING point for type-keyword prefixed items.
        """
        if self._is_type_keyword():
            # Look ahead two tokens: Type ID  (  → function declaration
            if self._peek(1).ttype == TokenType.ID and \
               self._peek(2).ttype == TokenType.LPAREN:
                self._parse_func_decl()
            else:
                self._parse_statement()
        else:
            self._parse_statement()

    # ──────────────────────────────────────────────────────────────────────────
    # FUNCTION DECLARATION
    # ──────────────────────────────────────────────────────────────────────────

    def _parse_func_decl(self):
        """
        FuncDecl → Type ID ( ParamList ) Block
        """
        ret_type = self._parse_type()
        name     = self._expect(TokenType.ID, "function name (identifier)")
        self._expect(TokenType.LPAREN, "'(' after function name")
        self._parse_param_list()
        self._expect(TokenType.RPAREN, "')' after parameter list")
        self._parse_block()

    def _parse_param_list(self):
        """
        ParamList → ε | Param (, Param)*
        Param     → Type ID
        """
        if self._is_type_keyword():
            self._parse_param()
            while self._match(TokenType.COMMA):
                self._parse_param()

    def _parse_param(self):
        """Param → Type ID"""
        self._parse_type()
        self._expect(TokenType.ID, "parameter name (identifier)")

    # ──────────────────────────────────────────────────────────────────────────
    # STATEMENTS
    # ──────────────────────────────────────────────────────────────────────────

    def _parse_statement(self):
        """
        Statement → VarDeclStmt | IfStmt | ForStmt | WhileStmt
                  | ReturnStmt  | Block  | IDStmt
        """
        cur = self._current()

        if self._is_type_keyword():
            self._parse_var_decl_stmt()

        elif cur.ttype == TokenType.KW_IF:
            self._parse_if_stmt()

        elif cur.ttype == TokenType.KW_FOR:
            self._parse_for_stmt()

        elif cur.ttype == TokenType.KW_WHILE:
            self._parse_while_stmt()

        elif cur.ttype == TokenType.KW_RETURN:
            self._parse_return_stmt()

        elif cur.ttype == TokenType.LBRACE:
            self._parse_block()

        elif cur.ttype == TokenType.ID:
            # LEFT FACTORING: ID-started statement
            self._parse_id_stmt()

        elif cur.ttype == TokenType.SEMICOLON:
            # Empty statement – consume and move on
            self._advance()

        else:
            raise SyntaxError_(
                f"Syntax Error at line {cur.line}: "
                f"Unexpected token '{cur.lexeme}' – expected a statement",
                cur.line)

    # ── Variable Declaration  (with optional initialiser) ────────────────────

    def _parse_var_decl_stmt(self):
        """
        VarDeclStmt → Type ID VarDeclTail ;
        VarDeclTail → = Expr | ε

        LEFT FACTORING: after consuming Type ID, check next token.
        """
        self._parse_type()
        self._expect(TokenType.ID, "variable name (identifier) after type")
        if self._match(TokenType.ASSIGN):
            self._parse_expr()
        self._expect(TokenType.SEMICOLON, "';' at end of variable declaration")

    # ── ID-started statement (assignment or function call) ────────────────────

    def _parse_id_stmt(self):
        """
        IDStmt     → ID IDStmtTail ;
        IDStmtTail → = Expr                 ← assignment
                   | ( ArgList )            ← function call

        This is the LEFT FACTORING rule to disambiguate assignment vs call.
        """
        id_tok = self._expect(TokenType.ID, "identifier")

        if self._match(TokenType.ASSIGN):
            # Assignment:  ID = Expr ;
            self._parse_expr()
            self._expect(TokenType.SEMICOLON, "';' at end of assignment statement")

        elif self._check(TokenType.LPAREN):
            # Function call:  ID ( ArgList ) ;
            self._advance()           # consume '('
            self._parse_arg_list()
            self._expect(TokenType.RPAREN, "')' after argument list")
            self._expect(TokenType.SEMICOLON, "';' at end of function call")

        else:
            tok = self._current()
            raise SyntaxError_(
                f"Syntax Error at line {tok.line}: "
                f"Expected '=' or '(' after identifier '{id_tok.lexeme}', "
                f"but found '{tok.lexeme}'",
                tok.line)

    # ── If Statement ─────────────────────────────────────────────────────────

    def _parse_if_stmt(self):
        """IfStmt → if ( Expr ) Block ( else Block )?"""
        self._expect(TokenType.KW_IF,    "'if'")
        self._expect(TokenType.LPAREN,   "'(' after 'if'")
        self._parse_expr()
        self._expect(TokenType.RPAREN,   "')' after if-condition")
        self._parse_block()
        if self._match(TokenType.KW_ELSE):
            self._parse_block()

    # ── For Statement ─────────────────────────────────────────────────────────

    def _parse_for_stmt(self):
        """
        ForStmt  → for ( ForInit ; Expr ; ForUpdate ) Block
        ForInit  → Type ID = Expr | ID = Expr   ← LEFT FACTORING on ForInit
        ForUpdate→ ID = Expr
        """
        self._expect(TokenType.KW_FOR,  "'for'")
        self._expect(TokenType.LPAREN,  "'(' after 'for'")

        # ForInit: Type ID = Expr  OR  ID = Expr
        if self._is_type_keyword():
            self._parse_type()
            self._expect(TokenType.ID, "loop variable name")
            self._expect(TokenType.ASSIGN, "'=' in for-init")
            self._parse_expr()
        elif self._check(TokenType.ID):
            self._advance()              # consume ID
            self._expect(TokenType.ASSIGN, "'=' in for-init")
            self._parse_expr()
        else:
            tok = self._current()
            raise SyntaxError_(
                f"Syntax Error at line {tok.line}: "
                "Expected for-loop initializer (declaration or assignment)",
                tok.line)

        self._expect(TokenType.SEMICOLON, "';' after for-init")
        self._parse_expr()              # condition
        self._expect(TokenType.SEMICOLON, "';' after for-condition")

        # ForUpdate: ID = Expr
        self._expect(TokenType.ID,     "loop variable in for-update")
        self._expect(TokenType.ASSIGN, "'=' in for-update")
        self._parse_expr()

        self._expect(TokenType.RPAREN, "')' after for-header")
        self._parse_block()

    # ── While Statement ───────────────────────────────────────────────────────

    def _parse_while_stmt(self):
        """WhileStmt → while ( Expr ) Block"""
        self._expect(TokenType.KW_WHILE, "'while'")
        self._expect(TokenType.LPAREN,   "'(' after 'while'")
        self._parse_expr()
        self._expect(TokenType.RPAREN,   "')' after while-condition")
        self._parse_block()

    # ── Return Statement ──────────────────────────────────────────────────────

    def _parse_return_stmt(self):
        """ReturnStmt → return Expr ;"""
        self._expect(TokenType.KW_RETURN, "'return'")
        self._parse_expr()
        self._expect(TokenType.SEMICOLON, "';' after return expression")

    # ── Block ─────────────────────────────────────────────────────────────────

    def _parse_block(self):
        """Block → { Statement* }"""
        self._expect(TokenType.LBRACE, "'{' to open block")
        while not self._check(TokenType.RBRACE) and \
              not self._check(TokenType.EOF):
            self._parse_statement()
        self._expect(TokenType.RBRACE, "'}' to close block")

    # ── Argument List ─────────────────────────────────────────────────────────

    def _parse_arg_list(self):
        """ArgList → ε | Expr (, Expr)*"""
        EXPR_STARTERS = {
            TokenType.NUMBER, TokenType.STR_LIT, TokenType.ID,
            TokenType.KW_TRUE, TokenType.KW_FALSE, TokenType.LPAREN,
            TokenType.MINUS,
        }
        if self._current().ttype in EXPR_STARTERS:
            self._parse_expr()
            while self._match(TokenType.COMMA):
                self._parse_expr()

    # ── Type ──────────────────────────────────────────────────────────────────

    def _parse_type(self) -> Token:
        """Type → int | bool | string | void"""
        tok = self._current()
        if self._is_type_keyword():
            return self._advance()
        raise SyntaxError_(
            f"Syntax Error at line {tok.line}: "
            f"Expected type keyword (int, bool, string, void), "
            f"but found '{tok.lexeme}'",
            tok.line)

    # ──────────────────────────────────────────────────────────────────────────
    # EXPRESSIONS  (LEFT RECURSION fully eliminated)
    # ──────────────────────────────────────────────────────────────────────────
    #
    #  Original left-recursive grammar:
    #    AddExpr → AddExpr + MulExpr | AddExpr - MulExpr | MulExpr
    #
    #  Transformed (right-recursive tail):
    #    AddExpr  → MulExpr AddExpr'
    #    AddExpr' → + MulExpr AddExpr' | - MulExpr AddExpr' | ε
    #
    #  Same pattern applied at every precedence level.
    # ──────────────────────────────────────────────────────────────────────────

    def _parse_expr(self):
        """
        Expr  → AndExpr Expr'
        Expr' → || AndExpr Expr' | ε
        """
        self._parse_and_expr()
        while self._match(TokenType.OR_OR):
            self._parse_and_expr()

    def _parse_and_expr(self):
        """
        AndExpr  → RelExpr AndExpr'
        AndExpr' → && RelExpr AndExpr' | ε
        """
        self._parse_rel_expr()
        while self._match(TokenType.AND_AND):
            self._parse_rel_expr()

    def _parse_rel_expr(self):
        """
        RelExpr  → AddExpr RelExpr'
        RelExpr' → RelOp AddExpr | ε
        RelOp    → < | > | <= | >= | == | !=
        """
        self._parse_add_expr()
        REL_OPS = {TokenType.LT, TokenType.GT, TokenType.LEQ,
                   TokenType.GEQ, TokenType.EQ_EQ, TokenType.NEQ}
        if self._current().ttype in REL_OPS:
            self._advance()
            self._parse_add_expr()

    def _parse_add_expr(self):
        """
        AddExpr  → MulExpr AddExpr'
        AddExpr' → + MulExpr AddExpr' | - MulExpr AddExpr' | ε
        """
        self._parse_mul_expr()
        while self._check(TokenType.PLUS, TokenType.MINUS):
            self._advance()
            self._parse_mul_expr()

    def _parse_mul_expr(self):
        """
        MulExpr  → Primary MulExpr'
        MulExpr' → * Primary MulExpr' | / Primary MulExpr' | ε
        """
        self._parse_primary()
        while self._check(TokenType.STAR, TokenType.SLASH):
            self._advance()
            self._parse_primary()

    def _parse_primary(self):
        """
        Primary     → NUMBER | STR_LIT | true | false
                    | ( Expr )
                    | - Primary           (unary minus)
                    | ID PrimaryTail      ← LEFT FACTORING
        PrimaryTail → ( ArgList )         (function call in expression)
                    | ε                   (simple variable reference)
        """
        tok = self._current()

        if tok.ttype in (TokenType.NUMBER, TokenType.STR_LIT,
                         TokenType.KW_TRUE, TokenType.KW_FALSE):
            self._advance()

        elif tok.ttype == TokenType.LPAREN:
            self._advance()            # consume '('
            self._parse_expr()
            self._expect(TokenType.RPAREN, "')' closing parenthesised expression")

        elif tok.ttype == TokenType.MINUS:
            # Unary minus
            self._advance()
            self._parse_primary()

        elif tok.ttype == TokenType.ID:
            self._advance()            # consume ID
            # PrimaryTail: if next is '(' → function call inside expression
            if self._check(TokenType.LPAREN):
                self._advance()        # consume '('
                self._parse_arg_list()
                self._expect(TokenType.RPAREN, "')' after argument list in expression")

        else:
            raise SyntaxError_(
                f"Syntax Error at line {tok.line}: "
                f"Expected an expression (number, identifier, 'true'/'false', "
                f"or '('), but found '{tok.lexeme}'",
                tok.line)


# ─────────────────────────────────────────────────────────────────────────────
# 6. DRIVER  – tokenise → parse → report
# ─────────────────────────────────────────────────────────────────────────────

def analyse(source: str, program_name: str = "program") -> bool:
    """
    Full pipeline: lex → parse → report.
    Returns True if the program is syntactically valid, False otherwise.
    """
    print(f"\n{'═'*60}")
    print(f"  Analysing: {program_name}")
    print(f"{'═'*60}")
    print("  Source code:")
    print("  ┌" + "─"*56 + "┐")
    for i, ln in enumerate(source.strip().splitlines(), 1):
        print(f"  │ {i:>3} │ {ln}")
    print("  └" + "─"*56 + "┘")

    # --- Lexing ---
    try:
        lexer  = Lexer(source)
        tokens = lexer.tokenize()
    except LexerError as e:
        print(f"\n  ✗ {e}")
        return False

    # --- Parsing ---
    parser = Parser(tokens)
    ok     = parser.parse_program()

    print()
    if ok:
        print("  ✓ VALID   – program conforms to SimpleLang grammar.")
    else:
        print("  ✗ INVALID – syntax error(s) detected:")
        for err in parser.errors:
            print(f"    → {err}")

    return ok


# ─────────────────────────────────────────────────────────────────────────────
# 7. TEST CASES
# ─────────────────────────────────────────────────────────────────────────────

def run_all_tests():
    results = []

    # ── TEST 1: Valid program using ALL constructs ────────────────────────────
    test1 = '''\
// Test 1: Complete valid SimpleLang program
int farman_add(int a, int b) {
    return a + b;
}

void displayfarmanfunc() {
    int x;
    x = 10;
}

int count;
bool flag;
string name;

count = 0;
flag  = true;

if (count < 10) {
    count = count + 1;
}

for (int i = 0; i < 10; i = i + 1) {
    count = count + i;
}

while (count < 100) {
    count = count + 1;
}

int result;
result = farman_add(5, 3);
displayfarmanfunc();
'''
    results.append(("Test 1 – Full valid program",
                    analyse(test1, "Test 1 – Full valid program")))

    # ── TEST 2: Syntax error in variable declaration (missing semicolon) ──────
    test2 = '''\
// Test 2: Missing semicolon in variable declaration
int age
bool flag;
'''
    results.append(("Test 2 – Missing ';' in declaration",
                    analyse(test2, "Test 2 – Missing ';' in declaration")))

    # ── TEST 3: Missing closing brace ─────────────────────────────────────────
    test3 = '''\
// Test 3: Missing closing brace in if block
int x;
x = 5;
if (x > 0) {
    x = x - 1;
// '}' is intentionally missing here
'''
    results.append(("Test 3 – Missing closing brace '}'",
                    analyse(test3, "Test 3 – Missing closing brace '}'")))

    # ── TEST 4: Invalid assignment expression ─────────────────────────────────
    test4 = '''\
// Test 4: Invalid assignment – missing right-hand side expression
int x;
x = ;
'''
    results.append(("Test 4 – Invalid assignment expression",
                    analyse(test4, "Test 4 – Invalid assignment expression")))

    # ── TEST 5: Incorrect function declaration (missing return type) ──────────
    test5 = '''\
// Test 5: Incorrect function declaration – missing return type
farman_func(int a, int b) {
    return a + b;
}
'''
    results.append(("Test 5 – Incorrect function declaration",
                    analyse(test5, "Test 5 – Incorrect function declaration")))

    # ── SUMMARY ───────────────────────────────────────────────────────────────
    print(f"\n{'═'*60}")
    print("  TEST SUMMARY")
    print(f"{'═'*60}")
    for name, passed in results:
        icon = "✓" if passed else "✗"
        status = "PASS (Valid)"   if passed else "PASS (Error detected)"
        # Test 1 expects valid; Tests 2-5 expect errors
        idx = results.index((name, passed))
        expected_valid = (idx == 0)
        actually_ok    = (expected_valid == passed)
        verdict = "✓ CORRECT" if actually_ok else "✗ INCORRECT"
        print(f"  {verdict}   {name}")
    print(f"{'═'*60}\n")


# ─────────────────────────────────────────────────────────────────────────────
# 8. ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) == 2:
        filepath = sys.argv[1]
        try:
            with open(filepath) as fh:
                src = fh.read()
            analyse(src, filepath)
        except FileNotFoundError:
            print(f"Error: file '{filepath}' not found.")
    else:
        run_all_tests()
