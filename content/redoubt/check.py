#!/usr/bin/env python3
"""Validator for the Redoubt content draft (Keel Wave 2).

Python 3.12 standard library only. Checks the pack rooted at the directory
containing this script (``content/redoubt/``) against the version 1 contracts:

  - docs/FORMATS.md: game.kiln manifest, .kpal palette, .lvl levels, .ktex
    textures/sprites, canonical WAV, .ksnd sound bank, .kfont bitmap font,
    cross-file references, spawn/door/placement rules and reachable closure.
  - docs/SCRIPTING.md: .ks header, lexer, grammar, types, scopes, reserved
    names, function/hook signatures, host API and builtin signatures, budget
    limits, non-void return flow and level-record handler signatures.
  - Project lints (codes E_CONTENT_*): literal audio ids must exist with the
    right bank kind, literal level ids must exist, literal entity ids must
    exist in a level, literal HUD screens/messages/flashes must be in range.

Diagnostics use the FORMATS.md section 1.5 form:
    <path>:<line>:<column>: <CODE>: <message>
sorted by (path, line, column, code). Exit status 0 iff zero errors.

Usage:
    python3 content/redoubt/check.py [--root DIR]
"""

from __future__ import annotations

import math
import re
import struct
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Shared constants and helpers
# ---------------------------------------------------------------------------

IDENT_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
PATH_RE = re.compile(r"^[A-Za-z0-9._/\-]+$")
DEC_INT_RE = re.compile(r"^[0-9]+$")
HEX_INT_RE = re.compile(r"^0[xX][0-9A-Fa-f]+$")
FLOAT_RE = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
STR_INT_RE = re.compile(r"^-?[0-9]+$")
HEX2_RE = re.compile(r"^[0-9A-Fa-f]{2}$")
GLYPH_HEADER_RE = re.compile(r"^glyph[ \t]+(\S+)[ \t]+(\S+)[ \t]+(\S+)$")
LIST_HEADER_RE = re.compile(r"^\[([a-z_]+)\]$")

TYPES = {"int", "float", "bool", "string"}
KEYWORDS = {
    "global", "fn", "let", "if", "else", "while", "break", "continue",
    "return", "true", "false", "int", "float", "bool", "string", "void",
}
NAMESPACES = {"entity", "player", "level", "audio", "hud", "rng"}
BUILTINS = {
    "to_float", "to_int", "iabs", "fabs", "imin", "imax", "fmin", "fmax",
    "sqrt", "floor", "ceil", "to_string",
}
HOOK_SIGS = {
    "on_start": ([], "void"),
    "on_level_start": (["string"], "void"),
    "on_tick": (["int"], "void"),
    "on_use": (["string"], "void"),
}
HUD_SCREENS = {"play", "title", "controls", "credits", "pause", "death", "win"}

HOST_SIGNATURES = {
    "entity": {
        "find": (["string"], "int"),
        "count": ([], "int"),
        "nth": (["int"], "int"),
        "id": (["int"], "string"),
        "kind": (["int"], "string"),
        "alive": (["int"], "bool"),
        "x": (["int"], "float"),
        "y": (["int"], "float"),
        "set_pos": (["int", "float", "float"], "bool"),
        "move": (["int", "float", "float"], "bool"),
        "move_toward": (["int", "float", "float", "float"], "bool"),
        "yaw": (["int"], "float"),
        "set_yaw": (["int", "float"], "void"),
        "sprite": (["int"], "string"),
        "frame": (["int"], "int"),
        "set_frame": (["int", "int"], "bool"),
        "radius": (["int"], "float"),
        "hp": (["int"], "int"),
        "set_hp": (["int", "int"], "void"),
        "damage": (["int", "int"], "bool"),
        "get_int": (["int", "int"], "int"),
        "set_int": (["int", "int", "int"], "void"),
        "get_float": (["int", "int"], "float"),
        "set_float": (["int", "int", "float"], "void"),
        "spawn": (["string", "float", "float", "int", "float", "bool"], "int"),
        "despawn": (["int"], "bool"),
        "is_transient": (["int"], "bool"),
    },
    "player": {
        "pos_x": ([], "float"),
        "pos_y": ([], "float"),
        "yaw": ([], "float"),
        "pitch": ([], "float"),
        "dir_x": ([], "float"),
        "dir_y": ([], "float"),
        "set_pos": (["float", "float"], "bool"),
        "set_facing": (["float", "float"], "void"),
        "health": ([], "int"),
        "set_health": (["int"], "void"),
        "damage": (["int"], "bool"),
        "alive": ([], "bool"),
        "ammo": ([], "int"),
        "set_ammo": (["int"], "void"),
        "add_ammo": (["int"], "void"),
        "spend_ammo": (["int"], "bool"),
        "weapon": ([], "int"),
        "set_weapon": (["int"], "bool"),
        "score": ([], "int"),
        "set_score": (["int"], "void"),
        "add_score": (["int"], "void"),
        "has_key": (["string"], "bool"),
        "give_key": (["string"], "bool"),
        "take_key": (["string"], "bool"),
        "control_locked": ([], "bool"),
        "set_control_locked": (["bool"], "void"),
        "move_speed": ([], "float"),
        "set_move_speed": (["float"], "bool"),
        "turn_speed": ([], "float"),
        "set_turn_speed": (["float"], "bool"),
        "action_held": (["string"], "bool"),
        "action_pressed": (["string"], "bool"),
    },
    "level": {
        "name": ([], "string"),
        "width": ([], "int"),
        "height": ([], "int"),
        "change": (["string"], "bool"),
        "open_door": (["string"], "bool"),
        "close_door": (["string"], "bool"),
        "door_open": (["string"], "bool"),
        "door_key": (["string"], "string"),
        "remove": (["string"], "bool"),
        "tile_kind": (["int", "int"], "string"),
        "solid_cell": (["int", "int"], "bool"),
        "ray_wall": (["float", "float", "float", "float", "float"], "float"),
        "ray_entity": (["float", "float", "float", "float", "float"], "int"),
        "line_of_sight": (["float", "float", "float", "float"], "bool"),
    },
    "audio": {
        "play": (["string"], "bool"),
        "music": (["string"], "bool"),
    },
    "hud": {
        "screen": (["string"], "bool"),
        "current_screen": ([], "string"),
        "message": (["string", "int"], "bool"),
        "prompt": (["string"], "bool"),
        "flash": (["int"], "bool"),
        "field": (["int", "string"], "bool"),
        "sprite": (["int", "int"], "bool"),
    },
    "rng": {
        "below": (["int"], "int"),
        "range": (["int", "int"], "int"),
        "unit": ([], "float"),
    },
}

BUILTIN_SIGNATURES = {
    "to_float": (["int"], "float"),
    "to_int": (["float"], "int"),
    "iabs": (["int"], "int"),
    "fabs": (["float"], "float"),
    "imin": (["int", "int"], "int"),
    "imax": (["int", "int"], "int"),
    "fmin": (["float", "float"], "float"),
    "fmax": (["float", "float"], "float"),
    "sqrt": (["float"], "float"),
    "floor": (["float"], "float"),
    "ceil": (["float"], "float"),
    "to_string": (["int"], "string"),
}

ALLOWED_WAV_RATES = {8000, 11025, 22050, 44100, 48000}
TEXT_LIMITS = {
    "game.kiln": 64 * 1024,
    ".lvl": 256 * 1024,
    ".ktex": 2 * 1024 * 1024,
    ".kfont": 64 * 1024,
    ".ksnd": 64 * 1024,
    ".kpal": 16 * 1024,
    ".ks": 256 * 1024,
}


def is_ident(value: str) -> bool:
    return bool(IDENT_RE.match(value))


def path_syntax_error(value: str) -> str | None:
    if not value or len(value) > 96:
        return "path length must be 1..96 bytes"
    if not PATH_RE.match(value):
        return "path contains characters outside [A-Za-z0-9._/-]"
    if value.startswith("/") or value.endswith("/"):
        return "path must not start or end with /"
    if "//" in value:
        return "path must not contain //"
    if "\\" in value:
        return "path must not contain backslash"
    for seg in value.split("/"):
        if seg in (".", ".."):
            return "path must not contain . or .. segments"
    return None


def parse_string_token(token: str, max_len: int = 64) -> tuple[str | None, str | None]:
    if len(token) < 2 or token[0] != '"' or token[-1] != '"':
        return None, "expected a double-quoted string"
    inner = token[1:-1]
    out: list[str] = []
    i = 0
    while i < len(inner):
        ch = inner[i]
        if ch == "\\":
            i += 1
            if i >= len(inner):
                return None, "dangling escape in string"
            esc = inner[i]
            if esc == '"':
                out.append('"')
            elif esc == "\\":
                out.append("\\")
            else:
                return None, f"unknown string escape \\{esc}"
        elif ch == '"':
            return None, "unescaped quote in string"
        elif 0x20 <= ord(ch) <= 0x7E:
            out.append(ch)
        else:
            return None, "non-printable byte in string"
        i += 1
    value = "".join(out)
    if len(value) > max_len:
        return None, f"string exceeds {max_len} bytes"
    return value, None


def split_comment(line: str) -> str:
    in_string = False
    escape = False
    for i, ch in enumerate(line):
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch == ";":
            return line[:i]
    return line


def parse_f32(token: str) -> tuple[float | None, str | None]:
    if not FLOAT_RE.match(token):
        return None, "not a decimal float literal (no exponent, digits required)"
    try:
        val = float(token)
        struct.pack("<f", val)
    except (ValueError, OverflowError):
        return None, "float is not a finite binary32 value"
    if not math.isfinite(val):
        return None, "float is not finite"
    return val, None


def char_token_ok(token: str) -> bool:
    return (
        len(token) == 1
        and 0x21 <= ord(token) <= 0x7E
        and token not in {"=", ";", " ", "\t"}
    )


class Diag:
    __slots__ = ("path", "line", "col", "code", "msg")

    def __init__(self, path: str, line: int, col: int, code: str, msg: str) -> None:
        self.path = path
        self.line = line
        self.col = col
        self.code = code
        self.msg = msg

    def key(self):
        return (self.path, self.line, self.col, self.code, self.msg)

    def format(self) -> str:
        return f"{self.path}:{self.line}:{self.col}: {self.code}: {self.msg}"


# ---------------------------------------------------------------------------
# Script lexer / parser
# ---------------------------------------------------------------------------

class ScriptError(Exception):
    def __init__(self, line: int, col: int, code: str, msg: str) -> None:
        super().__init__(msg)
        self.line = line
        self.col = col
        self.code = code
        self.msg = msg


class Token:
    __slots__ = ("kind", "value", "line", "col")

    def __init__(self, kind: str, value, line: int, col: int) -> None:
        self.kind = kind
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self) -> str:
        return f"Token({self.kind},{self.value!r},{self.line}:{self.col})"


TWO_CHAR_OPS = {"==", "!=", "<=", ">=", "&&", "||", "->"}
ONE_CHAR_OPS = set("(){}[],;:.+-*/%!=<>")


