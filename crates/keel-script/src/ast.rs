//! AST for the Keel script language.

use crate::{Loc, Type};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum UnOp {
    Neg,
    Not,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum BinOp {
    Add,
    Sub,
    Mul,
    Div,
    Mod,
    Eq,
    Ne,
    Lt,
    Le,
    Gt,
    Ge,
    And,
    Or,
}

#[derive(Clone, Debug)]
pub enum Expr {
    Int(i32, Loc),
    Float(f32, Loc),
    Bool(bool, Loc),
    Str(String, Loc),
    Var(String, Loc),
    Unary(UnOp, Box<Expr>, Loc),
    Binary(BinOp, Box<Expr>, Box<Expr>, Loc),
    Call {
        ns: Option<String>,
        name: String,
        args: Vec<Expr>,
        loc: Loc,
    },
}

impl Expr {
    pub fn loc(&self) -> Loc {
        match self {
            Expr::Int(_, l)
            | Expr::Float(_, l)
            | Expr::Bool(_, l)
            | Expr::Str(_, l)
            | Expr::Var(_, l)
            | Expr::Unary(_, _, l)
            | Expr::Binary(_, _, _, l)
            | Expr::Call { loc: l, .. } => *l,
        }
    }
}

#[derive(Clone, Debug)]
pub struct Block {
    pub stmts: Vec<Stmt>,
    pub loc: Loc,
}

#[derive(Clone, Debug)]
pub enum ElseBranch {
    Block(Block),
    If(Box<Stmt>),
}

#[derive(Clone, Debug)]
pub enum Stmt {
    Let {
        name: String,
        ty: Type,
        expr: Expr,
        loc: Loc,
    },
    Assign {
        name: String,
        expr: Expr,
        loc: Loc,
    },
    CallStmt {
        call: Expr,
        loc: Loc,
    },
    If {
        cond: Expr,
        then_block: Block,
        else_branch: Option<ElseBranch>,
        loc: Loc,
    },
    While {
        cond: Expr,
        body: Block,
        loc: Loc,
    },
    Break(Loc),
    Continue(Loc),
    Return(Option<Expr>, Loc),
}

#[derive(Clone, Debug)]
pub struct Param {
    pub name: String,
    pub ty: Type,
    pub loc: Loc,
}

#[derive(Clone, Debug)]
pub struct FnDecl {
    pub name: String,
    pub name_loc: Loc,
    pub params: Vec<Param>,
    pub ret: Type,
    pub body: Block,
    pub loc: Loc,
}

#[derive(Clone, Debug)]
pub struct GlobalDecl {
    pub name: String,
    pub name_loc: Loc,
    pub ty: Type,
    pub expr: Expr,
    pub loc: Loc,
}

#[derive(Clone, Debug)]
pub enum TopDecl {
    Global(GlobalDecl),
    Fn(FnDecl),
}

#[derive(Clone, Debug)]
pub struct Program {
    pub decls: Vec<TopDecl>,
}
