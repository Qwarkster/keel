//! Recursive-descent parser for the Keel script language.

use crate::ast::*;
use crate::lexer::{Kw, Token, TokenSpan};
use crate::{Loc, ScriptError, Type};

pub struct Parser<'a> {
    path: &'a str,
    tokens: Vec<TokenSpan>,
    pos: usize,
}

impl<'a> Parser<'a> {
    pub fn new(path: &'a str, tokens: Vec<TokenSpan>) -> Self {
        Self {
            path,
            tokens,
            pos: 0,
        }
    }

    fn peek(&self) -> &Token {
        &self.tokens[self.pos.min(self.tokens.len() - 1)].token
    }

    fn peek_span(&self) -> &TokenSpan {
        &self.tokens[self.pos.min(self.tokens.len() - 1)]
    }

    fn loc(&self) -> Loc {
        self.peek_span().loc
    }

    fn advance(&mut self) -> Token {
        let tok = self.peek().clone();
        if self.pos < self.tokens.len() - 1 {
            self.pos += 1;
        }
        tok
    }

    fn err(&self, loc: Loc, msg: impl Into<String>) -> ScriptError {
        ScriptError::new(self.path, loc.line, loc.col, "E_SCRIPT_SYNTAX", msg)
    }

    fn expect(&mut self, want: &Token, what: &str) -> Result<Loc, ScriptError> {
        if self.peek() == want {
            let loc = self.loc();
            self.advance();
            Ok(loc)
        } else {
            Err(self.err(self.loc(), format!("expected {what}")))
        }
    }

    fn expect_ident(&mut self) -> Result<(String, Loc), ScriptError> {
        let loc = self.loc();
        match self.peek().clone() {
            Token::Ident(name) => {
                self.advance();
                Ok((name, loc))
            }
            _ => Err(self.err(loc, "expected identifier")),
        }
    }

    fn parse_type(&mut self, allow_void: bool) -> Result<Type, ScriptError> {
        let loc = self.loc();
        let ty = match self.peek() {
            Token::Kw(Kw::Int) => Type::Int,
            Token::Kw(Kw::Float) => Type::Float,
            Token::Kw(Kw::Bool) => Type::Bool,
            Token::Kw(Kw::String) => Type::String,
            Token::Kw(Kw::Void) if allow_void => Type::Void,
            _ => return Err(self.err(loc, "expected type")),
        };
        self.advance();
        Ok(ty)
    }

    pub fn parse_program(&mut self) -> Result<Program, ScriptError> {
        let mut decls = Vec::new();
        while !matches!(self.peek(), Token::Eof) {
            match self.peek() {
                Token::Kw(Kw::Global) => decls.push(TopDecl::Global(self.parse_global()?)),
                Token::Kw(Kw::Fn) => decls.push(TopDecl::Fn(self.parse_fn()?)),
                _ => return Err(self.err(self.loc(), "expected `global` or `fn`")),
            }
        }
        Ok(Program { decls })
    }

    fn parse_global(&mut self) -> Result<GlobalDecl, ScriptError> {
        let loc = self.loc();
        self.advance(); // global
        let (name, name_loc) = self.expect_ident()?;
        self.expect(&Token::Colon, "`:`")?;
        let ty = self.parse_type(false)?;
        if !ty.is_scalar() {
            return Err(self.err(name_loc, "invalid global type"));
        }
        self.expect(&Token::Eq, "`=`")?;
        let expr = self.parse_expr()?;
        self.expect(&Token::Semi, "`;`")?;
        Ok(GlobalDecl {
            name,
            name_loc,
            ty,
            expr,
            loc,
        })
    }

    fn parse_fn(&mut self) -> Result<FnDecl, ScriptError> {
        let loc = self.loc();
        self.advance(); // fn
        let (name, name_loc) = self.expect_ident()?;
        self.expect(&Token::LParen, "`(`")?;
        let mut params = Vec::new();
        if !matches!(self.peek(), Token::RParen) {
            loop {
                let (pname, ploc) = self.expect_ident()?;
                self.expect(&Token::Colon, "`:`")?;
                let pty = self.parse_type(false)?;
                params.push(Param {
                    name: pname,
                    ty: pty,
                    loc: ploc,
                });
                if matches!(self.peek(), Token::Comma) {
                    self.advance();
                    continue;
                }
                break;
            }
        }
        self.expect(&Token::RParen, "`)`")?;
        let ret = if matches!(self.peek(), Token::Arrow) {
            self.advance();
            self.parse_type(true)?
        } else {
            Type::Void
        };
        let body = self.parse_block()?;
        Ok(FnDecl {
            name,
            name_loc,
            params,
            ret,
            body,
            loc,
        })
    }