def lex_script(text: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    line = 1
    col = 1
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\n":
            line += 1
            col = 1
            i += 1
            continue
        if ch == "\r":
            i += 1
            continue
        if ch in " \t":
            i += 1
            col += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
                col += 1
            continue
        if ch.isalpha() or ch == "_":
            start_i = i
            start_col = col
            while i < n and (text[i].isalnum() or text[i] == "_"):
                i += 1
                col += 1
            word = text[start_i:i]
            if len(word) > 32:
                raise ScriptError(line, start_col, "E_SCRIPT_LEX", "identifier longer than 32 bytes")
            kind = "KW" if word in KEYWORDS else "IDENT"
            tokens.append(Token(kind, word, line, start_col))
            continue
        if ch.isdigit():
            start_i = i
            start_col = col
            if ch == "0" and i + 1 < n and text[i + 1] == "x":
                i += 2
                col += 2
                hex_start = i
                while i < n and (text[i] in "0123456789abcdefABCDEF"):
                    i += 1
                    col += 1
                if i == hex_start:
                    raise ScriptError(line, start_col, "E_SCRIPT_LEX", "empty hexadecimal literal")
                raw = text[start_i:i]
                val = int(raw, 16)
                if val > 2147483647:
                    raise ScriptError(line, start_col, "E_SCRIPT_LEX", "integer literal out of range")
                if i < n and (text[i].isalpha() or text[i] == "_" or text[i] == "."):
                    raise ScriptError(line, start_col, "E_SCRIPT_LEX", "hex literal followed by identifier char or dot")
                tokens.append(Token("INT", val, line, start_col))
                continue
            while i < n and text[i].isdigit():
                i += 1
                col += 1
            if i < n and text[i] == "." and i + 1 < n and text[i + 1].isdigit():
                i += 1
                col += 1
                while i < n and text[i].isdigit():
                    i += 1
                    col += 1
                if i < n and text[i] in "eE":
                    j = i + 1
                    if j < n and text[j] in "+-":
                        j += 1
                    if j >= n or not text[j].isdigit():
                        raise ScriptError(line, start_col, "E_SCRIPT_LEX", "malformed float exponent")
                    i = j + 1
                    col += i - j + 1
                    while i < n and text[i].isdigit():
                        i += 1
                        col += 1
                raw = text[start_i:i]
                try:
                    val = float(raw)
                    struct.pack("<f", val)
                except (ValueError, OverflowError):
                    raise ScriptError(line, start_col, "E_SCRIPT_LEX", "float literal overflow")
                if not math.isfinite(val):
                    raise ScriptError(line, start_col, "E_SCRIPT_LEX", "float literal is not finite")
                tokens.append(Token("FLOAT", val, line, start_col))
                continue
            if i < n and (text[i] == "." or text[i].isalpha() or text[i] == "_"):
                raise ScriptError(line, start_col, "E_SCRIPT_LEX", "integer literal followed by dot or identifier char")
            raw = text[start_i:i]
            val = int(raw)
            if val > 2147483647:
                raise ScriptError(line, start_col, "E_SCRIPT_LEX", "integer literal out of range")
            tokens.append(Token("INT", val, line, start_col))
            continue
        if ch == '"':
            start_i = i
            start_col = col
            i += 1
            col += 1
            out: list[str] = []
            closed = False
            while i < n:
                c = text[i]
                if c == '"':
                    i += 1
                    col += 1
                    closed = True
                    break
                if c == "\n" or c == "\r":
                    raise ScriptError(line, start_col, "E_SCRIPT_LEX", "raw newline in string literal")
                if c == "\\":
                    i += 1
                    col += 1
                    if i >= n:
                        break
                    esc = text[i]
                    if esc == '"':
                        out.append('"')
                    elif esc == "\\":
                        out.append("\\")
                    elif esc == "n":
                        out.append("\n")
                    elif esc == "t":
                        out.append("\t")
                    else:
                        raise ScriptError(line, start_col, "E_SCRIPT_LEX", f"unknown escape \\{esc}")
                    i += 1
                    col += 1
                    continue
                code = ord(c)
                if code < 0x20 or code > 0x7E:
                    raise ScriptError(line, start_col, "E_SCRIPT_LEX", "invalid byte in string literal")
                out.append(c)
                i += 1
                col += 1
            if not closed:
                raise ScriptError(line, start_col, "E_SCRIPT_LEX", "unterminated string literal")
            value = "".join(out)
            if len(value) > 256:
                raise ScriptError(line, start_col, "E_SCRIPT_LEX", "string literal longer than 256 bytes")
            tokens.append(Token("STRING", value, line, start_col))
            continue
        two = text[i:i + 2]
        if two in TWO_CHAR_OPS:
            tokens.append(Token("OP", two, line, col))
            i += 2
            col += 2
            continue
        if ch in ONE_CHAR_OPS:
            tokens.append(Token("OP", ch, line, col))
            i += 1
            col += 1
            continue
        raise ScriptError(line, col, "E_SCRIPT_LEX", f"unexpected character {ch!r}")
    tokens.append(Token("EOF", None, line, col))
    return tokens


class ScriptParser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.kind != "EOF":
            self.pos += 1
        return tok

    def expect_op(self, op: str) -> Token:
        tok = self.peek()
        if tok.kind == "OP" and tok.value == op:
            return self.advance()
        raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", f"expected '{op}'")

    def expect_kw(self, kw: str) -> Token:
        tok = self.peek()
        if tok.kind == "KW" and tok.value == kw:
            return self.advance()
        raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", f"expected '{kw}'")

    def expect_ident(self) -> Token:
        tok = self.peek()
        if tok.kind == "IDENT":
            return self.advance()
        raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", "expected identifier")

    def expect_type(self) -> Token:
        tok = self.peek()
        if tok.kind == "KW" and tok.value in TYPES:
            return self.advance()
        raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", "expected type int|float|bool|string")

    def parse_program(self):
        decls = []
        while self.peek().kind != "EOF":
            tok = self.peek()
            if tok.kind == "KW" and tok.value == "global":
                decls.append(self.parse_global())
            elif tok.kind == "KW" and tok.value == "fn":
                decls.append(self.parse_fn())
            else:
                raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", "expected global or fn declaration")
        return decls

    def parse_global(self):
        kw = self.expect_kw("global")
        name = self.expect_ident()
        self.expect_op(":")
        typ = self.expect_type()
        self.expect_op("=")
        expr = self.parse_expr()
        self.expect_op(";")
        return ("global", kw.line, name.col, name.value, typ.value, expr, name.line, name.col)

    def parse_fn(self):
        self.expect_kw("fn")
        name = self.expect_ident()
        self.expect_op("(")
        params = []
        if not (self.peek().kind == "OP" and self.peek().value == ")"):
            while True:
                pname = self.expect_ident()
                self.expect_op(":")
                ptype = self.expect_type()
                params.append((pname.value, ptype.value, pname.line, pname.col))
                if self.peek().kind == "OP" and self.peek().value == ",":
                    self.advance()
                    if self.peek().kind == "OP" and self.peek().value == ")":
                        raise ScriptError(self.peek().line, self.peek().col, "E_SCRIPT_SYNTAX", "trailing comma in parameter list")
                    continue
                break
        self.expect_op(")")
        ret_type = "void"
        if self.peek().kind == "OP" and self.peek().value == "->":
            self.advance()
            ret_type = self.expect_type().value
        body = self.parse_block()
        return ("fn", name.line, name.col, name.value, params, ret_type, body)

    def parse_block(self):
        self.expect_op("{")
        stmts = []
        while not (self.peek().kind == "OP" and self.peek().value == "}"):
            if self.peek().kind == "EOF":
                tok = self.peek()
                raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", "unexpected end of file in block")
            stmts.append(self.parse_statement())
        self.expect_op("}")
        return stmts

    def parse_statement(self):
        tok = self.peek()
        if tok.kind == "KW":
            if tok.value == "let":
                self.advance()
                name = self.expect_ident()
                self.expect_op(":")
                typ = self.expect_type()
                self.expect_op("=")
                expr = self.parse_expr()
                self.expect_op(";")
                return ("let", tok.line, tok.col, name.value, typ.value, expr, name.line, name.col)
            if tok.value == "if":
                return self.parse_if()
            if tok.value == "while":
                self.advance()
                cond = self.parse_expr()
                body = self.parse_block()
                return ("while", tok.line, tok.col, cond, body)
            if tok.value == "break":
                self.advance()
                self.expect_op(";")
                return ("break", tok.line, tok.col)
            if tok.value == "continue":
                self.advance()
                self.expect_op(";")
                return ("continue", tok.line, tok.col)
            if tok.value == "return":
                self.advance()
                if self.peek().kind == "OP" and self.peek().value == ";":
                    self.advance()
                    return ("return", tok.line, tok.col, None)
                expr = self.parse_expr()
                self.expect_op(";")
                return ("return", tok.line, tok.col, expr)
            raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", f"unexpected keyword '{tok.value}' in statement")
        if tok.kind == "IDENT":
            nxt = self.tokens[self.pos + 1] if self.pos + 1 < len(self.tokens) else self.tokens[-1]
            if nxt.kind == "OP" and nxt.value == "=":
                self.advance()
                self.advance()
                expr = self.parse_expr()
                self.expect_op(";")
                return ("assign", tok.line, tok.col, tok.value, expr)
            node = self.parse_primary()
            if not (isinstance(node, tuple) and node[0] == "call"):
                raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", "statement expression must be a call")
            self.expect_op(";")
            return ("callstmt", tok.line, tok.col, node)
        raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", "unexpected token in statement")

    def parse_if(self):
        tok = self.expect_kw("if")
        cond = self.parse_expr()
        body = self.parse_block()
        else_node = None
        if self.peek().kind == "KW" and self.peek().value == "else":
            self.advance()
            if self.peek().kind == "KW" and self.peek().value == "if":
                else_node = self.parse_if()
            else:
                else_node = self.parse_block()
        return ("if", tok.line, tok.col, cond, body, else_node)

    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        node = self.parse_and()
        while self.peek().kind == "OP" and self.peek().value == "||":
            op = self.advance()
            right = self.parse_and()
            node = ("binary", op.line, op.col, "||", node, right)
        return node

    def parse_and(self):
        node = self.parse_equality()
        while self.peek().kind == "OP" and self.peek().value == "&&":
            op = self.advance()
            right = self.parse_equality()
            node = ("binary", op.line, op.col, "&&", node, right)
        return node

    def parse_equality(self):
        node = self.parse_comparison()
        while self.peek().kind == "OP" and self.peek().value in ("==", "!="):
            op = self.advance()
            right = self.parse_comparison()
            node = ("binary", op.line, op.col, op.value, node, right)
        return node

    def parse_comparison(self):
        node = self.parse_additive()
        while self.peek().kind == "OP" and self.peek().value in ("<", "<=", ">", ">="):
            op = self.advance()
            right = self.parse_additive()
            node = ("binary", op.line, op.col, op.value, node, right)
        return node

    def parse_additive(self):
        node = self.parse_multiplicative()
        while self.peek().kind == "OP" and self.peek().value in ("+", "-"):
            op = self.advance()
            right = self.parse_multiplicative()
            node = ("binary", op.line, op.col, op.value, node, right)
        return node

    def parse_multiplicative(self):
        node = self.parse_unary()
        while self.peek().kind == "OP" and self.peek().value in ("*", "/", "%"):
            op = self.advance()
            right = self.parse_unary()
            node = ("binary", op.line, op.col, op.value, node, right)
        return node

    def parse_unary(self):
        tok = self.peek()
        if tok.kind == "OP" and tok.value in ("-", "!"):
            self.advance()
            operand = self.parse_unary()
            return ("unary", tok.line, tok.col, tok.value, operand)
        return self.parse_primary()

    def parse_primary(self):
        tok = self.peek()
        if tok.kind == "INT":
            self.advance()
            return ("int", tok.line, tok.col, tok.value)
        if tok.kind == "FLOAT":
            self.advance()
            return ("float", tok.line, tok.col, tok.value)
        if tok.kind == "STRING":
            self.advance()
            return ("str", tok.line, tok.col, tok.value)
        if tok.kind == "KW" and tok.value in ("true", "false"):
            self.advance()
            return ("bool", tok.line, tok.col, tok.value == "true")
        if tok.kind == "OP" and tok.value == "(":
            self.advance()
            node = self.parse_expr()
            self.expect_op(")")
            return node
        if tok.kind == "IDENT":
            self.advance()
            if self.peek().kind == "OP" and self.peek().value == ".":
                self.advance()
                fn = self.expect_ident()
                self.expect_op("(")
                args = self.parse_args()
                self.expect_op(")")
                return ("call", tok.line, tok.col, ("host", tok.value, fn.value), args)
            if self.peek().kind == "OP" and self.peek().value == "(":
                self.advance()
                args = self.parse_args()
                self.expect_op(")")
                return ("call", tok.line, tok.col, ("name", tok.value), args)
            return ("var", tok.line, tok.col, tok.value)
        raise ScriptError(tok.line, tok.col, "E_SCRIPT_SYNTAX", "expected expression")

    def parse_args(self):
        args = []
        if self.peek().kind == "OP" and self.peek().value == ")":
            return args
        while True:
            args.append(self.parse_expr())
            if self.peek().kind == "OP" and self.peek().value == ",":
                self.advance()
                if self.peek().kind == "OP" and self.peek().value == ")":
                    raise ScriptError(self.peek().line, self.peek().col, "E_SCRIPT_SYNTAX", "trailing comma in argument list")
                continue
            break
        return args


class ScriptSemantics:
    def __init__(self, path: str, diags: list[Diag], v2: bool = False) -> None:
        self.path = path
        self.diags = diags
        self.v2 = v2
        self.globals: dict[str, tuple[str, int, int]] = {}
        self.functions: dict[str, dict] = {}
        self.calls: list[tuple] = []
        self.string_pool_bytes = 0
        self.max_expr_depth = 0

    def err(self, line: int, col: int, code: str, msg: str) -> None:
        self.diags.append(Diag(self.path, line, col, code, msg))

    def check_expr_depth(self, node, depth: int) -> None:
        if not isinstance(node, tuple):
            return
        if depth > self.max_expr_depth:
            self.max_expr_depth = depth
        tag = node[0]
        if tag == "call":
            for arg in node[4]:
                self.check_expr_depth(arg, depth + 1)
        elif tag == "unary":
            self.check_expr_depth(node[4], depth + 1)
        elif tag == "binary":
            self.check_expr_depth(node[4], depth + 1)
            self.check_expr_depth(node[5], depth + 1)
        elif tag == "str":
            self.string_pool_bytes += len(node[3].encode("utf-8"))

    def check_program(self, decls, file_paths=None) -> None:
        if file_paths is None:
            file_paths = [self.path] * len(decls)
        globals_list = []
        fn_list = []
        for i, decl in enumerate(decls):
            self.path = file_paths[i]
            if decl[0] == "global":
                _, line, col, name, typ, expr, nline, ncol = decl
                if name in NAMESPACES or name in BUILTINS:
                    self.err(nline, ncol, "E_SCRIPT_SYNTAX", f"reserved name '{name}' used as global")
                if name in self.globals or name in self.functions:
                    self.err(nline, ncol, "E_SCRIPT_DUP", f"duplicate top-level name '{name}'")
                self.globals[name] = (typ, nline, ncol)
                globals_list.append((decl, file_paths[i]))
            else:
                _, line, col, name, params, ret_type, body = decl
                if name in NAMESPACES or name in BUILTINS:
                    self.err(line, col, "E_SCRIPT_SYNTAX", f"reserved name '{name}' used as function")
                if name in self.functions or name in self.globals:
                    self.err(line, col, "E_SCRIPT_DUP", f"duplicate top-level name '{name}'")
                seen_params = set()
                for pname, _ptype, pline, pcol in params:
                    if pname in seen_params:
                        self.err(pline, pcol, "E_SCRIPT_DUP", f"duplicate parameter '{pname}'")
                    if pname in NAMESPACES or pname in BUILTINS:
                        self.err(pline, pcol, "E_SCRIPT_SYNTAX", f"reserved name '{pname}' used as parameter")
                    seen_params.add(pname)
                if len(params) > 8:
                    self.err(line, col, "E_SCRIPT_LIMIT", "more than 8 parameters")
                self.functions[name] = {"params": params, "ret": ret_type, "line": line, "col": col, "body": body}
                fn_list.append((decl, file_paths[i]))
        max_globals = 512 if self.v2 else 128
        max_functions = 256 if self.v2 else 64
        if len(globals_list) > max_globals:
            self.path = globals_list[max_globals][1]
            self.err(globals_list[max_globals][0][1], globals_list[max_globals][0][2], "E_SCRIPT_LIMIT", f"more than {max_globals} globals")
        if len(fn_list) > max_functions:
            self.path = fn_list[max_functions][1]
            self.err(fn_list[max_functions][0][1], fn_list[max_functions][0][2], "E_SCRIPT_LIMIT", f"more than {max_functions} functions")
        for decl, path in globals_list:
            self.path = path
            _, line, col, name, typ, expr, nline, ncol = decl
            self.check_expr_depth(expr, 1)
            got = self.check_const(expr)
            if got is None:
                continue
            if got != typ:
                self.err(line, col, "E_SCRIPT_TYPE", f"global '{name}' expects {typ}, found {got}")
        for name, sig in HOOK_SIGS.items():
            if name in self.functions:
                fn = self.functions[name]
                self.path = "scripts"
                params = [p[1] for p in fn["params"]]
                if params != sig[0] or fn["ret"] != sig[1]:
                    self.err(fn["line"], fn["col"], "E_SCRIPT_HOOK", f"hook '{name}' has wrong signature")
        for decl, path in fn_list:
            self.path = path
            _, line, col, name, params, ret_type, body = decl
            self.check_function(name, params, ret_type, body, line, col)
        max_pool = 256 * 1024 if self.v2 else 64 * 1024
        if self.max_expr_depth > 64:
            self.err(1, 1, "E_SCRIPT_LIMIT", "expression nesting/stack depth exceeds 64")
        if self.string_pool_bytes > max_pool:
            self.err(1, 1, "E_SCRIPT_LIMIT", f"string literal pool exceeds {max_pool // 1024} KiB")

    def check_const(self, node):
        tag = node[0]
        if tag == "int":
            return "int"
        if tag == "float":
            return "float"
        if tag == "str":
            return "string"
        if tag == "bool":
            return "bool"
        if tag == "var":
            self.err(node[1], node[2], "E_SCRIPT_CONST", "global initializer is not a constant expression")
            return None
        if tag == "call":
            self.err(node[1], node[2], "E_SCRIPT_CONST", "call is not allowed in a global initializer")
            return None
        if tag == "unary":
            _, line, col, op, operand = node
            inner = self.check_const(operand)
            if inner is None:
                return None
            if op == "-":
                if inner in ("int", "float"):
                    return inner
                self.err(line, col, "E_SCRIPT_CONST", "unary '-' requires int or float")
                return None
            if op == "!":
                if inner == "bool":
                    return "bool"
                self.err(line, col, "E_SCRIPT_CONST", "unary '!' requires bool")
                return None
        if tag == "binary":
            _, line, col, op, left, right = node
            lt = self.check_const(left)
            rt = self.check_const(right)
            if lt is None or rt is None:
                return None
            res = self.binary_result(op, lt, rt)
            if res is None:
                self.err(line, col, "E_SCRIPT_CONST", f"invalid constant operation '{op}' on {lt} and {rt}")
            elif op in ("/", "%") and rt in ("int", "float"):
                if not self.is_nonzero_const(right):
                    self.err(line, col, "E_SCRIPT_CONST", "division or modulo by zero in constant expression")
            return res
        return None

    def is_nonzero_const(self, node) -> bool:
        tag = node[0]
        if tag in ("int", "float"):
            return node[3] != 0
        if tag == "unary" and node[3] == "-":
            return self.is_nonzero_const(node[4])
        return True

    def binary_result(self, op: str, lt: str, rt: str):
        if op in ("+", "-", "*"):
            if lt == rt and lt in ("int", "float"):
                return lt
            return None
        if op == "/":
            if lt == rt and lt in ("int", "float"):
                return lt
            return None
        if op == "%":
            if lt == rt == "int":
                return "int"
            return None
        if op in ("<", "<=", ">", ">="):
            if lt == rt and lt in ("int", "float"):
                return "bool"
            return None
        if op in ("==", "!="):
            if lt == rt and lt in ("int", "float", "bool", "string"):
                return "bool"
            return None
        if op in ("&&", "||"):
            if lt == rt == "bool":
                return "bool"
            return None
        return None

    def check_function(self, name, params, ret_type, body, fn_line, fn_col) -> None:
        scopes: list[dict[str, str]] = [{}]
        locals_count = [0]
        for pname, ptype, _pline, _pcol in params:
            scopes[0][pname] = ptype
            locals_count[0] += 1
        self.loop_depth = 0
        self.current_ret = ret_type
        self.current_fn = name
        self.scopes = scopes
        self.locals_count = locals_count
        completes = self.check_block(body, new_scope=False)
        if ret_type != "void" and completes:
            self.err(fn_line, fn_col, "E_SCRIPT_RETURN", f"non-void function '{name}' can complete without returning")

    def lookup(self, name: str) -> str | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        if name in self.globals:
            return self.globals[name][0]
        return None

    def declare_local(self, name: str, typ: str, line: int, col: int) -> None:
        if name in NAMESPACES or name in BUILTINS:
            self.err(line, col, "E_SCRIPT_SYNTAX", f"reserved name '{name}' used as local")
        if name in self.globals:
            self.err(line, col, "E_SCRIPT_DUP", f"local '{name}' shadows global or duplicate")
        for scope in self.scopes:
            if name in scope:
                self.err(line, col, "E_SCRIPT_DUP", f"duplicate local '{name}'")
                break
        self.scopes[-1][name] = typ
        self.locals_count[0] += 1
        if self.locals_count[0] > 16:
            self.err(line, col, "E_SCRIPT_LIMIT", "more than 16 locals including parameters")

    def check_block(self, stmts, new_scope: bool = True) -> bool:
        if new_scope:
            self.scopes.append({})
        completes = True
        for stmt in stmts:
            if not completes:
                # Unreachable code is still type-checked; flow stays non-completing.
                self.check_statement(stmt)
                continue
            completes = self.check_statement(stmt)
        if new_scope:
            self.scopes.pop()
        return completes

    def check_statement(self, stmt) -> bool:
        tag = stmt[0]
        if tag == "let":
            _, line, col, name, typ, expr, nline, ncol = stmt
            self.check_expr_depth(expr, 1)
            got = self.check_expr(expr, expect_value=True)
            if got is not None and got != typ:
                self.err(line, col, "E_SCRIPT_TYPE", f"let '{name}' expects {typ}, found {got}")
            self.declare_local(name, typ, nline, ncol)
            return True
        if tag == "assign":
            _, line, col, name, expr = stmt
            got = self.check_expr(expr, expect_value=True)
            declared = self.lookup(name)
            if declared is None:
                self.err(line, col, "E_SCRIPT_UNDEFINED", f"assignment to undeclared name '{name}'")
            elif got is not None and got != declared:
                self.err(line, col, "E_SCRIPT_TYPE", f"assignment to '{name}' expects {declared}, found {got}")
            return True
        if tag == "callstmt":
            _, line, col, call = stmt
            self.check_expr(call, expect_value=False)
            return True
        if tag == "if":
            _, line, col, cond, body, else_node = stmt
            ctype = self.check_expr(cond, expect_value=True)
            if ctype is not None and ctype != "bool":
                self.err(line, col, "E_SCRIPT_TYPE", "if condition must be bool")
            then_completes = self.check_block(body)
            if else_node is None:
                return True
            if isinstance(else_node, list):
                else_completes = self.check_block(else_node)
            else:
                else_completes = self.check_statement(else_node)
            return then_completes or else_completes
        if tag == "while":
            _, line, col, cond, body = stmt
            ctype = self.check_expr(cond, expect_value=True)
            if ctype is not None and ctype != "bool":
                self.err(line, col, "E_SCRIPT_TYPE", "while condition must be bool")
            self.loop_depth += 1
            self.check_block(body)
            self.loop_depth -= 1
            return True
        if tag == "break":
            if self.loop_depth == 0:
                self.err(stmt[1], stmt[2], "E_SCRIPT_CONTROL", "break outside while")
            return False
        if tag == "continue":
            if self.loop_depth == 0:
                self.err(stmt[1], stmt[2], "E_SCRIPT_CONTROL", "continue outside while")
            return False
        if tag == "return":
            _, line, col, expr = stmt
            if expr is None:
                if self.current_ret != "void":
                    self.err(line, col, "E_SCRIPT_RETURN", "bare return in non-void function")
            else:
                got = self.check_expr(expr, expect_value=True)
                if self.current_ret == "void":
                    self.err(line, col, "E_SCRIPT_RETURN", "return with expression in void function")
                elif got is not None and got != self.current_ret:
                    self.err(line, col, "E_SCRIPT_TYPE", f"return expects {self.current_ret}, found {got}")
            return False
        return True

    def check_expr(self, node, expect_value: bool = True) -> str | None:
        tag = node[0]
        if tag == "int":
            return "int"
        if tag == "float":
            return "float"
        if tag == "str":
            return "string"
        if tag == "bool":
            return "bool"
        if tag == "var":
            _, line, col, name = node
            declared = self.lookup(name)
            if declared is None:
                self.err(line, col, "E_SCRIPT_UNDEFINED", f"unknown name '{name}'")
                return None
            return declared
        if tag == "unary":
            _, line, col, op, operand = node
            inner = self.check_expr(operand)
            if inner is None:
                return None
            if op == "-":
                if inner in ("int", "float"):
                    return inner
                self.err(line, col, "E_SCRIPT_TYPE", "unary '-' requires int or float")
                return None
            if inner == "bool":
                return "bool"
            self.err(line, col, "E_SCRIPT_TYPE", "unary '!' requires bool")
            return None
        if tag == "binary":
            _, line, col, op, left, right = node
            lt = self.check_expr(left)
            rt = self.check_expr(right)
            if lt is None or rt is None:
                return None
            res = self.binary_result(op, lt, rt)
            if res is None:
                self.err(line, col, "E_SCRIPT_TYPE", f"invalid operands '{op}' for {lt} and {rt}")
            return res
        if tag == "call":
            return self.check_call(node, expect_value)
        return None

    def check_call(self, node, expect_value: bool) -> str | None:
        _, line, col, callee, args = node
        arg_types = []
        for arg in args:
            at = self.check_expr(arg)
            arg_types.append(at)
        if callee[0] == "host":
            _, ns, fn_name = callee
            table = HOST_SIGNATURES.get(ns)
            if table is None:
                self.err(line, col, "E_SCRIPT_UNDEFINED", f"unknown namespace '{ns}'")
                return None
            sig = table.get(fn_name)
            if sig is None:
                self.err(line, col, "E_SCRIPT_UNDEFINED", f"unknown host function '{ns}.{fn_name}'")
                return None
            expect_params, ret = sig
            if len(args) != len(expect_params):
                self.err(line, col, "E_SCRIPT_CALL", f"'{ns}.{fn_name}' expects {len(expect_params)} arguments, found {len(args)}")
            else:
                for i, (got, want) in enumerate(zip(arg_types, expect_params)):
                    if got is not None and got != want:
                        self.err(line, col, "E_SCRIPT_TYPE", f"argument {i + 1} of '{ns}.{fn_name}' expects {want}, found {got}")
            self.calls.append((self.path, ns, fn_name, node, args))
            if ret == "void":
                if expect_value:
                    self.err(line, col, "E_SCRIPT_TYPE", f"void function '{ns}.{fn_name}' used as a value")
                return None
            return ret
        # name call: builtin or user function
        _, name = callee
        if name in BUILTINS:
            expect_params, ret = BUILTIN_SIGNATURES[name]
            if len(args) != len(expect_params):
                self.err(line, col, "E_SCRIPT_CALL", f"builtin '{name}' expects {len(expect_params)} arguments, found {len(args)}")
            else:
                for i, (got, want) in enumerate(zip(arg_types, expect_params)):
                    if got is not None and got != want:
                        self.err(line, col, "E_SCRIPT_TYPE", f"argument {i + 1} of '{name}' expects {want}, found {got}")
            if ret == "void" and expect_value:
                self.err(line, col, "E_SCRIPT_TYPE", f"void builtin '{name}' used as a value")
            return ret if ret != "void" else None
        fn = self.functions.get(name)
        if fn is None:
            self.err(line, col, "E_SCRIPT_UNDEFINED", f"unknown function '{name}'")
            if expect_value:
                return "int"
            return None
        expect_params = [p[1] for p in fn["params"]]
        if len(args) != len(expect_params):
            self.err(line, col, "E_SCRIPT_CALL", f"'{name}' expects {len(expect_params)} arguments, found {len(args)}")
        else:
            for i, (got, want) in enumerate(zip(arg_types, expect_params)):
                if got is not None and got != want:
                    self.err(line, col, "E_SCRIPT_TYPE", f"argument {i + 1} of '{name}' expects {want}, found {got}")
        if fn["ret"] == "void":
            if expect_value:
                self.err(line, col, "E_SCRIPT_TYPE", f"void function '{name}' used as a value")
            return None
        return fn["ret"]


# ---------------------------------------------------------------------------
# Pack checker
# ---------------------------------------------------------------------------

class PackChecker:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.diags: list[Diag] = []
        self.manifest: dict = {}
        self.levels: dict[str, dict] = {}
        self.textures: dict[str, str] = {}
        self.sprites: dict[str, str] = {}
        self.sounds: dict[str, dict] = {}
        self.script: ScriptSemantics | None = None
        self.script_decls = None
        self.ui_screens: set[str] = set()
        self.fonts: dict[str, str] = {}
        self.scripts_list: list[str] = []
        self.stats = {
            "levels": 0,
            "records": {},
            "textures": 0,
            "sprites": 0,
            "sounds": 0,
            "script_functions": 0,
            "script_globals": 0,
        }
        self.used_sound_ids: set[str] = set()
        self.used_level_ids: set[str] = set()
        self.used_entity_ids: set[str] = set()
        self.all_entity_ids: set[str] = set()
        self._wav_cache: dict[str, bool] = {}

    def diag(self, path: str, line: int, col: int, code: str, msg: str) -> None:
        self.diags.append(Diag(path, line, col, code, msg))

    def read_text(self, rel: str, limit: int, code: str) -> list[str] | None:
        path = self.root / rel
        try:
            data = path.read_bytes()
        except OSError:
            self.diag(rel, 1, 1, code, "file is missing or unreadable")
            return None
        if len(data) > limit:
            self.diag(rel, 1, 1, code, f"file exceeds {limit} bytes")
        if data.startswith(b"\xef\xbb\xbf"):
            self.diag(rel, 1, 1, code, "UTF-8 byte-order mark is not allowed")
            data = data[3:]
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            self.diag(rel, 1, 1, code, "file is not valid UTF-8")
            return None
        if not text.endswith("\n"):
            self.diag(rel, text.count("\n") + 1, 1, code, "final newline is required")
        lines = text.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        return [line[:-1] if line.endswith("\r") else line for line in lines]

    def resolve_file(self, rel: str, err_path: str, line: int, col: int, code: str) -> Path | None:
        msg = path_syntax_error(rel)
        if msg:
            self.diag(err_path, line, col, code, msg)
            return None
        p = self.root / rel
        try:
            resolved = p.resolve(strict=True)
        except OSError:
            self.diag(err_path, line, col, code, f"referenced file '{rel}' does not exist")
            return None
        if not resolved.is_file():
            self.diag(err_path, line, col, code, f"referenced path '{rel}' is not a regular file")
            return None
        if not resolved.is_relative_to(self.root):
            self.diag(err_path, line, col, code, f"path '{rel}' escapes the pack root")
            return None
        return resolved

    # -- manifest -----------------------------------------------------------

    def allowed_binding_tokens(self) -> set[str]:
        allowed = {"Enter", "Escape", "Tab", "Backspace", "Space", "MouseLeft", "MouseRight", "MouseMiddle"}
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            allowed.add("Key" + letter)
        for digit in "0123456789":
            allowed.add("Digit" + digit)
        for arrow in ("Up", "Down", "Left", "Right"):
            allowed.add("Arrow" + arrow)
        for mod in ("ShiftLeft", "ShiftRight", "ControlLeft", "ControlRight"):
            allowed.add(mod)
        return allowed

    def check_manifest(self) -> None:
        rel = "game.kiln"
        lines = self.read_text(rel, TEXT_LIMITS[rel], "E_MANIFEST_HEADER")
        if lines is None:
            return
        version = 2 if lines and lines[0] == "kiln-manifest 2" else 1
        self.manifest_version = version
        expected_header = f"kiln-manifest {version}"
        if not lines or lines[0] not in ("kiln-manifest 1", "kiln-manifest 2"):
            self.diag(rel, 1, 1, "E_MANIFEST_HEADER", "first line must be exactly 'kiln-manifest 1' or 'kiln-manifest 2'")
            if not lines:
                return
        if any(line.strip() == expected_header for line in lines[1:]):
            self.diag(rel, 1, 1, "E_MANIFEST_HEADER", "duplicate manifest header")
        if version == 2:
            section_order = ["manifest", "meta", "bindings", "ui", "fonts", "scripts", "levels", "textures", "sprites"]
        else:
            section_order = ["manifest", "bindings", "levels", "textures", "sprites"]
        sections: dict[str, list[tuple[int, str, str]]] = {}
        current: str | None = None
        last_section_idx = -1
        for idx in range(1, len(lines)):
            lineno = idx + 1
            raw = lines[idx]
            stripped = split_comment(raw).strip()
            if not stripped:
                continue
            if stripped.startswith("["):
                m = LIST_HEADER_RE.match(stripped)
                if not m or m.group(1) not in section_order:
                    self.diag(rel, lineno, 1, "E_MANIFEST_SECTION", f"unknown section '{stripped}'")
                    current = None
                    continue
                name = m.group(1)
                sec_idx = section_order.index(name)
                if name in sections:
                    self.diag(rel, lineno, 1, "E_MANIFEST_SECTION", f"duplicate section [{name}]")
                elif sec_idx < last_section_idx:
                    self.diag(rel, lineno, 1, "E_MANIFEST_SECTION", f"section [{name}] is out of order")
                last_section_idx = sec_idx
                sections.setdefault(name, [])
                current = name
                continue
            if current is None:
                self.diag(rel, lineno, 1, "E_MANIFEST_SYNTAX", "entry line outside a section")
                continue
            if "=" not in stripped:
                self.diag(rel, lineno, 1, "E_MANIFEST_SYNTAX", "expected key = value")
                continue
            key, value = stripped.split("=", 1)
            key = key.strip()
            value = value.strip()
            if not key or not value:
                self.diag(rel, lineno, 1, "E_MANIFEST_SYNTAX", "empty key or value")
                continue
            sections[current].append((lineno, key, value))
        for name in section_order:
            if name not in sections:
                self.diag(rel, 1, 1, "E_MANIFEST_SECTION", f"missing section [{name}]")

        self.check_manifest_section(rel, sections.get("manifest", []))
        if version == 2:
            self.check_meta_v2(rel, sections.get("meta", []))
            self.check_bindings_v2(rel, sections.get("bindings", []))
            self.check_ui_v2(rel, sections.get("ui", []))
            self.check_fonts_v2(rel, sections.get("fonts", []))
            self.check_scripts_v2(rel, sections.get("scripts", []))
        else:
            self.check_bindings(rel, sections.get("bindings", []))
        self.check_table_section(rel, "levels", sections.get("levels", []), ".lvl", required_nonempty=True)
        self.check_table_section(rel, "textures", sections.get("textures", []), ".ktex", required_nonempty=True)
        self.check_table_section(rel, "sprites", sections.get("sprites", []), ".ktex", required_nonempty=False)
        if "start_level" in self.manifest and "levels" in self.manifest:
            if self.manifest["start_level"] not in self.levels:
                self.diag(rel, 1, 1, "E_MANIFEST_VALUE", f"start_level '{self.manifest['start_level']}' is not a key in [levels]")

    def check_manifest_section(self, rel: str, entries) -> None:
        v2 = getattr(self, "manifest_version", 1) == 2
        if v2:
            ordered = ["title", "start_level", "palette", "sound_bank", "seed", "tick_rate", "script_fuel"]
            required_keys = ["title", "start_level", "palette", "sound_bank"]
            path_keys = (("palette", ".kpal"), ("sound_bank", ".ksnd"))
        else:
            ordered = ["title", "start_level", "entry_script", "palette", "font", "sound_bank", "seed", "tick_rate", "script_fuel"]
            required_keys = ["title", "start_level", "entry_script", "palette", "font", "sound_bank"]
            path_keys = (("entry_script", ".ks"), ("palette", ".kpal"), ("font", ".kfont"), ("sound_bank", ".ksnd"))
        seen: dict[str, tuple[int, str]] = {}
        last_order = -1
        for lineno, key, value in entries:
            if key not in ordered:
                self.diag(rel, lineno, 1, "E_MANIFEST_KEY", f"unknown [manifest] key '{key}'")
                continue
            if key in seen:
                self.diag(rel, lineno, 1, "E_MANIFEST_DUP", f"duplicate [manifest] key '{key}'")
                continue
            order_idx = ordered.index(key)
            if order_idx < last_order:
                self.diag(rel, lineno, 1, "E_MANIFEST_SYNTAX", f"key '{key}' is out of manifest order")
            last_order = order_idx
            seen[key] = (lineno, value)
        for key in required_keys:
            if key not in seen:
                self.diag(rel, 1, 1, "E_MANIFEST_MISSING", f"missing required [manifest] key '{key}'")
        if "title" in seen:
            lineno, value = seen["title"]
            parsed, err = parse_string_token(value, 64)
            if err:
                self.diag(rel, lineno, 1, "E_MANIFEST_VALUE", f"title: {err}")
            else:
                self.manifest["title"] = parsed
        if "start_level" in seen:
            lineno, value = seen["start_level"]
            if not is_ident(value):
                self.diag(rel, lineno, 1, "E_MANIFEST_VALUE", "start_level must be an ident")
            else:
                self.manifest["start_level"] = value
        for key, ext in path_keys:
            if key not in seen:
                continue
            lineno, value = seen[key]
            parsed, err = parse_string_token(value, 96)
            if err:
                self.diag(rel, lineno, 1, "E_MANIFEST_PATH", f"{key}: {err}")
                continue
            if not parsed.endswith(ext):
                self.diag(rel, lineno, 1, "E_MANIFEST_PATH", f"{key} must end in {ext}")
                continue
            self.resolve_file(parsed, rel, lineno, 1, "E_MANIFEST_PATH")
            self.manifest[key] = parsed
        if "seed" in seen:
            lineno, value = seen["seed"]
            try:
                if HEX_INT_RE.match(value):
                    seed = int(value, 16)
                elif DEC_INT_RE.match(value):
                    seed = int(value, 10)
                else:
                    seed = -1
            except ValueError:
                seed = -1
            if seed < 0 or seed > 0xFFFFFFFFFFFFFFFF:
                self.diag(rel, lineno, 1, "E_MANIFEST_VALUE", "seed must be an unsigned 64-bit decimal or 0x hex value")
            else:
                self.manifest["seed"] = seed
        if "tick_rate" in seen:
            lineno, value = seen["tick_rate"]
            if value != "60":
                self.diag(rel, lineno, 1, "E_MANIFEST_VALUE", "tick_rate must be 60")
            else:
                self.manifest["tick_rate"] = 60
        if "script_fuel" in seen:
            lineno, value = seen["script_fuel"]
            if not DEC_INT_RE.match(value) or not (1000 <= int(value) <= 1000000):
                self.diag(rel, lineno, 1, "E_MANIFEST_VALUE", "script_fuel must be in 1000..=1000000")
            else:
                self.manifest["script_fuel"] = int(value)

    def check_meta_v2(self, rel: str, entries) -> None:
        ordered = ["slug", "tagline", "mouse_look"]
        seen: dict[str, tuple[int, str]] = {}
        last = -1
        for lineno, key, value in entries:
            if key not in ordered:
                self.diag(rel, lineno, 1, "E_MANIFEST_KEY", f"unknown [meta] key '{key}'")
                continue
            if key in seen:
                self.diag(rel, lineno, 1, "E_MANIFEST_DUP", f"duplicate [meta] key '{key}'")
                continue
            idx = ordered.index(key)
            if idx < last:
                self.diag(rel, lineno, 1, "E_MANIFEST_SYNTAX", f"key '{key}' is out of [meta] order")
            last = idx
            seen[key] = (lineno, value)
        for key in ordered:
            if key not in seen:
                self.diag(rel, 1, 1, "E_MANIFEST_MISSING", f"missing required [meta] key '{key}'")
        if "slug" in seen:
            lineno, value = seen["slug"]
            if not is_ident(value) or len(value) > 32:
                self.diag(rel, lineno, 1, "E_MANIFEST_VALUE", "slug must be an ident of 1..=32 bytes")
            else:
                self.manifest["slug"] = value
        if "tagline" in seen:
            lineno, value = seen["tagline"]
            parsed, err = parse_string_token(value, 64)
            if err:
                self.diag(rel, lineno, 1, "E_MANIFEST_VALUE", f"tagline: {err}")
            else:
                self.manifest["tagline"] = parsed
        if "mouse_look" in seen:
            lineno, value = seen["mouse_look"]
            if value not in ("yes", "no"):
                self.diag(rel, lineno, 1, "E_MANIFEST_VALUE", "mouse_look must be yes or no")
            else:
                self.manifest["mouse_look"] = value == "yes"

    def check_bindings_v2(self, rel: str, entries) -> None:
        allowed = self.allowed_binding_tokens()
        seen_keys: set[str] = set()
        self.manifest["bindings"] = {}
        for lineno, key, value in entries:
            if not is_ident(key):
                self.diag(rel, lineno, 1, "E_MANIFEST_KEY", f"binding key '{key}' is not an ident")
                continue
            if key in seen_keys:
                self.diag(rel, lineno, 1, "E_MANIFEST_DUP", f"duplicate binding '{key}'")
                continue
            seen_keys.add(key)
            tokens = value.split()
            if not (1 <= len(tokens) <= 8):
                self.diag(rel, lineno, 1, "E_MANIFEST_VALUE", f"binding '{key}' must have 1..=8 tokens")
                continue
            if len(set(tokens)) != len(tokens):
                self.diag(rel, lineno, 1, "E_MANIFEST_BINDING_DUP", f"duplicate token in binding '{key}'")
            bad = False
            for tok in tokens:
                if tok not in allowed:
                    self.diag(rel, lineno, 1, "E_MANIFEST_BINDING_TOKEN", f"unknown input token '{tok}'")
                    bad = True
            if not bad:
                self.manifest["bindings"][key] = tokens
        if len(seen_keys) > 64:
            self.diag(rel, 1, 1, "E_MANIFEST_VALUE", "more than 64 binding actions")
        for action in ("use", "pause"):
            if action not in seen_keys:
                self.diag(rel, 1, 1, "E_MANIFEST_MISSING", f"missing required binding '{action}'")

    def check_ui_v2(self, rel: str, entries) -> None:
        if len(entries) != 1 or entries[0][1] != "file":
            self.diag(rel, entries[0][0] if entries else 1, 1, "E_MANIFEST_KEY", "[ui] must contain exactly the key 'file'")
            if not entries:
                return
        lineno, _key, value = entries[0]
        parsed, err = parse_string_token(value, 96)
        if err:
            self.diag(rel, lineno, 1, "E_MANIFEST_PATH", f"ui file: {err}")
            return
        if not parsed.endswith(".kui"):
            self.diag(rel, lineno, 1, "E_MANIFEST_PATH", "ui file must end in .kui")
            return
        if self.resolve_file(parsed, rel, lineno, 1, "E_MANIFEST_PATH") is None:
            return
        lines = self.read_text(parsed, 128 * 1024, "E_UI_HEADER")
        if lines is None:
            return
        if not lines or lines[0] != "kiln-ui 1":
            self.diag(parsed, 1, 1, "E_UI_HEADER", "first line must be exactly 'kiln-ui 1'")
            return
        screens: list[str] = []
        for idx in range(1, len(lines)):
            stripped = split_comment(lines[idx]).strip()
            if not stripped or not stripped.startswith("["):
                continue
            inner = stripped[1:-1] if stripped.endswith("]") else ""
            if inner.startswith("screen "):
                sid = inner[len("screen "):]
                if not re.match(r"^[a-z][a-z0-9_]{0,23}$", sid):
                    self.diag(parsed, idx + 1, 1, "E_UI_SCREEN", f"invalid screen id '{sid}'")
                    continue
                if sid in screens:
                    self.diag(parsed, idx + 1, 1, "E_UI_DUP", f"duplicate screen id '{sid}'")
                else:
                    screens.append(sid)
        if "play" not in screens:
            self.diag(parsed, 1, 1, "E_UI_SECTION", "missing required [screen play] section")
        self.ui_screens = set(screens)
        self.manifest["ui"] = parsed

    def check_fonts_v2(self, rel: str, entries) -> None:
        table: dict[str, str] = {}
        for lineno, key, value in entries:
            if not is_ident(key):
                self.diag(rel, lineno, 1, "E_MANIFEST_KEY", f"[fonts] id '{key}' is not an ident")
                continue
            if key in table:
                self.diag(rel, lineno, 1, "E_MANIFEST_DUP", f"duplicate [fonts] id '{key}'")
                continue
            parsed, err = parse_string_token(value, 96)
            if err or not parsed.endswith(".kfont"):
                self.diag(rel, lineno, 1, "E_MANIFEST_PATH", f"[fonts] '{key}' must be a .kfont path")
                continue
            if self.resolve_file(parsed, rel, lineno, 1, "E_MANIFEST_PATH") is None:
                continue
            self.check_font(parsed)
            try:
                ftext = (self.root / parsed).read_text(encoding="utf-8").splitlines()
                fname = None
                for fl in ftext:
                    if fl.strip().startswith("name") and "=" in fl:
                        fname = fl.split("=", 1)[1].strip()
                        break
                if fname != key:
                    self.diag(rel, lineno, 1, "E_MANIFEST_NAME", f"font '{key}' file name is '{fname}'")
            except OSError:
                pass
            table[key] = parsed
        if not (1 <= len(table) <= 32):
            self.diag(rel, 1, 1, "E_MANIFEST_VALUE", "[fonts] must contain 1..=32 entries")
        self.fonts = table
        self.manifest["fonts"] = table

    def check_scripts_v2(self, rel: str, entries) -> None:
        table: dict[str, str] = {}
        for lineno, key, value in entries:
            if not is_ident(key):
                self.diag(rel, lineno, 1, "E_MANIFEST_KEY", f"[scripts] unit '{key}' is not an ident")
                continue
            if key in table:
                self.diag(rel, lineno, 1, "E_MANIFEST_DUP", f"duplicate [scripts] unit '{key}'")
                continue
            parsed, err = parse_string_token(value, 96)
            if err or not parsed.endswith(".ks"):
                self.diag(rel, lineno, 1, "E_MANIFEST_PATH", f"[scripts] '{key}' must be a .ks path")
                continue
            if self.resolve_file(parsed, rel, lineno, 1, "E_MANIFEST_PATH") is None:
                continue
            table[key] = parsed
        if not (1 <= len(table) <= 32):
            self.diag(rel, 1, 1, "E_MANIFEST_VALUE", "[scripts] must contain 1..=32 entries")
        self.scripts_list = list(table.values())
        self.manifest["scripts"] = table

    def check_bindings(self, rel: str, entries) -> None:
        required = ["move_forward", "move_back", "strafe_left", "strafe_right", "fire", "use", "pause", "weapon_next"]
        allowed_tokens = self.allowed_binding_tokens()
        seen_keys: set[str] = set()
        tokens_used: dict[str, str] = {}
        self.manifest["bindings"] = {}
        for lineno, key, value in entries:
            if not is_ident(key):
                self.diag(rel, lineno, 1, "E_MANIFEST_KEY", f"binding key '{key}' is not an ident")
                continue
            if key in seen_keys:
                self.diag(rel, lineno, 1, "E_MANIFEST_DUP", f"duplicate binding '{key}'")
                continue
            seen_keys.add(key)
            if value not in allowed_tokens:
                self.diag(rel, lineno, 1, "E_MANIFEST_BINDING_TOKEN", f"unknown input token '{value}'")
                continue
            if value in tokens_used:
                self.diag(rel, lineno, 1, "E_MANIFEST_BINDING_DUP", f"token '{value}' already bound to '{tokens_used[value]}'")
                continue
            tokens_used[value] = key
            self.manifest["bindings"][key] = value
        for action in required:
            if action not in seen_keys:
                self.diag(rel, 1, 1, "E_MANIFEST_MISSING", f"missing required binding '{action}'")

    def check_table_section(self, rel: str, section: str, entries, ext: str, required_nonempty: bool) -> None:
        table: dict[str, str] = {}
        for lineno, key, value in entries:
            if not is_ident(key):
                self.diag(rel, lineno, 1, "E_MANIFEST_KEY", f"[{section}] id '{key}' is not an ident")
                continue
            if key in table:
                self.diag(rel, lineno, 1, "E_MANIFEST_DUP", f"duplicate [{section}] id '{key}'")
                continue
            parsed, err = parse_string_token(value, 96)
            if err:
                self.diag(rel, lineno, 1, "E_MANIFEST_PATH", f"{key}: {err}")
                continue
            if not parsed.endswith(ext):
                self.diag(rel, lineno, 1, "E_MANIFEST_PATH", f"{key} must end in {ext}")
                continue
            if self.resolve_file(parsed, rel, lineno, 1, "E_MANIFEST_PATH") is None:
                continue
            table[key] = parsed
        if required_nonempty and not entries:
            self.diag(rel, 1, 1, "E_MANIFEST_MISSING", f"[{section}] must contain at least one entry")
        if section == "levels":
            self.levels = {k: {"path": v} for k, v in table.items()}
            self.manifest["levels"] = table
        elif section == "textures":
            self.textures = table
        else:
            self.sprites = table

    # -- palette / font / ktex / wav / sound bank ---------------------------

    def check_palette(self, rel: str) -> None:
        lines = self.read_text(rel, TEXT_LIMITS[".kpal"], "E_PALETTE_HEADER")
        if lines is None:
            return
        if not lines or lines[0] != "kiln-palette 1":
            self.diag(rel, 1, 1, "E_PALETTE_HEADER", "first line must be exactly 'kiln-palette 1'")
            if not lines:
                return
        if any(line.strip() == "kiln-palette 1" for line in lines[1:]):
            self.diag(rel, 1, 1, "E_PALETTE_HEADER", "duplicate palette header")
        entries = []
        for idx in range(1, len(lines)):
            stripped = split_comment(lines[idx]).strip()
            if not stripped:
                continue
            entries.append((idx + 1, stripped))
        if len(entries) != 256:
            self.diag(rel, 1, 1, "E_PALETTE_ENTRY", f"palette must have exactly 256 entries, found {len(entries)}")
        for lineno, value in entries[:256]:
            if not re.match(r"^[0-9A-Fa-f]{6}$", value):
                self.diag(rel, lineno, 1, "E_PALETTE_ENTRY", "palette entry must be 6 hexadecimal digits")
        for lineno, _value in entries[256:]:
            self.diag(rel, lineno, 1, "E_PALETTE_ENTRY", "palette has more than 256 entries")

    def check_font(self, rel: str) -> None:
        lines = self.read_text(rel, TEXT_LIMITS[".kfont"], "E_FONT_HEADER")
        if lines is None:
            return
        if not lines or lines[0] != "kiln-font 1":
            self.diag(rel, 1, 1, "E_FONT_HEADER", "first line must be exactly 'kiln-font 1'")
            if not lines:
                return
        if any(line.strip() == "kiln-font 1" for line in lines[1:]):
            self.diag(rel, 1, 1, "E_FONT_HEADER", "duplicate font header")
        idx = 1
        while idx < len(lines) and not split_comment(lines[idx]).strip():
            idx += 1
        if idx >= len(lines) or split_comment(lines[idx]).strip() != "[font]":
            self.diag(rel, min(idx + 1, len(lines)), 1, "E_FONT_FIELD", "missing [font] section")
            return
        idx += 1
        fields: dict[str, tuple[int, str]] = {}
        while idx < len(lines):
            stripped = split_comment(lines[idx]).strip()
            if stripped == "[glyphs]":
                idx += 1
                break
            if not stripped:
                idx += 1
                continue
            if "=" not in stripped:
                self.diag(rel, idx + 1, 1, "E_FONT_FIELD", "expected key = value in [font]")
                idx += 1
                continue
            key, value = [part.strip() for part in stripped.split("=", 1)]
            if key not in {"name", "height", "line_height", "fallback"}:
                self.diag(rel, idx + 1, 1, "E_FONT_FIELD", f"unknown [font] key '{key}'")
            elif key in fields:
                self.diag(rel, idx + 1, 1, "E_FONT_FIELD", f"duplicate [font] key '{key}'")
            else:
                fields[key] = (idx + 1, value)
            idx += 1
        else:
            self.diag(rel, 1, 1, "E_FONT_FIELD", "missing [glyphs] section")
            return
        for key in ("name", "height", "line_height", "fallback"):
            if key not in fields:
                self.diag(rel, 1, 1, "E_FONT_FIELD", f"missing required [font] key '{key}'")
        height = 0
        if "name" in fields:
            lineno, value = fields["name"]
            if not is_ident(value):
                self.diag(rel, lineno, 1, "E_FONT_FIELD", "font name must be an ident")
        if "height" in fields:
            lineno, value = fields["height"]
            if not DEC_INT_RE.match(value) or not (6 <= int(value) <= 16):
                self.diag(rel, lineno, 1, "E_FONT_FIELD", "height must be in 6..=16")
            else:
                height = int(value)
        if "line_height" in fields:
            lineno, value = fields["line_height"]
            if not DEC_INT_RE.match(value) or not (int(value) >= height and int(value) <= 24):
                self.diag(rel, lineno, 1, "E_FONT_FIELD", "line_height must be in height..=24")
        fallback = None
        if "fallback" in fields:
            lineno, value = fields["fallback"]
            if not DEC_INT_RE.match(value) or not (32 <= int(value) <= 126):
                self.diag(rel, lineno, 1, "E_FONT_FIELD", "fallback must be in 32..=126")
            else:
                fallback = int(value)
        glyphs: set[int] = set()
        block_count = 0
        while idx < len(lines):
            raw = lines[idx]
            stripped = split_comment(raw).strip()
            if not stripped:
                idx += 1
                continue
            m = GLYPH_HEADER_RE.match(raw.strip())
            if not m:
                self.diag(rel, idx + 1, 1, "E_FONT_GLYPH", "malformed glyph header")
                idx += 1
                continue
            lineno = idx + 1
            try:
                cp, width, advance = int(m.group(1)), int(m.group(2)), int(m.group(3))
            except ValueError:
                self.diag(rel, lineno, 1, "E_FONT_GLYPH", "glyph header fields must be integers")
                idx += 1
                continue
            if not (32 <= cp <= 126) or not (1 <= width <= 16) or not (width <= advance <= 16):
                self.diag(rel, lineno, 1, "E_FONT_GLYPH", "glyph codepoint/width/advance out of range")
            if cp in glyphs:
                self.diag(rel, lineno, 1, "E_FONT_DUP", f"duplicate glyph codepoint {cp}")
            glyphs.add(cp)
            block_count += 1
            if block_count > 95:
                self.diag(rel, lineno, 1, "E_FONT_GLYPH", "more than 95 glyphs")
            idx += 1
            for row_i in range(max(height, 0)):
                if idx >= len(lines):
                    self.diag(rel, lineno, 1, "E_FONT_GLYPH", f"glyph {cp} is missing rows")
                    break
                row = lines[idx]
                if len(row) != width or any(ch not in ".#" for ch in row):
                    self.diag(rel, idx + 1, 1, "E_FONT_GLYPH", f"glyph {cp} row has invalid characters or length")
                idx += 1
        if 32 not in glyphs:
            self.diag(rel, 1, 1, "E_FONT_MISSING", "required space glyph 32 is missing")
        if fallback is not None and fallback not in glyphs:
            self.diag(rel, 1, 1, "E_FONT_MISSING", f"required fallback glyph {fallback} is missing")

    def check_ktex(self, rel: str, expected_name: str, expected_kind: str) -> None:
        lines = self.read_text(rel, TEXT_LIMITS[".ktex"], "E_TEXTURE_HEADER")
        if lines is None:
            return
        if not lines or lines[0] != "kiln-texture 1":
            self.diag(rel, 1, 1, "E_TEXTURE_HEADER", "first line must be exactly 'kiln-texture 1'")
            if not lines:
                return
        if any(line.strip() == "kiln-texture 1" for line in lines[1:]):
            self.diag(rel, 1, 1, "E_TEXTURE_HEADER", "duplicate texture header")
        idx = 1
        while idx < len(lines):
            stripped = split_comment(lines[idx]).strip()
            if not stripped:
                idx += 1
                continue
            if stripped != "[texture]":
                self.diag(rel, idx + 1, 1, "E_TEXTURE_FIELD", "missing [texture] section")
                return
            idx += 1
            break
        fields: dict[str, tuple[int, str]] = {}
        frames_seen = False
        while idx < len(lines):
            raw = lines[idx].strip()
            stripped = split_comment(raw).strip()
            if not stripped:
                idx += 1
                continue
            if stripped == "[frame]":
                frames_seen = True
                break
            if stripped.startswith("["):
                self.diag(rel, idx + 1, 1, "E_TEXTURE_FIELD", f"unexpected section '{stripped}'")
                return
            if "=" not in raw:
                self.diag(rel, idx + 1, 1, "E_TEXTURE_FIELD", "expected key = value in [texture]")
                idx += 1
                continue
            key, value = [part.strip() for part in raw.split("=", 1)]
            if key not in {"name", "kind", "size", "frames", "transparent"}:
                self.diag(rel, idx + 1, 1, "E_TEXTURE_FIELD", f"unknown [texture] key '{key}'")
            elif key in fields:
                self.diag(rel, idx + 1, 1, "E_TEXTURE_FIELD", f"duplicate [texture] key '{key}'")
            else:
                fields[key] = (idx + 1, value)
            idx += 1
        for key in ("name", "kind", "size", "frames", "transparent"):
            if key not in fields:
                self.diag(rel, 1, 1, "E_TEXTURE_FIELD", f"missing required [texture] key '{key}'")
        name = kind = None
        width = height = frames = 0
        transparent = None
        if "name" in fields:
            lineno, value = fields["name"]
            if not is_ident(value):
                self.diag(rel, lineno, 1, "E_TEXTURE_FIELD", "name must be an ident")
            else:
                name = value
        if "kind" in fields:
            lineno, value = fields["kind"]
            if value not in ("texture", "sprite"):
                self.diag(rel, lineno, 1, "E_TEXTURE_FIELD", "kind must be 'texture' or 'sprite'")
            else:
                kind = value
        if "size" in fields:
            lineno, value = fields["size"]
            parts = value.split()
            if len(parts) != 2 or not all(DEC_INT_RE.match(p) for p in parts):
                self.diag(rel, lineno, 1, "E_TEXTURE_SIZE", "size must be '<width> <height>' integers")
            else:
                width, height = int(parts[0]), int(parts[1])
                if not (8 <= width <= 128 and 8 <= height <= 128 and width % 8 == 0 and height % 8 == 0):
                    self.diag(rel, lineno, 1, "E_TEXTURE_SIZE", "dimensions must be 8..=128 and multiples of 8")
        if "frames" in fields:
            lineno, value = fields["frames"]
            if not DEC_INT_RE.match(value) or not (1 <= int(value) <= 16):
                self.diag(rel, lineno, 1, "E_TEXTURE_FIELD", "frames must be an integer 1..=16")
            else:
                frames = int(value)
        if "transparent" in fields:
            lineno, value = fields["transparent"]
            if not STR_INT_RE.match(value) or not (-1 <= int(value) <= 255):
                self.diag(rel, lineno, 1, "E_TEXTURE_FIELD", "transparent must be an integer -1..=255")
            else:
                transparent = int(value)
        if kind == "texture":
            if (width, height) != (64, 64) or frames != 1 or transparent != -1:
                self.diag(rel, 1, 1, "E_TEXTURE_RULE", "texture kind requires 64x64, frames=1, transparent=-1")
        elif kind == "sprite":
            if transparent is None or not (0 <= transparent <= 255):
                self.diag(rel, 1, 1, "E_TEXTURE_RULE", "sprite kind requires transparent in 0..=255")
        if name is not None and name != expected_name:
            self.diag(rel, 1, 1, "E_MANIFEST_NAME", f"[texture] name '{name}' must equal manifest id '{expected_name}'")
        if kind is not None and kind != expected_kind:
            self.diag(rel, 1, 1, "E_MANIFEST_ASSET_KIND", f"manifest expects kind '{expected_kind}', file has '{kind}'")
        if not frames_seen:
            self.diag(rel, 1, 1, "E_TEXTURE_DATA", "missing [frame] sections")
            return
        if frames <= 0:
            return
        for frame_i in range(frames):
            while idx < len(lines) and not split_comment(lines[idx]).strip():
                idx += 1
            if idx >= len(lines) or lines[idx].strip() != "[frame]":
                self.diag(rel, min(idx + 1, len(lines)), 1, "E_TEXTURE_DATA", f"expected [frame] header for frame {frame_i}")
                return
            idx += 1
            for _row in range(max(height, 0)):
                if idx >= len(lines):
                    self.diag(rel, min(idx + 1, len(lines)), 1, "E_TEXTURE_DATA", f"frame {frame_i} has too few rows")
                    return
                row_line = lines[idx]
                row_stripped = row_line.strip()
                if not row_stripped or row_stripped.startswith(";"):
                    self.diag(rel, idx + 1, 1, "E_TEXTURE_DATA", "blank or comment line inside frame rows")
                    idx += 1
                    continue
                tokens = row_line.split()
                if len(tokens) != width:
                    self.diag(rel, idx + 1, 1, "E_TEXTURE_DATA", f"row has {len(tokens)} tokens, expected {width}")
                for tok in tokens:
                    if not HEX2_RE.match(tok):
                        self.diag(rel, idx + 1, 1, "E_TEXTURE_DATA", f"invalid byte token '{tok}'")
                        break
                idx += 1
        while idx < len(lines):
            stripped = split_comment(lines[idx]).strip()
            if stripped:
                self.diag(rel, idx + 1, 1, "E_TEXTURE_DATA", "unexpected content after frames")
                break
            idx += 1

    def check_wav(self, rel: str) -> bool:
        if rel in self._wav_cache:
            return self._wav_cache[rel]
        path = self.root / rel
        ok = True
        try:
            data = path.read_bytes()
        except OSError:
            self.diag(rel, 1, 1, "E_AUDIO_WAV", "WAV file is missing or unreadable")
            self._wav_cache[rel] = False
            return False
        if len(data) < 44:
            self.diag(rel, 1, 1, "E_AUDIO_WAV", "file shorter than the canonical 44-byte header")
            self._wav_cache[rel] = False
            return False
        try:
            riff, chunk_size, wave, fmt_id, fmt_size, audio_format, channels, rate, byte_rate, block_align, bits, data_id, data_bytes = struct.unpack("<4sI4s4sIHHIIHH4sI", data[:44])
        except struct.error:
            self.diag(rel, 1, 1, "E_AUDIO_WAV", "failed to unpack WAV header")
            self._wav_cache[rel] = False
            return False

        def bad(msg: str) -> None:
            nonlocal ok
            ok = False
            self.diag(rel, 1, 1, "E_AUDIO_WAV", msg)

        if riff != b"RIFF":
            bad("Chunk ID must be RIFF")
        if wave != b"WAVE":
            bad("Format must be WAVE")
        if fmt_id != b"fmt " or fmt_size != 16:
            bad("fmt subchunk must be 16 bytes")
        if audio_format != 1:
            bad("audio format must be 1 (PCM)")
        if channels != 1:
            bad("channels must be 1 (mono)")
        if rate not in ALLOWED_WAV_RATES:
            bad(f"sample rate {rate} not in 8000/11025/22050/44100/48000")
        if bits not in (8, 16):
            bad("bits per sample must be 8 or 16")
            block_align_expected = None
        else:
            block_align_expected = bits // 8
            if block_align != block_align_expected:
                bad("block align must equal bits/8")
            if byte_rate != rate * block_align_expected:
                bad("byte rate must equal sample_rate * (bits/8)")
        if data_id != b"data":
            bad("missing data subchunk")
        if chunk_size != 36 + data_bytes:
            bad("RIFF chunk size must be 36 + data_bytes")
        if len(data) != 44 + data_bytes:
            bad("file size must be exactly 44 + data_bytes")
        if data_bytes <= 0:
            bad("data_bytes must be positive")
        elif block_align_expected and data_bytes % block_align_expected != 0:
            bad("data_bytes must be a multiple of block align")
        if data_bytes > 4_000_000:
            bad("data_bytes exceeds 4_000_000")
        if byte_rate > 0:
            duration = data_bytes / byte_rate
            if duration <= 0 or duration > 60.0:
                bad("duration must be > 0 and <= 60.0 seconds")
        self._wav_cache[rel] = ok
        return ok

    def check_sound_bank(self, rel: str) -> None:
        lines = self.read_text(rel, TEXT_LIMITS[".ksnd"], "E_AUDIO_BANK_SYNTAX")
        if lines is None:
            return
        if not lines or lines[0] != "kiln-soundbank 1":
            self.diag(rel, 1, 1, "E_AUDIO_BANK_SYNTAX", "first line must be exactly 'kiln-soundbank 1'")
            if not lines:
                return
        if any(line.strip() == "kiln-soundbank 1" for line in lines[1:]):
            self.diag(rel, 1, 1, "E_AUDIO_BANK_SYNTAX", "duplicate sound bank header")
        count = 0
        for idx in range(1, len(lines)):
            lineno = idx + 1
            stripped = split_comment(lines[idx]).strip()
            if not stripped:
                continue
            tokens = stripped.split()
            if len(tokens) not in (4, 5) or tokens[0] != "sound":
                self.diag(rel, lineno, 1, "E_AUDIO_BANK_SYNTAX", "expected 'sound <id> <path> <kind> [gain=N]'")
                continue
            _, sid, spath, kind = tokens[:4]
            gain = 80
            if len(tokens) == 5:
                gtok = tokens[4]
                if not gtok.startswith("gain=") or not STR_INT_RE.match(gtok[5:]):
                    self.diag(rel, lineno, 1, "E_AUDIO_BANK_SYNTAX", f"malformed option '{gtok}'")
                    continue
                gain = int(gtok[5:])
            count += 1
            if count > 128:
                self.diag(rel, lineno, 1, "E_AUDIO_BANK_SYNTAX", "more than 128 sounds in bank")
            bad_field = False
            if not is_ident(sid):
                self.diag(rel, lineno, 1, "E_AUDIO_BANK_FIELD", f"invalid sound id '{sid}'")
                bad_field = True
            if sid in self.sounds:
                self.diag(rel, lineno, 1, "E_AUDIO_BANK_DUP", f"duplicate sound id '{sid}'")
            if kind not in ("sfx", "music"):
                self.diag(rel, lineno, 1, "E_AUDIO_BANK_FIELD", f"invalid kind '{kind}'")
                bad_field = True
            if not (0 <= gain <= 100):
                self.diag(rel, lineno, 1, "E_AUDIO_BANK_FIELD", "gain must be in 0..=100")
                bad_field = True
            pmsg = path_syntax_error(spath)
            if pmsg or not spath.endswith(".wav"):
                self.diag(rel, lineno, 1, "E_AUDIO_BANK_FIELD", f"invalid WAV path '{spath}': {pmsg or 'must end in .wav'}")
                bad_field = True
            else:
                resolved = self.resolve_file(spath, rel, lineno, 1, "E_AUDIO_BANK_FILE")
                if resolved is None or not self.check_wav(spath):
                    self.diag(rel, lineno, 1, "E_AUDIO_BANK_FILE", f"referenced WAV '{spath}' is missing or invalid")
            if not bad_field:
                self.sounds[sid] = {"path": spath, "kind": kind, "gain": gain, "line": lineno}
        self.stats["sounds"] = len(self.sounds)

    # -- levels -------------------------------------------------------------

    def check_level(self, level_id: str, rel: str) -> None:
        lines = self.read_text(rel, TEXT_LIMITS[".lvl"], "E_LEVEL_HEADER")
        if lines is None:
            return
        if not lines or lines[0] != "kiln-level 1":
            self.diag(rel, 1, 1, "E_LEVEL_HEADER", "first line must be exactly 'kiln-level 1'")
            if not lines:
                return
        if any(line.strip() == "kiln-level 1" for line in lines[1:]):
            self.diag(rel, 1, 1, "E_LEVEL_HEADER", "duplicate level header")
        order = ["level", "legend", "grid", "records"]
        sections: dict[str, int] = {}
        name = None
        width = height = 0
        legend: dict[str, tuple] = {}
        grid: list[str] = []
        records: list[dict] = []
        idx = 1
        last_sec = -1
        while idx < len(lines):
            stripped = split_comment(lines[idx]).strip()
            if not stripped:
                idx += 1
                continue
            if not stripped.startswith("["):
                self.diag(rel, idx + 1, 1, "E_LEVEL_SECTION", "content outside a section")
                idx += 1
                continue
            m = LIST_HEADER_RE.match(stripped)
            if not m or m.group(1) not in order:
                self.diag(rel, idx + 1, 1, "E_LEVEL_SECTION", f"unknown section '{stripped}'")
                idx += 1
                continue
            sec = m.group(1)
            if sec in sections:
                self.diag(rel, idx + 1, 1, "E_LEVEL_SECTION", f"duplicate section [{sec}]")
            elif order.index(sec) < last_sec:
                self.diag(rel, idx + 1, 1, "E_LEVEL_SECTION", f"section [{sec}] is out of order")
            last_sec = max(last_sec, order.index(sec))
            sections[sec] = idx + 1
            idx += 1
            if sec == "level":
                fields: dict[str, tuple[int, str]] = {}
                while idx < len(lines):
                    s = split_comment(lines[idx]).strip()
                    if s.startswith("["):
                        break
                    if not s:
                        idx += 1
                        continue
                    if "=" not in s:
                        self.diag(rel, idx + 1, 1, "E_LEVEL_KEY", "expected key = value in [level]")
                        idx += 1
                        continue
                    key, value = [p.strip() for p in s.split("=", 1)]
                    if key not in {"name", "size"}:
                        self.diag(rel, idx + 1, 1, "E_LEVEL_KEY", f"unknown [level] key '{key}'")
                    elif key in fields:
                        self.diag(rel, idx + 1, 1, "E_LEVEL_KEY", f"duplicate [level] key '{key}'")
                    else:
                        fields[key] = (idx + 1, value)
                    idx += 1
                for key in ("name", "size"):
                    if key not in fields:
                        self.diag(rel, 1, 1, "E_LEVEL_MISSING", f"missing [level] key '{key}'")
                if "name" in fields:
                    lineno, value = fields["name"]
                    parsed, err = parse_string_token(value, 64)
                    if err:
                        self.diag(rel, lineno, 1, "E_LEVEL_VALUE", f"name: {err}")
                    elif not (1 <= len(parsed) <= 64):
                        self.diag(rel, lineno, 1, "E_LEVEL_VALUE", "name length must be 1..=64")
                    else:
                        name = parsed
                if "size" in fields:
                    lineno, value = fields["size"]
                    parts = value.split()
                    if len(parts) != 2 or not all(DEC_INT_RE.match(p) for p in parts):
                        self.diag(rel, lineno, 1, "E_LEVEL_VALUE", "size must be '<width> <height>'")
                    else:
                        width, height = int(parts[0]), int(parts[1])
                        if not (3 <= width <= 128 and 3 <= height <= 128):
                            self.diag(rel, lineno, 1, "E_LEVEL_VALUE", "width and height must be 3..=128")
            elif sec == "legend":
                while idx < len(lines):
                    s = split_comment(lines[idx]).strip()
                    if s.startswith("["):
                        break
                    if not s:
                        idx += 1
                        continue
                    lineno = idx + 1
                    tokens = s.split()
                    ok_line = True
                    if len(tokens) == 4 and tokens[1] == "=" and tokens[2] == "wall":
                        ch = tokens[0]
                        if not char_token_ok(ch):
                            self.diag(rel, lineno, 1, "E_LEVEL_LEGEND", "invalid tile char")
                            ok_line = False
                        elif not is_ident(tokens[3]):
                            self.diag(rel, lineno, 1, "E_LEVEL_LEGEND", "wall texture id must be an ident")
                            ok_line = False
                        elif ch in legend:
                            self.diag(rel, lineno, 1, "E_LEVEL_LEGEND_DUP", f"duplicate legend char '{ch}'")
                            ok_line = False
                        else:
                            legend[ch] = ("wall", tokens[3])
                            if tokens[3] not in self.textures:
                                self.diag(rel, lineno, 1, "E_LEVEL_TEXTURE", f"unknown wall texture '{tokens[3]}'")
                    elif len(tokens) == 5 and tokens[1] == "=" and tokens[2] == "floor":
                        ch = tokens[0]
                        if not char_token_ok(ch):
                            self.diag(rel, lineno, 1, "E_LEVEL_LEGEND", "invalid tile char")
                            ok_line = False
                        elif not (DEC_INT_RE.match(tokens[3]) and DEC_INT_RE.match(tokens[4])):
                            self.diag(rel, lineno, 1, "E_LEVEL_VALUE", "floor/ceiling colours must be integers")
                            ok_line = False
                        elif not (0 <= int(tokens[3]) <= 255 and 0 <= int(tokens[4]) <= 255):
                            self.diag(rel, lineno, 1, "E_LEVEL_VALUE", "floor/ceiling colours must be in 0..=255")
                            ok_line = False
                        elif ch in legend:
                            self.diag(rel, lineno, 1, "E_LEVEL_LEGEND_DUP", f"duplicate legend char '{ch}'")
                            ok_line = False
                        else:
                            legend[ch] = ("floor", int(tokens[3]), int(tokens[4]))
                    else:
                        self.diag(rel, lineno, 1, "E_LEVEL_LEGEND", "malformed legend line")
                        ok_line = False
                    idx += 1
                if not legend:
                    self.diag(rel, sections.get("legend", 1), 1, "E_LEVEL_LEGEND", "legend must define at least one entry")
            elif sec == "grid":
                for _row in range(height):
                    if idx >= len(lines):
                        self.diag(rel, len(lines), 1, "E_LEVEL_GRID", "grid has too few rows")
                        break
                    row = lines[idx]
                    lineno = idx + 1
                    if len(row) != width:
                        self.diag(rel, lineno, 1, "E_LEVEL_GRID", f"grid row has {len(row)} chars, expected {width}")
                    else:
                        for col, ch in enumerate(row):
                            if ch not in legend:
                                self.diag(rel, lineno, col + 1, "E_LEVEL_GRID", f"undefined grid char '{ch}'")
                    grid.append(row)
                    idx += 1
                if idx >= len(lines) or lines[idx].strip() != "[records]":
                    self.diag(rel, min(idx + 1, len(lines)), 1, "E_LEVEL_GRID", "the line after the grid rows must be [records]")
                    while idx < len(lines) and lines[idx].strip() != "[records]":
                        idx += 1
            elif sec == "records":
                while idx < len(lines):
                    s = split_comment(lines[idx]).strip()
                    if s.startswith("["):
                        break
                    if not s:
                        idx += 1
                        continue
                    rec = self.parse_record(rel, idx + 1, s)
                    if rec is not None:
                        records.append(rec)
                    idx += 1
        for sec in order:
            if sec not in sections:
                self.diag(rel, 1, 1, "E_LEVEL_SECTION", f"missing section [{sec}]")
        floor_cells = sum(
            1 for row in grid for ch in row if ch in legend and legend[ch][0] == "floor"
        )
        if grid and floor_cells == 0:
            self.diag(rel, sections.get("grid", 1), 1, "E_LEVEL_GRID", "level must contain at least one floor cell")

        # Record-level structural checks after all records are known.
        spawns = 0
        ids: set[str] = set()
        door_cells: dict[tuple[int, int], str] = {}
        for rec in records:
            if rec["id"] in ids:
                self.diag(rel, rec["line"], 1, "E_LEVEL_RECORD_DUP", f"duplicate record id '{rec['id']}'")
            ids.add(rec["id"])
            self.all_entity_ids.add(rec["id"])
            self.stats["records"][rec["kind"]] = self.stats["records"].get(rec["kind"], 0) + 1
            if rec["kind"] == "spawn":
                spawns += 1
                if spawns > 1:
                    self.diag(rel, rec["line"], 1, "E_LEVEL_SPAWN", "more than one spawn record")
        if spawns == 0:
            self.diag(rel, sections.get("records", 1), 1, "E_LEVEL_SPAWN", "exactly one spawn record is required")
        if len(records) > 512:
            self.diag(rel, records[512]["line"], 1, "E_LEVEL_LIMIT", "more than 512 records")

        def cell_kind(cx: int, cy: int):
            if not (0 <= cx < width and 0 <= cy < height) or cy >= len(grid) or cx >= len(grid[cy]):
                return None
            ch = grid[cy][cx]
            return legend.get(ch)

        for rec in records:
            if rec["kind"] == "door":
                cx, cy = rec["cx"], rec["cy"]
                if not (0 <= cx < width and 0 <= cy < height):
                    self.diag(rel, rec["line"], 1, "E_LEVEL_BOUNDS", "door cell outside map bounds")
                    continue
                lk = cell_kind(cx, cy)
                if lk is None or lk[0] != "floor":
                    self.diag(rel, rec["line"], 1, "E_LEVEL_DOOR", "door cell must be a floor tile")
                if (cx, cy) in door_cells:
                    self.diag(rel, rec["line"], 1, "E_LEVEL_DOOR", f"door cell ({cx},{cy}) already occupied by '{door_cells[(cx, cy)]}'")
                door_cells[(cx, cy)] = rec["id"]
        for rec in records:
            if rec["kind"] not in ("key", "item", "entity", "enemy", "exit"):
                continue
            x, y = rec["x"], rec["y"]
            if not (0 <= x <= width and 0 <= y <= height):
                self.diag(rel, rec["line"], 1, "E_LEVEL_BOUNDS", "record position outside map bounds")
                continue
            cx, cy = int(math.floor(x)), int(math.floor(y))
            if cx >= width or cy >= height:
                self.diag(rel, rec["line"], 1, "E_LEVEL_PLACEMENT", "record position is outside the grid cells")
                continue
            lk = cell_kind(cx, cy)
            if lk is None or lk[0] != "floor":
                self.diag(rel, rec["line"], 1, "E_LEVEL_PLACEMENT", "record must lie in a floor cell")
            elif (cx, cy) in door_cells:
                self.diag(rel, rec["line"], 1, "E_LEVEL_PLACEMENT", "record lies in a door cell")

        self.levels[level_id] = {
            "path": rel,
            "name": name,
            "width": width,
            "height": height,
            "grid": grid,
            "legend": legend,
            "records": records,
        }
        self.stats["levels"] = len(self.levels)

    def parse_record(self, rel: str, lineno: int, text: str) -> dict | None:
        tokens = text.split()
        kinds = {"spawn", "door", "key", "item", "entity", "enemy", "exit", "trigger"}
        if len(tokens) < 2 or tokens[0] not in kinds:
            self.diag(rel, lineno, 1, "E_LEVEL_RECORD", f"unknown record kind '{tokens[0] if tokens else ''}'")
            return None
        kind = tokens[0]
        rid = tokens[1]
        if not is_ident(rid):
            self.diag(rel, lineno, 1, "E_LEVEL_RECORD", f"invalid record id '{rid}'")
            return None
        pos_counts = {"spawn": 3, "door": 2, "key": 2, "item": 2, "entity": 2, "enemy": 2, "exit": 2, "trigger": 4}
        pos_n = pos_counts[kind]
        if len(tokens) < 2 + pos_n:
            self.diag(rel, lineno, 1, "E_LEVEL_RECORD", f"record '{kind}' has too few positional fields")
            return None
        pos_tokens = tokens[2:2 + pos_n]
        attr_tokens = tokens[2 + pos_n:]
        attrs: dict[str, str] = {}
        for tok in attr_tokens:
            if "=" not in tok:
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", f"expected name=value attribute, found '{tok}'")
                continue
            name, value = tok.split("=", 1)
            if not name or not value:
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", f"malformed attribute '{tok}'")
                continue
            if name in attrs:
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", f"duplicate attribute '{name}'")
                continue
            attrs[name] = value
        rec: dict = {"kind": kind, "id": rid, "line": lineno, "attrs": attrs}
        allowed_attrs = {
            "spawn": set(),
            "door": {"texture", "key"},
            "key": {"key", "sprite", "script"},
            "item": {"sprite", "script"},
            "entity": {"sprite", "script", "radius", "solid", "hp"},
            "enemy": {"sprite", "script", "radius", "solid", "hp"},
            "exit": {"script"},
            "trigger": {"script", "once"},
        }[kind]
        for name in attrs:
            if name not in allowed_attrs:
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", f"unknown attribute '{name}' for {kind}")
        if kind == "spawn":
            x, ex = parse_f32(pos_tokens[0])
            y, ey = parse_f32(pos_tokens[1])
            facing = pos_tokens[2]
            if ex or ey:
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "spawn position must be floats")
                return None
            if facing not in ("north", "east", "south", "west"):
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "spawn facing must be north|east|south|west")
            rec["x"], rec["y"] = x, y
            return rec
        if kind == "door":
            if not (STR_INT_RE.match(pos_tokens[0]) and STR_INT_RE.match(pos_tokens[1])):
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "door cell coordinates must be integers")
                return None
            rec["cx"], rec["cy"] = int(pos_tokens[0]), int(pos_tokens[1])
            if "texture" not in attrs:
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "door requires texture attribute")
            elif not is_ident(attrs["texture"]) or attrs["texture"] not in self.textures:
                self.diag(rel, lineno, 1, "E_LEVEL_TEXTURE", f"unknown door texture '{attrs['texture']}'")
            if "key" in attrs and not is_ident(attrs["key"]):
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "door key must be an ident")
            return rec
        if kind in ("key", "item", "entity", "enemy", "exit"):
            x, ex = parse_f32(pos_tokens[0])
            y, ey = parse_f32(pos_tokens[1])
            if ex or ey:
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "record position must be a decimal float")
                return None
            rec["x"], rec["y"] = x, y
        if kind == "trigger":
            if not all(STR_INT_RE.match(t) for t in pos_tokens):
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "trigger fields must be integers")
                return None
            cx, cy, w, h = [int(t) for t in pos_tokens]
            rec["cx"], rec["cy"], rec["w"], rec["h"] = cx, cy, w, h
            if w < 1 or h < 1 or cx < 0 or cy < 0:
                self.diag(rel, lineno, 1, "E_LEVEL_BOUNDS", "trigger width/height must be >= 1 and within bounds")
        if kind in ("key", "item", "entity", "enemy"):
            if "sprite" not in attrs:
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", f"{kind} requires sprite attribute")
            elif not is_ident(attrs["sprite"]) or attrs["sprite"] not in self.sprites:
                self.diag(rel, lineno, 1, "E_LEVEL_SPRITE", f"unknown sprite '{attrs['sprite']}'")
        if kind == "key":
            if "key" not in attrs:
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "key record requires key attribute")
            elif not is_ident(attrs["key"]):
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "key name must be an ident")
        if kind in ("entity", "enemy"):
            if "radius" in attrs:
                val, err = parse_f32(attrs["radius"])
                if err or not (0.1 <= val <= 1.0):
                    self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "radius must be a float in 0.1..=1.0")
            if "solid" in attrs and attrs["solid"] not in ("yes", "no"):
                self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "solid must be yes or no")
            if "hp" in attrs:
                if not DEC_INT_RE.match(attrs["hp"]) or not (1 <= int(attrs["hp"]) <= 9999):
                    self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "hp must be an integer 1..=9999")
        if kind == "trigger" and "once" in attrs and attrs["once"] not in ("yes", "no"):
            self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "once must be yes or no")
        if "script" in attrs and not is_ident(attrs["script"]):
            self.diag(rel, lineno, 1, "E_LEVEL_RECORD", "script handler must be an ident")
        return rec

    def check_trigger_bounds(self) -> None:
        for level_id, level in self.levels.items():
            rel = level["path"]
            width, height = level["width"], level["height"]
            for rec in level["records"]:
                if rec["kind"] != "trigger":
                    continue
                cx, cy, w, h = rec["cx"], rec["cy"], rec["w"], rec["h"]
                if w >= 1 and h >= 1 and cx >= 0 and cy >= 0:
                    if cx + w > width or cy + h > height:
                        self.diag(rel, rec["line"], 1, "E_LEVEL_BOUNDS", "trigger rectangle exceeds map bounds")

    # -- script -------------------------------------------------------------

    def read_script_file(self, rel: str):
        lines = self.read_text(rel, TEXT_LIMITS[".ks"], "E_SCRIPT_HEADER")
        if lines is None:
            return None
        text = (self.root / rel).read_text(encoding="utf-8")
        if text.startswith("\ufeff"):
            text = text[1:]
        first_line = text.split("\n", 1)[0].rstrip("\r")
        expected = "kiln-script 2" if getattr(self, "manifest_version", 1) == 2 else "kiln-script 1"
        if first_line != expected:
            self.diag(rel, 1, 1, "E_SCRIPT_HEADER", f"first line must be exactly '{expected}'")
            return None
        rest = text.split("\n", 1)[1] if "\n" in text else ""
        body_text = "\n" + rest
        try:
            tokens = lex_script(body_text)
        except ScriptError as exc:
            self.diag(rel, exc.line, exc.col, exc.code, exc.msg)
            return None
        try:
            parser = ScriptParser(tokens)
            return parser.parse_program()
        except ScriptError as exc:
            self.diag(rel, exc.line, exc.col, exc.code, exc.msg)
            return None

    def check_script_lints(self, rel: str) -> None:
        """Project lints: literal hosts ids must resolve against the pack."""
        if self.script is None:
            return
        for call_path, ns, fn_name, node, args in self.script.calls:
            rel = call_path
            line, col = node[1], node[2]
            if ns == "audio" and fn_name in ("play", "music") and args and args[0][0] == "str":
                snd = args[0][3]
                if fn_name == "music" and snd == "":
                    continue
                info = self.sounds.get(snd)
                if info is None:
                    self.diag(rel, line, col, "E_CONTENT_SOUND", f"unknown sound id '{snd}'")
                elif fn_name == "play" and info["kind"] != "sfx":
                    self.diag(rel, line, col, "E_CONTENT_SOUND", f"audio.play requires an sfx sound, '{snd}' is {info['kind']}")
                elif fn_name == "music" and info["kind"] != "music":
                    self.diag(rel, line, col, "E_CONTENT_SOUND", f"audio.music requires a music sound, '{snd}' is {info['kind']}")
                self.used_sound_ids.add(snd)
            if ns == "level" and fn_name == "change" and args and args[0][0] == "str":
                lid = args[0][3]
                if lid not in self.manifest.get("levels", {}):
                    self.diag(rel, line, col, "E_CONTENT_LEVEL", f"level.change target '{lid}' is not in [levels]")
                self.used_level_ids.add(lid)
            if ns == "entity" and fn_name == "find" and args and args[0][0] == "str":
                eid = args[0][3]
                if eid not in self.all_entity_ids:
                    self.diag(rel, line, col, "E_CONTENT_ENTITY", f"entity.find id '{eid}' is not a level record")
                self.used_entity_ids.add(eid)
            if ns == "hud" and fn_name == "screen" and args and args[0][0] == "str":
                allowed_screens = self.ui_screens if getattr(self, "manifest_version", 1) == 2 else HUD_SCREENS
                if args[0][3] not in allowed_screens:
                    self.diag(rel, line, col, "E_CONTENT_HUD", f"unknown HUD screen '{args[0][3]}'")
            if ns == "hud" and fn_name == "flash" and args and args[0][0] == "int":
                if not (1 <= args[0][3] <= 60):
                    self.diag(rel, line, col, "E_CONTENT_HUD", "hud.flash ticks must be in 1..=60")
            if ns == "hud" and fn_name == "message" and len(args) == 2:
                if args[0][0] == "str" and not (1 <= len(args[0][3]) <= 64):
                    self.diag(rel, line, col, "E_CONTENT_HUD", "hud.message text must be 1..=64 bytes")
                if args[1][0] == "int" and not (1 <= args[1][3] <= 600):
                    self.diag(rel, line, col, "E_CONTENT_HUD", "hud.message ticks must be in 1..=600")
            if ns == "hud" and fn_name == "prompt" and args and args[0][0] == "str":
                if len(args[0][3]) > 64:
                    self.diag(rel, line, col, "E_CONTENT_HUD", "hud.prompt text must be <= 64 bytes")

    # -- cross-file checks and orchestration --------------------------------

    def check_cross_file(self) -> None:
        for level_id, level in self.levels.items():
            rel = level["path"]
            for rec in level["records"]:
                handler = rec["attrs"].get("script") if isinstance(rec.get("attrs"), dict) else None
                if handler is None:
                    continue
                if self.script is None:
                    continue
                fn = self.script.functions.get(handler)
                if fn is None:
                    self.diag(rel, rec["line"], 1, "E_SCRIPT_HANDLE_MISSING", f"record script handler '{handler}' is not defined")
                else:
                    params = [p[1] for p in fn["params"]]
                    if params != ["string"] or fn["ret"] != "void":
                        self.diag(rel, rec["line"], 1, "E_SCRIPT_HANDLE_SIG", f"handler '{handler}' must be fn(string) -> void")

    def level_stats(self, level_id: str) -> dict:
        lv = self.levels.get(level_id)
        if lv is None:
            return {}
        recs = lv["records"]
        kinds: dict[str, int] = {}
        sprites: dict[str, int] = {}
        keys: set[str] = set()
        door_keys: set[str] = set()
        door_tex: dict[str, int] = {}
        for rec in recs:
            k = rec["kind"]
            kinds[k] = kinds.get(k, 0) + 1
            attrs = rec.get("attrs", {})
            if k in ("enemy", "entity", "item", "key") and "sprite" in attrs:
                sprites[attrs["sprite"]] = sprites.get(attrs["sprite"], 0) + 1
            if k == "key" and "key" in attrs:
                keys.add(attrs["key"])
            if k == "door":
                if "key" in attrs:
                    door_keys.add(attrs["key"])
                tex = attrs.get("texture", "")
                door_tex[tex] = door_tex.get(tex, 0) + 1
        floor = sum(1 for row in lv["grid"] for ch in row if lv["legend"].get(ch, ("",))[0] == "floor")
        return {"w": lv["width"], "h": lv["height"], "floor": floor, "records": len(recs), "kinds": kinds,
                "sprites": sprites, "keys": keys, "door_keys": door_keys, "door_tex": door_tex}

    def check_counts(self) -> None:
        """Project count assertions for the Redoubt Phase 2 Chapter 2 content."""
        rel = "game.kiln"
        c2 = ("sluice", "foundry", "barracks", "reliquary")
        for lid in ("landing", "vault") + c2:
            if lid not in self.levels:
                self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"missing required level '{lid}'")
        if len(self.levels) < 6:
            self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"expected 6 levels, found {len(self.levels)}")
        if len(self.scripts_list) < 5:
            self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"expected multi-file [scripts] with >=5 units, found {len(self.scripts_list)}")
        if self.script is not None:
            for name in ("ammo_rivet", "ammo_shell", "ammo_cell", "ammo_charge"):
                if name not in self.script.globals:
                    self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"missing script-owned ammo pool global '{name}'")
            called = {(ns, fn) for _p, ns, fn, _n, _a in self.script.calls}
            for need in (("entity", "set_int"), ("entity", "get_int"), ("entity", "spawn")):
                if need not in called:
                    self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"scripts do not use v2 host call {need[0]}.{need[1]}")
        if any(s.get("kind") == "sfx" for s in self.sounds.values()):
            sfx = sum(1 for s in self.sounds.values() if s["kind"] == "sfx")
            music = sum(1 for s in self.sounds.values() if s["kind"] == "music")
            if sfx < 51 or music < 3:
                self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"sound bank needs >=51 sfx and >=3 music, found {sfx}/{music}")
        specs = {
            "sluice": dict(min_wh=(64, 44), alt_wh=(48, 48), floor=1900, records=64, enemies=10, items=8, triggers=3,
                           sprites={"emplacement": 4, "sentinel": 3, "hound": 3, "mechanism_valve": 3, "mechanism_vent": 2,
                                    "item_weapon_arclance": 1, "item_ammo_cell": 1},
                           keys={"cobalt"}, door_keys={"cobalt"}, door_tex={"door_key_cobalt": 1, "door_secret": 1}),
            "foundry": dict(min_wh=(64, 48), floor=2000, records=74, enemies=12, items=10, triggers=3,
                            sprites={"striker": 5, "hound": 4, "sentinel": 3, "mechanism_keg": 5, "mechanism_vent": 2,
                                     "item_weapon_flenser": 1},
                            door_tex={}),
            "barracks": dict(min_wh=(64, 64), floor=2600, records=96, enemies=18, items=14, triggers=6,
                             sprites={"striker": 6, "sentinel": 6, "hound": 4, "emplacement": 2, "mechanism_pylon": 1,
                                      "mechanism_plate": 1, "item_weapon_hailcaster": 1, "item_ammo_charge": 1},
                             keys={"ivory"}, door_keys={"ivory"}, door_tex={"door_beacon_shutter": 4, "door_secret": 1}),
            "reliquary": dict(min_wh=(48, 48), floor=1500, records=64, enemies=8, items=14, triggers=4,
                              sprites={"emplacement": 2, "sentinel": 3, "hound": 3, "mechanism_switch": 2},
                              keys={"amber", "verdigris", "crimson", "cobalt", "ivory"},
                              door_keys={"amber", "verdigris", "crimson", "cobalt", "ivory"},
                              door_tex={"door_key_amber": 1, "door_key_verdigris": 1, "door_key_crimson": 1,
                                        "door_key_cobalt": 1, "door_key_ivory": 1, "door_secret": 2}),
        }
        summary = []
        for lid in c2:
            st = self.level_stats(lid)
            if not st:
                continue
            sp = specs[lid]
            min_w, min_h = sp["min_wh"]
            ok_wh = (st["w"] >= min_w and st["h"] >= min_h) or (("alt_wh" in sp) and st["w"] >= sp["alt_wh"][0] and st["h"] >= sp["alt_wh"][1])
            if not ok_wh:
                self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"{lid}: grid {st['w']}x{st['h']} below minimum {min_w}x{min_h}")
            for field, key in (("floor", "floor"), ("records", "records")):
                if st[key] < sp[field]:
                    self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"{lid}: {field} {st[key]} below minimum {sp[field]}")
            en = st["kinds"].get("enemy", 0)
            if en < sp["enemies"]:
                self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"{lid}: enemies {en} below minimum {sp['enemies']}")
            it = st["kinds"].get("item", 0)
            if it < sp["items"]:
                self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"{lid}: items {it} below minimum {sp['items']}")
            tr = st["kinds"].get("trigger", 0)
            if tr < sp["triggers"]:
                self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"{lid}: triggers {tr} below minimum {sp['triggers']}")
            for sprite, need in sp["sprites"].items():
                have = st["sprites"].get(sprite, 0)
                if have < need:
                    self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"{lid}: sprite '{sprite}' count {have} below minimum {need}")
            for key in sp.get("keys", set()):
                if key not in st["keys"]:
                    self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"{lid}: missing key record '{key}'")
            for key in sp.get("door_keys", set()):
                if key not in st["door_keys"]:
                    self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"{lid}: missing keyed door for '{key}'")
            for tex, need in sp.get("door_tex", {}).items():
                have = st["door_tex"].get(tex, 0)
                if have < need:
                    self.diag(rel, 1, 1, "E_CONTENT_COUNT", f"{lid}: door texture '{tex}' count {have} below minimum {need}")
            summary.append(f"{lid}:{st['w']}x{st['h']}/{st['floor']}f/{st['records']}r/{en}e/{it}i/{tr}t")
        if not any(d.code == "E_CONTENT_COUNT" for d in self.diags):
            self.stats["count_assertions"] = summary

    def run(self) -> int:
        self.manifest_version = 1
        self.check_manifest()
        if "palette" in self.manifest:
            self.check_palette(self.manifest["palette"])
        if getattr(self, "manifest_version", 1) == 2:
            for fid, path in self.fonts.items():
                pass
        elif "font" in self.manifest:
            self.check_font(self.manifest["font"])
        if "sound_bank" in self.manifest:
            self.check_sound_bank(self.manifest["sound_bank"])
        for tid, path in self.textures.items():
            self.check_ktex(path, tid, "texture")
            self.stats["textures"] += 1
        for sid, path in self.sprites.items():
            self.check_ktex(path, sid, "sprite")
            self.stats["sprites"] += 1
        if self.scripts_list:
            all_decls = []
            paths = []
            for rel in self.scripts_list:
                decls = self.read_script_file(rel)
                if decls is not None:
                    all_decls.extend(decls)
                    paths.extend([rel] * len(decls))
            if all_decls:
                sem = ScriptSemantics(self.scripts_list[0], self.diags, v2=(getattr(self, "manifest_version", 1) == 2))
                sem.check_program(all_decls, paths)
                self.script = sem
                self.script_decls = all_decls
                self.stats["script_functions"] = len(sem.functions)
                self.stats["script_globals"] = len(sem.globals)
        elif "entry_script" in self.manifest:
            decls = self.read_script_file(self.manifest["entry_script"])
            if decls is not None:
                sem = ScriptSemantics(self.manifest["entry_script"], self.diags, v2=False)
                sem.check_program(decls)
                self.script = sem
                self.script_decls = decls
                self.stats["script_functions"] = len(sem.functions)
                self.stats["script_globals"] = len(sem.globals)
        for level_id, info in list(self.levels.items()):
            self.check_level(level_id, info["path"])
        self.check_trigger_bounds()
        self.check_cross_file()
        if self.script is not None:
            self.check_script_lints(self.scripts_list[0] if self.scripts_list else self.manifest.get("entry_script", "scripts"))
        self.check_counts()
        errors = len(self.diags)
        self.diags.sort(key=lambda d: d.key())
        for diag in self.diags:
            print(diag.format(), file=sys.stderr)
        if errors:
            print(f"check FAILED: {errors} error(s) in {self.root}")
            return 1
        rec_summary = ", ".join(f"{k}={v}" for k, v in sorted(self.stats["records"].items()))
        print(
            "check OK: "
            f"{self.stats['levels']} levels ({rec_summary}); "
            f"{self.stats['textures']} textures; {self.stats['sprites']} sprites; "
            f"{self.stats['sounds']} sounds; "
            f"{self.stats['script_functions']} script functions; "
            f"{self.stats['script_globals']} globals; 0 errors"
        )
        if self.stats.get("count_assertions"):
            print("count assertions OK: " + "; ".join(self.stats["count_assertions"]))
        return 0


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parent
    if len(argv) == 3 and argv[1] == "--root":
        root = Path(argv[2]).resolve()
    elif len(argv) != 1:
        print(f"usage: {argv[0]} [--root DIR]", file=sys.stderr)
        return 2
    return PackChecker(root).run()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
