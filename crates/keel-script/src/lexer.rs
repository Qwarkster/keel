//! Lexer for the Keel script language.

use crate::{Loc, ScriptError, ScriptVersion};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kw {
    Global,
    Fn,
    Let,
    If,
    Else,
    While,
    Break,
    Continue,
    Return,
    True,
    False,
    Int,
    Float,
    Bool,
    String,
    Void,
}

#[derive(Clone, Debug, PartialEq)]
pub enum Token {
    Ident(String),
    Int(i32),
    Float(f32),
    Str(String),
    Kw(Kw),
    LParen,
    RParen,
    LBrace,
    RBrace,
    Comma,
    Semi,
    Colon,
    Dot,
    Arrow,
    Plus,
    Minus,
    Star,
    Slash,
    Percent,
    Bang,
    Eq,
    EqEq,
    Ne,
    Lt,
    Le,
    Gt,
    Ge,
    AndAnd,
    OrOr,
    Eof,
}

#[derive(Clone, Debug)]
pub struct TokenSpan {
    pub token: Token,
    pub loc: Loc,
}

pub fn keyword(word: &str) -> Option<Kw> {
    Some(match word {
        "global" => Kw::Global,
        "fn" => Kw::Fn,
        "let" => Kw::Let,
        "if" => Kw::If,
        "else" => Kw::Else,
        "while" => Kw::While,
        "break" => Kw::Break,
        "continue" => Kw::Continue,
        "return" => Kw::Return,
        "true" => Kw::True,
        "false" => Kw::False,
        "int" => Kw::Int,
        "float" => Kw::Float,
        "bool" => Kw::Bool,
        "string" => Kw::String,
        "void" => Kw::Void,
        _ => return None,
    })
}

fn is_ident_start(c: char) -> bool {
    c.is_ascii_alphabetic() || c == '_'
}

fn is_ident_char(c: char) -> bool {
    c.is_ascii_alphanumeric() || c == '_'
}

pub fn header_line(version: ScriptVersion) -> &'static str {
    match version {
        ScriptVersion::V1 => "kiln-script 1",
        ScriptVersion::V2 => "kiln-script 2",
    }
}

pub fn check_header_for(
    path: &str,
    source: &str,
    version: ScriptVersion,
) -> Result<usize, ScriptError> {
    // Returns the byte offset just past the header line (including its LF).
    let bytes = source.as_bytes();
    let (line_end, after) = match bytes.iter().position(|&b| b == b'\n') {
        Some(idx) => {
            let mut end = idx;
            if end > 0 && bytes[end - 1] == b'\r' {
                end -= 1;
            }
            (end, idx + 1)
        }
        None => {
            let mut end = bytes.len();
            if end > 0 && bytes[end - 1] == b'\r' {
                end -= 1;
            }
            (end, bytes.len())
        }
    };
    let want = header_line(version);
    if &source[..line_end] != want {
        return Err(ScriptError::new(
            path,
            1,
            1,
            "E_SCRIPT_HEADER",
            format!("expected header line `{want}`"),
        ));
    }
    Ok(after)
}

pub fn check_header(path: &str, source: &str) -> Result<usize, ScriptError> {
    check_header_for(path, source, ScriptVersion::V1)
}