    fn parse_block(&mut self) -> Result<Block, ScriptError> {
        let loc = self.expect(&Token::LBrace, "`{`")?;
        let mut stmts = Vec::new();
        while !matches!(self.peek(), Token::RBrace) {
            if matches!(self.peek(), Token::Eof) {
                return Err(self.err(self.loc(), "unterminated block, expected `}`"));
            }
            stmts.push(self.parse_stmt()?);
        }
        self.expect(&Token::RBrace, "`}`")?;
        Ok(Block { stmts, loc })
    }

    fn parse_stmt(&mut self) -> Result<Stmt, ScriptError> {
        let loc = self.loc();
        match self.peek().clone() {
            Token::Kw(Kw::Let) => {
                self.advance();
                let (name, _) = self.expect_ident()?;
                self.expect(&Token::Colon, "`:`")?;
                let ty = self.parse_type(false)?;
                self.expect(&Token::Eq, "`=`")?;
                let expr = self.parse_expr()?;
                self.expect(&Token::Semi, "`;`")?;
                Ok(Stmt::Let {
                    name,
                    ty,
                    expr,
                    loc,
                })
            }
            Token::Kw(Kw::If) => self.parse_if(),
            Token::Kw(Kw::While) => {
                self.advance();
                let cond = self.parse_expr()?;
                let body = self.parse_block()?;
                Ok(Stmt::While { cond, body, loc })
            }
            Token::Kw(Kw::Break) => {
                self.advance();
                self.expect(&Token::Semi, "`;`")?;
                Ok(Stmt::Break(loc))
            }
            Token::Kw(Kw::Continue) => {
                self.advance();
                self.expect(&Token::Semi, "`;`")?;
                Ok(Stmt::Continue(loc))
            }
            Token::Kw(Kw::Return) => {
                self.advance();
                if matches!(self.peek(), Token::Semi) {
                    self.advance();
                    Ok(Stmt::Return(None, loc))
                } else {
                    let expr = self.parse_expr()?;
                    self.expect(&Token::Semi, "`;`")?;
                    Ok(Stmt::Return(Some(expr), loc))
                }
            }
            Token::Ident(name) => {
                // Assignment `name = expr;` or call statement.
                let next = self
                    .tokens
                    .get(self.pos + 1)
                    .map(|s| s.token.clone())
                    .unwrap_or(Token::Eof);
                if matches!(next, Token::Eq) {
                    self.advance(); // ident
                    self.advance(); // =
                    let expr = self.parse_expr()?;
                    self.expect(&Token::Semi, "`;`")?;
                    return Ok(Stmt::Assign { name, expr, loc });
                }
                let call = self.parse_call_expr_from_ident(name, loc)?;
                self.expect(&Token::Semi, "`;`")?;
                Ok(Stmt::CallStmt { call, loc })
            }
            _ => Err(self.err(loc, "expected statement")),
        }
    }

    fn parse_if(&mut self) -> Result<Stmt, ScriptError> {
        let loc = self.loc();
        self.advance(); // if
        let cond = self.parse_expr()?;
        let then_block = self.parse_block()?;
        let else_branch = if matches!(self.peek(), Token::Kw(Kw::Else)) {
            self.advance();
            if matches!(self.peek(), Token::Kw(Kw::If)) {
                Some(ElseBranch::If(Box::new(self.parse_if()?)))
            } else {
                Some(ElseBranch::Block(self.parse_block()?))
            }
        } else {
            None
        };
        Ok(Stmt::If {
            cond,
            then_block,
            else_branch,
            loc,
        })
    }

    fn parse_call_expr_from_ident(&mut self, name: String, loc: Loc) -> Result<Expr, ScriptError> {
        // current token is Ident(name)
        self.advance();
        if matches!(self.peek(), Token::Dot) {
            self.advance();
            let (func, _) = self.expect_ident()?;
            self.expect(&Token::LParen, "`(`")?;
            let args = self.parse_args()?;
            return Ok(Expr::Call {
                ns: Some(name),
                name: func,
                args,
                loc,
            });
        }
        if matches!(self.peek(), Token::LParen) {
            self.advance();
            let args = self.parse_args()?;
            return Ok(Expr::Call {
                ns: None,
                name,
                args,
                loc,
            });
        }
        Err(self.err(loc, "expected call or assignment"))
    }

    fn parse_args(&mut self) -> Result<Vec<Expr>, ScriptError> {
        let mut args = Vec::new();
        if !matches!(self.peek(), Token::RParen) {
            loop {
                args.push(self.parse_expr()?);
                if matches!(self.peek(), Token::Comma) {
                    self.advance();
                    continue;
                }
                break;
            }
        }
        self.expect(&Token::RParen, "`)`")?;
        Ok(args)
    }

    fn parse_expr(&mut self) -> Result<Expr, ScriptError> {
        self.parse_or()
    }

    fn parse_or(&mut self) -> Result<Expr, ScriptError> {
        let mut lhs = self.parse_and()?;
        while matches!(self.peek(), Token::OrOr) {
            let loc = self.loc();
            self.advance();
            let rhs = self.parse_and()?;
            lhs = Expr::Binary(BinOp::Or, Box::new(lhs), Box::new(rhs), loc);
        }
        Ok(lhs)
    }

    fn parse_and(&mut self) -> Result<Expr, ScriptError> {
        let mut lhs = self.parse_equality()?;
        while matches!(self.peek(), Token::AndAnd) {
            let loc = self.loc();
            self.advance();
            let rhs = self.parse_equality()?;
            lhs = Expr::Binary(BinOp::And, Box::new(lhs), Box::new(rhs), loc);
        }
        Ok(lhs)
    }

    fn parse_equality(&mut self) -> Result<Expr, ScriptError> {
        let mut lhs = self.parse_comparison()?;
        loop {
            let op = match self.peek() {
                Token::EqEq => BinOp::Eq,
                Token::Ne => BinOp::Ne,
                _ => break,
            };
            let loc = self.loc();
            self.advance();
            let rhs = self.parse_comparison()?;
            lhs = Expr::Binary(op, Box::new(lhs), Box::new(rhs), loc);
        }
        Ok(lhs)
    }

    fn parse_comparison(&mut self) -> Result<Expr, ScriptError> {
        let mut lhs = self.parse_additive()?;
        loop {
            let op = match self.peek() {
                Token::Lt => BinOp::Lt,
                Token::Le => BinOp::Le,
                Token::Gt => BinOp::Gt,
                Token::Ge => BinOp::Ge,
                _ => break,
            };
            let loc = self.loc();
            self.advance();
            let rhs = self.parse_additive()?;
            lhs = Expr::Binary(op, Box::new(lhs), Box::new(rhs), loc);
        }
        Ok(lhs)
    }

    fn parse_additive(&mut self) -> Result<Expr, ScriptError> {
        let mut lhs = self.parse_multiplicative()?;
        loop {
            let op = match self.peek() {
                Token::Plus => BinOp::Add,
                Token::Minus => BinOp::Sub,
                _ => break,
            };
            let loc = self.loc();
            self.advance();
            let rhs = self.parse_multiplicative()?;
            lhs = Expr::Binary(op, Box::new(lhs), Box::new(rhs), loc);
        }
        Ok(lhs)
    }

    fn parse_multiplicative(&mut self) -> Result<Expr, ScriptError> {
        let mut lhs = self.parse_unary()?;
        loop {
            let op = match self.peek() {
                Token::Star => BinOp::Mul,
                Token::Slash => BinOp::Div,
                Token::Percent => BinOp::Mod,
                _ => break,
            };
            let loc = self.loc();
            self.advance();
            let rhs = self.parse_unary()?;
            lhs = Expr::Binary(op, Box::new(lhs), Box::new(rhs), loc);
        }
        Ok(lhs)
    }

    fn parse_unary(&mut self) -> Result<Expr, ScriptError> {
        match self.peek() {
            Token::Minus => {
                let loc = self.loc();
                self.advance();
                let inner = self.parse_unary()?;
                Ok(Expr::Unary(UnOp::Neg, Box::new(inner), loc))
            }
            Token::Bang => {
                let loc = self.loc();
                self.advance();
                let inner = self.parse_unary()?;
                Ok(Expr::Unary(UnOp::Not, Box::new(inner), loc))
            }
            _ => self.parse_primary(),
        }
    }

    fn parse_primary(&mut self) -> Result<Expr, ScriptError> {
        let loc = self.loc();
        match self.peek().clone() {
            Token::Int(v) => {
                self.advance();
                Ok(Expr::Int(v, loc))
            }
            Token::Float(v) => {
                self.advance();
                Ok(Expr::Float(v, loc))
            }
            Token::Str(s) => {
                self.advance();
                Ok(Expr::Str(s, loc))
            }
            Token::Kw(Kw::True) => {
                self.advance();
                Ok(Expr::Bool(true, loc))
            }
            Token::Kw(Kw::False) => {
                self.advance();
                Ok(Expr::Bool(false, loc))
            }
            Token::Ident(name) => {
                let next = self
                    .tokens
                    .get(self.pos + 1)
                    .map(|s| s.token.clone())
                    .unwrap_or(Token::Eof);
                if matches!(next, Token::LParen | Token::Dot) {
                    self.parse_call_expr_from_ident(name, loc)
                } else {
                    self.advance();
                    Ok(Expr::Var(name, loc))
                }
            }
            Token::LParen => {
                self.advance();
                let e = self.parse_expr()?;
                self.expect(&Token::RParen, "`)`")?;
                Ok(e)
            }
            _ => Err(self.err(loc, "expected expression")),
        }
    }
}

pub fn parse(path: &str, tokens: Vec<TokenSpan>) -> Result<Program, ScriptError> {
    Parser::new(path, tokens).parse_program()
}