pub fn lex_for(
    path: &str,
    source: &str,
    version: ScriptVersion,
) -> Result<Vec<TokenSpan>, ScriptError> {
    let start = check_header_for(path, source, version)?;
    if !source.ends_with('\n') {
        return Err(ScriptError::new(
            path,
            1,
            source.chars().count().max(1) as u32,
            "E_SCRIPT_SYNTAX",
            "script must end with a newline",
        ));
    }
    let mut tokens = Vec::new();
    let mut chars = source[start..].char_indices().peekable();
    // Positions after the validated header line start on line 2.
    let mut line: u32 = 2;
    let mut col: u32 = 1;

    while let Some((_, c)) = chars.next() {
        let loc = Loc::new(line, col);
        if c == '\r' {
            // CR before LF (or standalone) is whitespace/ignored.
            if let Some((_, '\n')) = chars.peek() {
                // consume LF via normal newline handler next iteration
            }
            col += 1;
            continue;
        }
        if c == '\n' {
            line += 1;
            col = 1;
            continue;
        }
        if c == ' ' || c == '\t' {
            col += 1;
            continue;
        }
        if c == '/' {
            if let Some((_, '/')) = chars.peek() {
                // line comment to end of line
                while let Some((_, ch)) = chars.peek() {
                    if *ch == '\n' {
                        break;
                    }
                    chars.next();
                }
                continue;
            }
        }
        let (tok, new_col) = match c {
            '"' => {
                let mut out = String::new();
                let mut closed = false;
                let mut ccol = col + 1;
                while let Some((_, ch)) = chars.next() {
                    if ch == '"' {
                        closed = true;
                        ccol += 1;
                        break;
                    }
                    if ch == '\n' || ch == '\r' {
                        return Err(ScriptError::new(
                            path,
                            line,
                            ccol,
                            "E_SCRIPT_LEX",
                            "raw newline in string literal",
                        ));
                    }
                    if !(0x20..=0x7E).contains(&(ch as u32)) {
                        return Err(ScriptError::new(
                            path,
                            line,
                            ccol,
                            "E_SCRIPT_LEX",
                            "invalid character in string literal",
                        ));
                    }
                    if ch == '\\' {
                        let Some((_, esc)) = chars.next() else {
                            return Err(ScriptError::new(
                                path,
                                line,
                                col,
                                "E_SCRIPT_LEX",
                                "unterminated string literal",
                            ));
                        };
                        ccol += 2;
                        match esc {
                            '"' => out.push('"'),
                            '\\' => out.push('\\'),
                            'n' => out.push('\n'),
                            't' => out.push('\t'),
                            _ => {
                                return Err(ScriptError::new(
                                    path,
                                    line,
                                    ccol - 1,
                                    "E_SCRIPT_LEX",
                                    "unknown escape sequence in string literal",
                                ))
                            }
                        }
                    } else {
                        out.push(ch);
                        ccol += 1;
                    }
                    if out.len() > 256 {
                        return Err(ScriptError::new(
                            path,
                            line,
                            col,
                            "E_SCRIPT_LEX",
                            "string literal exceeds 256 bytes",
                        ));
                    }
                }
                if !closed {
                    return Err(ScriptError::new(
                        path,
                        line,
                        col,
                        "E_SCRIPT_LEX",
                        "unterminated string literal",
                    ));
                }
                (Token::Str(out), ccol)
            }
            '0'..='9' => {
                // Gather the numeric token text.
                let mut text = String::new();
                text.push(c);
                let mut cur_col = col + 1;
                let mut is_float = false;
                let mut has_dot = false;
                if c == '0' {
                    if let Some((_, 'x')) = chars.peek() {
                        chars.next();
                        text.push('x');
                        cur_col += 1;
                        let mut digits = 0usize;
                        while let Some((_, ch)) = chars.peek() {
                            if ch.is_ascii_hexdigit() {
                                text.push(*ch);
                                chars.next();
                                cur_col += 1;
                                digits += 1;
                            } else {
                                break;
                            }
                        }
                        if digits == 0 {
                            return Err(ScriptError::new(
                                path,
                                line,
                                loc.col,
                                "E_SCRIPT_LEX",
                                "hex literal has no digits",
                            ));
                        }
                        if let Some((_, ch)) = chars.peek() {
                            if is_ident_char(*ch) {
                                return Err(ScriptError::new(
                                    path,
                                    line,
                                    cur_col,
                                    "E_SCRIPT_LEX",
                                    "integer literal followed by identifier character",
                                ));
                            }
                        }
                        let value = u64::from_str_radix(&text[2..], 16).map_err(|_| {
                            ScriptError::new(
                                path,
                                line,
                                loc.col,
                                "E_SCRIPT_LEX",
                                "hex integer literal out of range",
                            )
                        })?;
                        if value > i32::MAX as u64 {
                            return Err(ScriptError::new(
                                path,
                                line,
                                loc.col,
                                "E_SCRIPT_LEX",
                                "integer literal out of range",
                            ));
                        }
                        tokens.push(TokenSpan {
                            token: Token::Int(value as i32),
                            loc,
                        });
                        col = cur_col;
                        continue;
                    }
                }
                while let Some((_, ch)) = chars.peek() {
                    if ch.is_ascii_digit() {
                        text.push(*ch);
                        chars.next();
                        cur_col += 1;
                    } else {
                        break;
                    }
                }
                if let Some((_, '.')) = chars.peek() {
                    chars.next();
                    text.push('.');
                    cur_col += 1;
                    has_dot = true;
                    is_float = true;
                    let mut frac_digits = 0usize;
                    while let Some((_, ch)) = chars.peek() {
                        if ch.is_ascii_digit() {
                            text.push(*ch);
                            chars.next();
                            cur_col += 1;
                            frac_digits += 1;
                        } else {
                            break;
                        }
                    }
                    if frac_digits == 0 {
                        return Err(ScriptError::new(
                            path,
                            line,
                            loc.col,
                            "E_SCRIPT_LEX",
                            "float literal has no fractional digits",
                        ));
                    }
                    if let Some((_, ch)) = chars.peek() {
                        if *ch == 'e' || *ch == 'E' {
                            let mut exp = String::new();
                            exp.push(*ch);
                            chars.next();
                            cur_col += 1;
                            if let Some((_, sign)) = chars.peek() {
                                if *sign == '+' || *sign == '-' {
                                    exp.push(*sign);
                                    chars.next();
                                    cur_col += 1;
                                }
                            }
                            let mut exp_digits = 0usize;
                            while let Some((_, d)) = chars.peek() {
                                if d.is_ascii_digit() {
                                    exp.push(*d);
                                    chars.next();
                                    cur_col += 1;
                                    exp_digits += 1;
                                } else {
                                    break;
                                }
                            }
                            if exp_digits == 0 {
                                return Err(ScriptError::new(
                                    path,
                                    line,
                                    loc.col,
                                    "E_SCRIPT_LEX",
                                    "float exponent has no digits",
                                ));
                            }
                            text.push_str(&exp);
                        }
                    }
                } else if let Some((_, ch)) = chars.peek() {
                    if is_ident_char(*ch) {
                        return Err(ScriptError::new(
                            path,
                            line,
                            cur_col,
                            "E_SCRIPT_LEX",
                            "integer literal followed by identifier character",
                        ));
                    }
                }
                if is_float || has_dot {
                    if let Some((_, ch)) = chars.peek() {
                        if is_ident_char(*ch) {
                            return Err(ScriptError::new(
                                path,
                                line,
                                cur_col,
                                "E_SCRIPT_LEX",
                                "float literal followed by identifier character",
                            ));
                        }
                    }
                    let value: f32 = text.parse().map_err(|_| {
                        ScriptError::new(
                            path,
                            line,
                            loc.col,
                            "E_SCRIPT_LEX",
                            "invalid float literal",
                        )
                    })?;
                    if !value.is_finite() {
                        return Err(ScriptError::new(
                            path,
                            line,
                            loc.col,
                            "E_SCRIPT_LEX",
                            "float literal is not finite",
                        ));
                    }
                    (Token::Float(value), cur_col)
                } else {
                    let value: u64 = text.parse().map_err(|_| {
                        ScriptError::new(
                            path,
                            line,
                            loc.col,
                            "E_SCRIPT_LEX",
                            "invalid integer literal",
                        )
                    })?;
                    if value > i32::MAX as u64 {
                        return Err(ScriptError::new(
                            path,
                            line,
                            loc.col,
                            "E_SCRIPT_LEX",
                            "integer literal out of range",
                        ));
                    }
                    (Token::Int(value as i32), cur_col)
                }
            }
            c if is_ident_start(c) => {
                let mut text = String::new();
                text.push(c);
                let mut cur_col = col + 1;
                while let Some((_, ch)) = chars.peek() {
                    if is_ident_char(*ch) {
                        text.push(*ch);
                        chars.next();
                        cur_col += 1;
                    } else {
                        break;
                    }
                }
                if text.len() > 32 {
                    return Err(ScriptError::new(
                        path,
                        line,
                        loc.col,
                        "E_SCRIPT_LEX",
                        "identifier exceeds 32 bytes",
                    ));
                }
                let tok = match keyword(&text) {
                    Some(kw) => Token::Kw(kw),
                    None => Token::Ident(text),
                };
                (tok, cur_col)
            }
            '(' => (Token::LParen, col + 1),
            ')' => (Token::RParen, col + 1),
            '{' => (Token::LBrace, col + 1),
            '}' => (Token::RBrace, col + 1),
            ',' => (Token::Comma, col + 1),
            ';' => (Token::Semi, col + 1),
            ':' => (Token::Colon, col + 1),
            '.' => (Token::Dot, col + 1),
            '+' => (Token::Plus, col + 1),
            '-' => {
                if let Some((_, '>')) = chars.peek() {
                    chars.next();
                    (Token::Arrow, col + 2)
                } else {
                    (Token::Minus, col + 1)
                }
            }
            '*' => (Token::Star, col + 1),
            '/' => (Token::Slash, col + 1),
            '%' => (Token::Percent, col + 1),
            '!' => {
                if let Some((_, '=')) = chars.peek() {
                    chars.next();
                    (Token::Ne, col + 2)
                } else {
                    (Token::Bang, col + 1)
                }
            }
            '=' => {
                if let Some((_, '=')) = chars.peek() {
                    chars.next();
                    (Token::EqEq, col + 2)
                } else {
                    (Token::Eq, col + 1)
                }
            }
            '<' => {
                if let Some((_, '=')) = chars.peek() {
                    chars.next();
                    (Token::Le, col + 2)
                } else {
                    (Token::Lt, col + 1)
                }
            }
            '>' => {
                if let Some((_, '=')) = chars.peek() {
                    chars.next();
                    (Token::Ge, col + 2)
                } else {
                    (Token::Gt, col + 1)
                }
            }
            '&' => {
                if let Some((_, '&')) = chars.peek() {
                    chars.next();
                    (Token::AndAnd, col + 2)
                } else {
                    return Err(ScriptError::new(
                        path,
                        line,
                        loc.col,
                        "E_SCRIPT_LEX",
                        "unexpected character `&`",
                    ));
                }
            }
            '|' => {
                if let Some((_, '|')) = chars.peek() {
                    chars.next();
                    (Token::OrOr, col + 2)
                } else {
                    return Err(ScriptError::new(
                        path,
                        line,
                        loc.col,
                        "E_SCRIPT_LEX",
                        "unexpected character `|`",
                    ));
                }
            }
            other => {
                return Err(ScriptError::new(
                    path,
                    line,
                    loc.col,
                    "E_SCRIPT_LEX",
                    format!("unexpected character `{other}`"),
                ));
            }
        };
        tokens.push(TokenSpan { token: tok, loc });
        col = new_col;
    }
    tokens.push(TokenSpan {
        token: Token::Eof,
        loc: Loc::new(line, col),
    });
    Ok(tokens)
}

pub fn lex(path: &str, source: &str) -> Result<Vec<TokenSpan>, ScriptError> {
    lex_for(path, source, ScriptVersion::V1)
}
