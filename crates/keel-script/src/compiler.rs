//! Bytecode compiler, type checker and constant evaluator for `.ks`.

use std::collections::HashMap;

use crate::ast::*;
use crate::lexer;
use crate::parser;
use crate::{
    is_builtin_name, is_reserved_namespace, lookup_builtin, lookup_host, Builtin, HostFn, Loc,
    ScriptError, Type, Value, HOOK_NAMES,
};

pub const MAX_SOURCE_BYTES: usize = 256 * 1024;
pub const MAX_FUNCTIONS: usize = 64;
pub const MAX_GLOBALS: usize = 128;
pub const MAX_PARAMS: usize = 8;
pub const MAX_LOCALS: usize = 16;
pub const MAX_STACK_DEPTH: usize = 64;
pub const MAX_BYTECODE: usize = 65_536;
pub const MAX_LITERAL_POOL: usize = 64 * 1024;
pub const MAX_FLOAT_DEPTH: usize = 64;

#[derive(Clone, Debug, PartialEq)]
pub enum Instr {
    ConstInt(i32),
    ConstFloat(f32),
    ConstBool(bool),
    ConstStr(u32),
    LoadGlobal(u16),
    StoreGlobal(u16),
    LoadLocal(u8),
    StoreLocal(u8),
    Pop,
    Dup,
    NegInt,
    NegFloat,
    Not,
    AddInt,
    SubInt,
    MulInt,
    DivInt,
    ModInt,
    AddFloat,
    SubFloat,
    MulFloat,
    DivFloat,
    LtInt,
    LeInt,
    GtInt,
    GeInt,
    LtFloat,
    LeFloat,
    GtFloat,
    GeFloat,
    EqInt,
    NeInt,
    EqFloat,
    NeFloat,
    EqBool,
    NeBool,
    EqStr,
    NeStr,
    Jmp(u32),
    JmpIfFalse(u32),
    JmpIfTrue(u32),
    CallFn(u16),
    CallBuiltin(Builtin),
    CallHost(HostFn),
    Return,
}

#[derive(Clone, Debug)]
pub struct FunctionInfo {
    pub name: String,
    pub params: Vec<Type>,
    pub ret: Type,
    pub entry: usize,
    pub loc: Loc,
}

#[derive(Clone, Debug)]
pub struct GlobalInfo {
    pub name: String,
    pub ty: Type,
    pub value: Value,
    pub loc: Loc,
}

#[derive(Clone, Debug, Default)]
pub struct Hooks {
    pub on_start: Option<usize>,
    pub on_level_start: Option<usize>,
    pub on_tick: Option<usize>,
    pub on_use: Option<usize>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum HandlerStatus {
    Ok,
    Missing,
    BadSig,
}

#[derive(Clone, Debug)]
pub struct CompiledScript {
    pub path: String,
    pub code: Vec<Instr>,
    pub locs: Vec<Loc>,
    pub functions: Vec<FunctionInfo>,
    pub globals: Vec<GlobalInfo>,
    pub literals: Vec<String>,
    pub hooks: Hooks,
}

impl CompiledScript {
    pub fn function_index(&self, name: &str) -> Option<usize> {
        self.functions.iter().position(|f| f.name == name)
    }

    pub fn handler_status(&self, name: &str) -> HandlerStatus {
        match self.function_index(name) {
            None => HandlerStatus::Missing,
            Some(idx) => {
                let f = &self.functions[idx];
                if f.params == [Type::String] && f.ret == Type::Void {
                    HandlerStatus::Ok
                } else {
                    HandlerStatus::BadSig
                }
            }
        }
    }
}

struct FnCtx {
    scopes: Vec<Vec<(String, Type, u8)>>,
    locals_count: usize,
    ret: Type,
    loops: Vec<LoopCtx>,
    depth: usize,
}

struct LoopCtx {
    continue_target: usize,
    break_patches: Vec<usize>,
}

struct Compiler<'a> {
    path: &'a str,
    code: Vec<Instr>,
    locs: Vec<Loc>,
    literals: Vec<String>,
    literal_bytes: usize,
    global_meta: Vec<(String, Type, Value, Loc)>,
    global_index: HashMap<String, usize>,
    funcs: Vec<FunctionInfo>,
    func_index: HashMap<String, usize>,
    ctx: FnCtx,
}

fn type_err(path: &str, loc: Loc, msg: impl Into<String>) -> ScriptError {
    ScriptError::new(path, loc.line, loc.col, "E_SCRIPT_TYPE", msg)
}

fn dup_err(path: &str, loc: Loc, msg: impl Into<String>) -> ScriptError {
    ScriptError::new(path, loc.line, loc.col, "E_SCRIPT_DUP", msg)
}

fn syntax_err(path: &str, loc: Loc, msg: impl Into<String>) -> ScriptError {
    ScriptError::new(path, loc.line, loc.col, "E_SCRIPT_SYNTAX", msg)
}

fn undefined_err(path: &str, loc: Loc, msg: impl Into<String>) -> ScriptError {
    ScriptError::new(path, loc.line, loc.col, "E_SCRIPT_UNDEFINED", msg)
}

fn limit_err(path: &str, loc: Loc, msg: impl Into<String>) -> ScriptError {
    ScriptError::new(path, loc.line, loc.col, "E_SCRIPT_LIMIT", msg)
}

fn call_err(path: &str, loc: Loc, msg: impl Into<String>) -> ScriptError {
    ScriptError::new(path, loc.line, loc.col, "E_SCRIPT_CALL", msg)
}

fn const_err(path: &str, loc: Loc, msg: impl Into<String>) -> ScriptError {
    ScriptError::new(path, loc.line, loc.col, "E_SCRIPT_CONST", msg)
}

pub fn compile(path: &str, source: &[u8]) -> Result<CompiledScript, ScriptError> {
    if source.len() > MAX_SOURCE_BYTES {
        return Err(limit_err(
            path,
            Loc::new(1, 1),
            "script source exceeds 256 KiB",
        ));
    }
    let text = match core::str::from_utf8(source) {
        Ok(t) => t,
        Err(_) => {
            return Err(ScriptError::new(
                path,
                1,
                1,
                "E_SCRIPT_LEX",
                "script is not valid UTF-8",
            ))
        }
    };
    let tokens = lexer::lex(path, text)?;
    let program = parser::parse(path, tokens)?;

    let mut global_decls: Vec<&GlobalDecl> = Vec::new();
    let mut fn_decls: Vec<&FnDecl> = Vec::new();
    for decl in &program.decls {
        match decl {
            TopDecl::Global(g) => global_decls.push(g),
            TopDecl::Fn(f) => fn_decls.push(f),
        }
    }

    if fn_decls.len() > MAX_FUNCTIONS {
        return Err(limit_err(
            path,
            fn_decls[MAX_FUNCTIONS].loc,
            "more than 64 top-level functions",
        ));
    }
    if global_decls.len() > MAX_GLOBALS {
        return Err(limit_err(
            path,
            global_decls[MAX_GLOBALS].loc,
            "more than 128 globals",
        ));
    }

    // Pre-pass: names and signatures.
    let mut all_names: HashMap<String, Loc> = HashMap::new();
    let mut funcs: Vec<FunctionInfo> = Vec::new();
    let mut func_index: HashMap<String, usize> = HashMap::new();
    for f in &fn_decls {
        check_decl_name(path, &f.name, f.name_loc, &all_names)?;
        if is_builtin_name(&f.name) || is_reserved_namespace(&f.name) {
            return Err(syntax_err(
                path,
                f.name_loc,
                format!("reserved name `{}` cannot be a function", f.name),
            ));
        }
        if f.params.len() > MAX_PARAMS {
            return Err(limit_err(
                path,
                f.loc,
                "function has more than 8 parameters",
            ));
        }
        let mut seen_params: Vec<&str> = Vec::new();
        for p in &f.params {
            if seen_params.contains(&p.name.as_str()) {
                return Err(dup_err(
                    path,
                    p.loc,
                    format!("duplicate parameter `{}`", p.name),
                ));
            }
            if is_builtin_name(&p.name) || is_reserved_namespace(&p.name) {
                return Err(syntax_err(
                    path,
                    p.loc,
                    format!("reserved name `{}` cannot be a parameter", p.name),
                ));
            }
            seen_params.push(&p.name);
        }
        if HOOK_NAMES.contains(&f.name.as_str()) {
            let ok = match f.name.as_str() {
                "on_start" => f.params.is_empty() && f.ret == Type::Void,
                "on_level_start" | "on_use" => {
                    f.params.len() == 1 && f.params[0].ty == Type::String && f.ret == Type::Void
                }
                "on_tick" => {
                    f.params.len() == 1 && f.params[0].ty == Type::Int && f.ret == Type::Void
                }
                _ => true,
            };
            if !ok {
                return Err(ScriptError::new(
                    path,
                    f.name_loc.line,
                    f.name_loc.col,
                    "E_SCRIPT_HOOK",
                    format!("hook `{}` has the wrong signature", f.name),
                ));
            }
        }
        let idx = funcs.len();
        funcs.push(FunctionInfo {
            name: f.name.clone(),
            params: f.params.iter().map(|p| p.ty).collect(),
            ret: f.ret,
            entry: 0,
            loc: f.name_loc,
        });
        func_index.insert(f.name.clone(), idx);
        all_names.insert(f.name.clone(), f.name_loc);
    }

    let mut global_meta: Vec<(String, Type, Value, Loc)> = Vec::new();
    let mut global_index: HashMap<String, usize> = HashMap::new();
    for g in &global_decls {
        check_decl_name(path, &g.name, g.name_loc, &all_names)?;
        if is_builtin_name(&g.name) || is_reserved_namespace(&g.name) {
            return Err(syntax_err(
                path,
                g.name_loc,
                format!("reserved name `{}` cannot be a global", g.name),
            ));
        }
        all_names.insert(g.name.clone(), g.name_loc);
        let value = eval_const(path, &g.expr, 0)?;
        if value.ty() != g.ty {
            return Err(type_err(
                path,
                g.expr.loc(),
                format!("expected {}, found {}", g.ty.name(), value.ty().name()),
            ));
        }
        let idx = global_meta.len();
        global_meta.push((g.name.clone(), g.ty, value, g.name_loc));
        global_index.insert(g.name.clone(), idx);
    }

    let mut compiler = Compiler {
        path,
        code: Vec::new(),
        locs: Vec::new(),
        literals: Vec::new(),
        literal_bytes: 0,
        global_meta,
        global_index,
        funcs,
        func_index,
        ctx: FnCtx {
            scopes: Vec::new(),
            locals_count: 0,
            ret: Type::Void,
            loops: Vec::new(),
            depth: 0,
        },
    };

    for (idx, f) in fn_decls.iter().enumerate() {
        let entry = compiler.code.len();
        if entry > MAX_BYTECODE {
            return Err(limit_err(
                path,
                f.loc,
                "bytecode exceeds 65536 instructions",
            ));
        }
        compiler.funcs[idx].entry = entry;
        compiler.compile_function(f)?;
    }

    let mut hooks = Hooks::default();
    for (name, slot) in [
        ("on_start", 0usize),
        ("on_level_start", 1),
        ("on_tick", 2),
        ("on_use", 3),
    ] {
        if let Some(&idx) = compiler.func_index.get(name) {
            match slot {
                0 => hooks.on_start = Some(idx),
                1 => hooks.on_level_start = Some(idx),
                2 => hooks.on_tick = Some(idx),
                _ => hooks.on_use = Some(idx),
            }
        }
    }

    let globals = compiler
        .global_meta
        .iter()
        .map(|(name, ty, value, loc)| GlobalInfo {
            name: name.clone(),
            ty: *ty,
            value: value.clone(),
            loc: *loc,
        })
        .collect();

    Ok(CompiledScript {
        path: path.to_string(),
        code: compiler.code,
        locs: compiler.locs,
        functions: compiler.funcs,
        globals,
        literals: compiler.literals,
        hooks,
    })
}

fn check_decl_name(
    path: &str,
    name: &str,
    loc: Loc,
    all_names: &HashMap<String, Loc>,
) -> Result<(), ScriptError> {
    if all_names.contains_key(name) {
        return Err(dup_err(
            path,
            loc,
            format!("duplicate top-level name `{name}`"),
        ));
    }
    Ok(())
}

fn eval_const(path: &str, expr: &Expr, depth: usize) -> Result<Value, ScriptError> {
    if depth > MAX_FLOAT_DEPTH {
        return Err(limit_err(
            path,
            expr.loc(),
            "constant expression nesting exceeds 64",
        ));
    }
    match expr {
        Expr::Int(v, _) => Ok(Value::Int(*v)),
        Expr::Float(v, _) => Ok(Value::Float(*v)),
        Expr::Bool(v, _) => Ok(Value::Bool(*v)),
        Expr::Str(s, _) => Ok(Value::String(s.clone())),
        Expr::Var(_, loc) => Err(const_err(
            path,
            *loc,
            "identifier is not allowed in a constant expression",
        )),
        Expr::Call { loc, .. } => Err(const_err(
            path,
            *loc,
            "call is not allowed in a constant expression",
        )),
        Expr::Unary(op, inner, loc) => {
            let v = eval_const(path, inner, depth + 1)?;
            match (op, v) {
                (UnOp::Neg, Value::Int(i)) => Ok(Value::Int(i.wrapping_neg())),
                (UnOp::Neg, Value::Float(f)) => {
                    let r = -f;
                    if !r.is_finite() {
                        return Err(const_err(path, *loc, "non-finite float constant"));
                    }
                    Ok(Value::Float(r))
                }
                (UnOp::Not, Value::Bool(b)) => Ok(Value::Bool(!b)),
                (_, other) => Err(type_err(
                    path,
                    *loc,
                    format!("invalid unary operand type {}", other.ty().name()),
                )),
            }
        }
        Expr::Binary(op, lhs, rhs, loc) => {
            let lhs_v = eval_const(path, lhs, depth + 1)?;
            if matches!(op, BinOp::And | BinOp::Or) {
                if lhs_v.ty() != Type::Bool {
                    return Err(type_err(path, *loc, "logical operand must be bool"));
                }
                if let Value::Bool(b) = lhs_v {
                    if (*op == BinOp::And && !b) || (*op == BinOp::Or && b) {
                        return Ok(Value::Bool(b));
                    }
                }
                let rhs_v = eval_const(path, rhs, depth + 1)?;
                if rhs_v.ty() != Type::Bool {
                    return Err(type_err(path, *loc, "logical operand must be bool"));
                }
                return Ok(rhs_v);
            }
            let rhs_v = eval_const(path, rhs, depth + 1)?;
            eval_const_bin(path, *op, lhs_v, rhs_v, *loc)
        }
    }
}

fn eval_const_bin(
    path: &str,
    op: BinOp,
    lhs: Value,
    rhs: Value,
    loc: Loc,
) -> Result<Value, ScriptError> {
    use BinOp::*;
    match (op, lhs, rhs) {
        (Add, Value::Int(a), Value::Int(b)) => Ok(Value::Int(a.wrapping_add(b))),
        (Sub, Value::Int(a), Value::Int(b)) => Ok(Value::Int(a.wrapping_sub(b))),
        (Mul, Value::Int(a), Value::Int(b)) => Ok(Value::Int(a.wrapping_mul(b))),
        (Div, Value::Int(a), Value::Int(b)) => {
            if b == 0 {
                return Err(const_err(
                    path,
                    loc,
                    "division by zero in constant expression",
                ));
            }
            Ok(Value::Int(int_div(a, b)))
        }
        (Mod, Value::Int(a), Value::Int(b)) => {
            if b == 0 {
                return Err(const_err(
                    path,
                    loc,
                    "modulo by zero in constant expression",
                ));
            }
            Ok(Value::Int(int_mod(a, b)))
        }
        (Add, Value::Float(a), Value::Float(b)) => finite_float(path, loc, a + b),
        (Sub, Value::Float(a), Value::Float(b)) => finite_float(path, loc, a - b),
        (Mul, Value::Float(a), Value::Float(b)) => finite_float(path, loc, a * b),
        (Div, Value::Float(a), Value::Float(b)) => {
            if b == 0.0 {
                return Err(const_err(
                    path,
                    loc,
                    "float division by zero in constant expression",
                ));
            }
            finite_float(path, loc, a / b)
        }
        (Eq, Value::Int(a), Value::Int(b)) => Ok(Value::Bool(a == b)),
        (Ne, Value::Int(a), Value::Int(b)) => Ok(Value::Bool(a != b)),
        (Lt, Value::Int(a), Value::Int(b)) => Ok(Value::Bool(a < b)),
        (Le, Value::Int(a), Value::Int(b)) => Ok(Value::Bool(a <= b)),
        (Gt, Value::Int(a), Value::Int(b)) => Ok(Value::Bool(a > b)),
        (Ge, Value::Int(a), Value::Int(b)) => Ok(Value::Bool(a >= b)),
        (Eq, Value::Float(a), Value::Float(b)) => Ok(Value::Bool(a == b)),
        (Ne, Value::Float(a), Value::Float(b)) => Ok(Value::Bool(a != b)),
        (Lt, Value::Float(a), Value::Float(b)) => Ok(Value::Bool(a < b)),
        (Le, Value::Float(a), Value::Float(b)) => Ok(Value::Bool(a <= b)),
        (Gt, Value::Float(a), Value::Float(b)) => Ok(Value::Bool(a > b)),
        (Ge, Value::Float(a), Value::Float(b)) => Ok(Value::Bool(a >= b)),
        (Eq, Value::Bool(a), Value::Bool(b)) => Ok(Value::Bool(a == b)),
        (Ne, Value::Bool(a), Value::Bool(b)) => Ok(Value::Bool(a != b)),
        (Eq, Value::String(a), Value::String(b)) => Ok(Value::Bool(a == b)),
        (Ne, Value::String(a), Value::String(b)) => Ok(Value::Bool(a != b)),
        (op, a, b) => Err(type_err(
            path,
            loc,
            format!(
                "operator {:?} cannot be applied to {} and {}",
                op,
                a.ty().name(),
                b.ty().name()
            ),
        )),
    }
}

fn finite_float(path: &str, loc: Loc, v: f32) -> Result<Value, ScriptError> {
    if !v.is_finite() {
        return Err(const_err(path, loc, "non-finite float constant"));
    }
    Ok(Value::Float(v))
}

pub fn int_div(a: i32, b: i32) -> i32 {
    if a == i32::MIN && b == -1 {
        i32::MIN
    } else {
        a / b
    }
}

pub fn int_mod(a: i32, b: i32) -> i32 {
    if a == i32::MIN && b == -1 {
        0
    } else {
        a % b
    }
}

impl<'a> Compiler<'a> {
    fn emit(
        &mut self,
        instr: Instr,
        loc: Loc,
        pop: usize,
        push: usize,
    ) -> Result<usize, ScriptError> {
        if self.code.len() >= MAX_BYTECODE {
            return Err(limit_err(
                self.path,
                loc,
                "bytecode exceeds 65536 instructions",
            ));
        }
        if self.ctx.depth < pop {
            return Err(limit_err(self.path, loc, "operand stack underflow"));
        }
        let new_depth = self.ctx.depth - pop + push;
        if new_depth > MAX_STACK_DEPTH {
            return Err(limit_err(self.path, loc, "operand stack depth exceeds 64"));
        }
        self.ctx.depth = new_depth;
        let idx = self.code.len();
        self.code.push(instr);
        self.locs.push(loc);
        Ok(idx)
    }

    fn patch_jump(&mut self, patch_idx: usize, target: usize) -> Result<(), ScriptError> {
        let loc = self.locs[patch_idx];
        match &mut self.code[patch_idx] {
            Instr::Jmp(t) | Instr::JmpIfFalse(t) | Instr::JmpIfTrue(t) => *t = target as u32,
            _ => return Err(limit_err(self.path, loc, "internal jump patch failure")),
        }
        Ok(())
    }

    fn add_literal(&mut self, s: &str, loc: Loc) -> Result<u32, ScriptError> {
        self.literal_bytes += s.len();
        if self.literal_bytes > MAX_LITERAL_POOL {
            return Err(limit_err(
                self.path,
                loc,
                "string literal pool exceeds 64 KiB",
            ));
        }
        let idx = self.literals.len() as u32;
        self.literals.push(s.to_string());
        Ok(idx)
    }

    fn compile_function(&mut self, f: &FnDecl) -> Result<(), ScriptError> {
        self.ctx = FnCtx {
            scopes: vec![Vec::new()],
            locals_count: 0,
            ret: f.ret,
            loops: Vec::new(),
            depth: 0,
        };
        for p in &f.params {
            if self.global_index.contains_key(&p.name) {
                return Err(dup_err(
                    self.path,
                    p.loc,
                    format!("parameter `{}` shadows a global", p.name),
                ));
            }
            if self.scopes_have(&p.name) {
                return Err(dup_err(
                    self.path,
                    p.loc,
                    format!("duplicate parameter `{}`", p.name),
                ));
            }
            if self.ctx.locals_count >= MAX_LOCALS {
                return Err(limit_err(
                    self.path,
                    p.loc,
                    "more than 16 locals including parameters",
                ));
            }
            let slot = self.ctx.locals_count as u8;
            self.ctx.locals_count += 1;
            self.ctx
                .scopes
                .last_mut()
                .unwrap()
                .push((p.name.clone(), p.ty, slot));
        }
        self.push_scope();
        let complete = self.compile_block_stmts(&f.body.stmts)?;
        self.pop_scope();
        if f.ret != Type::Void && complete {
            return Err(ScriptError::new(
                self.path,
                f.name_loc.line,
                f.name_loc.col,
                "E_SCRIPT_RETURN",
                format!(
                    "function `{}` may complete without returning a value",
                    f.name
                ),
            ));
        }
        if f.ret == Type::Void && complete {
            self.emit(Instr::Return, f.body.loc, 0, 0)?;
        } else if complete {
            // Unreachable for non-void, but keep bytecode structurally sound.
            self.emit(Instr::Return, f.body.loc, 0, 0)?;
        }
        Ok(())
    }

    fn push_scope(&mut self) {
        self.ctx.scopes.push(Vec::new());
    }

    fn pop_scope(&mut self) {
        self.ctx.scopes.pop();
    }

    fn scopes_have(&self, name: &str) -> bool {
        self.ctx
            .scopes
            .iter()
            .rev()
            .any(|scope| scope.iter().any(|(n, _, _)| n == name))
    }

    fn lookup_local(&self, name: &str) -> Option<(u8, Type)> {
        for scope in self.ctx.scopes.iter().rev() {
            for (n, ty, slot) in scope.iter().rev() {
                if n == name {
                    return Some((*slot, *ty));
                }
            }
        }
        None
    }

    fn compile_block(&mut self, block: &Block) -> Result<bool, ScriptError> {
        self.push_scope();
        let complete = self.compile_block_stmts(&block.stmts)?;
        self.pop_scope();
        Ok(complete)
    }

    /// Compiles statements; returns true if the block can complete normally.
    fn compile_block_stmts(&mut self, stmts: &[Stmt]) -> Result<bool, ScriptError> {
        let mut complete = true;
        for stmt in stmts {
            if !complete {
                // Continue compiling for type/error detection; flow already ended.
            }
            let stmt_completes = self.compile_stmt(stmt)?;
            if complete && !stmt_completes {
                complete = false;
            }
        }
        Ok(complete)
    }

    fn compile_stmt(&mut self, stmt: &Stmt) -> Result<bool, ScriptError> {
        match stmt {
            Stmt::Let {
                name,
                ty,
                expr,
                loc,
            } => {
                if is_builtin_name(name) || is_reserved_namespace(name) {
                    return Err(syntax_err(
                        self.path,
                        *loc,
                        format!("reserved name `{name}` cannot be a local"),
                    ));
                }
                if self.global_index.contains_key(name) || self.scopes_have(name) {
                    return Err(dup_err(
                        self.path,
                        *loc,
                        format!("duplicate or shadowing local `{name}`"),
                    ));
                }
                let ety = self.compile_expr(expr)?;
                if ety != *ty {
                    return Err(type_err(
                        self.path,
                        expr.loc(),
                        format!("expected {}, found {}", ty.name(), ety.name()),
                    ));
                }
                if self.ctx.locals_count >= MAX_LOCALS {
                    return Err(limit_err(
                        self.path,
                        *loc,
                        "more than 16 locals including parameters",
                    ));
                }
                let slot = self.ctx.locals_count as u8;
                self.ctx.locals_count += 1;
                self.emit(Instr::StoreLocal(slot), expr.loc(), 1, 0)?;
                self.ctx
                    .scopes
                    .last_mut()
                    .unwrap()
                    .push((name.clone(), *ty, slot));
                Ok(true)
            }
            Stmt::Assign { name, expr, loc } => {
                let ety = self.compile_expr(expr)?;
                if let Some((slot, ty)) = self.lookup_local(name) {
                    if ety != ty {
                        return Err(type_err(
                            self.path,
                            expr.loc(),
                            format!("expected {}, found {}", ty.name(), ety.name()),
                        ));
                    }
                    self.emit(Instr::StoreLocal(slot), *loc, 1, 0)?;
                } else if let Some(&idx) = self.global_index.get(name) {
                    let ty = self.global_meta[idx].1;
                    if ety != ty {
                        return Err(type_err(
                            self.path,
                            expr.loc(),
                            format!("expected {}, found {}", ty.name(), ety.name()),
                        ));
                    }
                    self.emit(Instr::StoreGlobal(idx as u16), *loc, 1, 0)?;
                } else {
                    return Err(undefined_err(
                        self.path,
                        *loc,
                        format!("assignment to undeclared name `{name}`"),
                    ));
                }
                Ok(true)
            }
            Stmt::CallStmt { call, loc } => {
                let ty = self.compile_call(call)?;
                if ty != Type::Void {
                    self.emit(Instr::Pop, *loc, 1, 0)?;
                }
                Ok(true)
            }
            Stmt::If {
                cond,
                then_block,
                else_branch,
                loc,
            } => {
                let cty = self.compile_expr(cond)?;
                if cty != Type::Bool {
                    return Err(type_err(
                        self.path,
                        cond.loc(),
                        format!("condition must be bool, found {}", cty.name()),
                    ));
                }
                let jfalse = self.emit(Instr::JmpIfFalse(0), cond.loc(), 1, 0)?;
                let base_depth = self.ctx.depth;
                let then_complete = self.compile_block(then_block)?;
                self.ctx.depth = base_depth;
                let mut end_patches = Vec::new();
                if let Some(branch) = else_branch {
                    let jend = self.emit(Instr::Jmp(0), *loc, 0, 0)?;
                    end_patches.push(jend);
                    let after_then = self.code.len();
                    self.patch_jump(jfalse, after_then)?;
                    let else_complete = match branch {
                        ElseBranch::Block(b) => self.compile_block(b)?,
                        ElseBranch::If(inner) => self.compile_stmt(inner)?,
                    };
                    self.ctx.depth = base_depth;
                    let end = self.code.len();
                    for p in end_patches {
                        self.patch_jump(p, end)?;
                    }
                    Ok(then_complete || else_complete)
                } else {
                    let end = self.code.len();
                    self.patch_jump(jfalse, end)?;
                    Ok(true)
                }
            }
            Stmt::While { cond, body, loc } => {
                let loop_start = self.code.len();
                let cty = self.compile_expr(cond)?;
                if cty != Type::Bool {
                    return Err(type_err(
                        self.path,
                        cond.loc(),
                        format!("condition must be bool, found {}", cty.name()),
                    ));
                }
                let jfalse = self.emit(Instr::JmpIfFalse(0), cond.loc(), 1, 0)?;
                let base_depth = self.ctx.depth;
                self.ctx.loops.push(LoopCtx {
                    continue_target: loop_start,
                    break_patches: Vec::new(),
                });
                let _complete = self.compile_block(body)?;
                self.ctx.depth = base_depth;
                let back = self.emit(Instr::Jmp(0), *loc, 0, 0)?;
                self.patch_jump(back, loop_start)?;
                let end = self.code.len();
                self.patch_jump(jfalse, end)?;
                if let Some(ctx) = self.ctx.loops.pop() {
                    for p in ctx.break_patches {
                        self.patch_jump(p, end)?;
                    }
                }
                Ok(true)
            }
            Stmt::Break(loc) => {
                if self.ctx.loops.is_empty() {
                    return Err(ScriptError::new(
                        self.path,
                        loc.line,
                        loc.col,
                        "E_SCRIPT_CONTROL",
                        "`break` outside a while loop",
                    ));
                }
                let j = self.emit(Instr::Jmp(0), *loc, 0, 0)?;
                self.ctx.loops.last_mut().unwrap().break_patches.push(j);
                Ok(false)
            }
            Stmt::Continue(loc) => {
                let Some(target) = self.ctx.loops.last().map(|l| l.continue_target) else {
                    return Err(ScriptError::new(
                        self.path,
                        loc.line,
                        loc.col,
                        "E_SCRIPT_CONTROL",
                        "`continue` outside a while loop",
                    ));
                };
                self.emit(Instr::Jmp(0), *loc, 0, 0)?;
                let idx = self.code.len() - 1;
                self.patch_jump(idx, target)?;
                Ok(false)
            }
            Stmt::Return(expr, loc) => {
                match expr {
                    Some(e) => {
                        if self.ctx.ret == Type::Void {
                            return Err(ScriptError::new(
                                self.path,
                                loc.line,
                                loc.col,
                                "E_SCRIPT_RETURN",
                                "void function cannot return a value",
                            ));
                        }
                        let ty = self.compile_expr(e)?;
                        if ty != self.ctx.ret {
                            return Err(type_err(
                                self.path,
                                e.loc(),
                                format!(
                                    "expected return type {}, found {}",
                                    self.ctx.ret.name(),
                                    ty.name()
                                ),
                            ));
                        }
                        self.emit(Instr::Return, *loc, 1, 0)?;
                    }
                    None => {
                        if self.ctx.ret != Type::Void {
                            return Err(ScriptError::new(
                                self.path,
                                loc.line,
                                loc.col,
                                "E_SCRIPT_RETURN",
                                "non-void function must return a value",
                            ));
                        }
                        self.emit(Instr::Return, *loc, 0, 0)?;
                    }
                }
                Ok(false)
            }
        }
    }

    fn compile_expr(&mut self, expr: &Expr) -> Result<Type, ScriptError> {
        match expr {
            Expr::Int(v, loc) => {
                self.emit(Instr::ConstInt(*v), *loc, 0, 1)?;
                Ok(Type::Int)
            }
            Expr::Float(v, loc) => {
                self.emit(Instr::ConstFloat(*v), *loc, 0, 1)?;
                Ok(Type::Float)
            }
            Expr::Bool(v, loc) => {
                self.emit(Instr::ConstBool(*v), *loc, 0, 1)?;
                Ok(Type::Bool)
            }
            Expr::Str(s, loc) => {
                let idx = self.add_literal(s, *loc)?;
                self.emit(Instr::ConstStr(idx), *loc, 0, 1)?;
                Ok(Type::String)
            }
            Expr::Var(name, loc) => {
                if let Some((slot, ty)) = self.lookup_local(name) {
                    self.emit(Instr::LoadLocal(slot), *loc, 0, 1)?;
                    return Ok(ty);
                }
                if let Some(&idx) = self.global_index.get(name) {
                    let ty = self.global_meta[idx].1;
                    self.emit(Instr::LoadGlobal(idx as u16), *loc, 0, 1)?;
                    return Ok(ty);
                }
                if is_reserved_namespace(name) {
                    return Err(undefined_err(
                        self.path,
                        *loc,
                        format!("host namespace `{name}` used as a value"),
                    ));
                }
                Err(undefined_err(
                    self.path,
                    *loc,
                    format!("undefined name `{name}`"),
                ))
            }
            Expr::Unary(op, inner, loc) => {
                let ty = self.compile_expr(inner)?;
                match op {
                    UnOp::Neg => match ty {
                        Type::Int => {
                            self.emit(Instr::NegInt, *loc, 1, 1)?;
                            Ok(Type::Int)
                        }
                        Type::Float => {
                            self.emit(Instr::NegFloat, *loc, 1, 1)?;
                            Ok(Type::Float)
                        }
                        other => Err(type_err(
                            self.path,
                            *loc,
                            format!("unary `-` requires int or float, found {}", other.name()),
                        )),
                    },
                    UnOp::Not => {
                        if ty != Type::Bool {
                            return Err(type_err(
                                self.path,
                                *loc,
                                format!("unary `!` requires bool, found {}", ty.name()),
                            ));
                        }
                        self.emit(Instr::Not, *loc, 1, 1)?;
                        Ok(Type::Bool)
                    }
                }
            }
            Expr::Binary(op, lhs, rhs, loc) => {
                if matches!(op, BinOp::And | BinOp::Or) {
                    let lty = self.compile_expr(lhs)?;
                    if lty != Type::Bool {
                        return Err(type_err(
                            self.path,
                            *loc,
                            format!("logical operand must be bool, found {}", lty.name()),
                        ));
                    }
                    self.emit(Instr::Dup, lhs.loc(), 0, 1)?;
                    // depth: base + 2; JmpIf* pops copy -> base + 1 (original left)
                    let j = if *op == BinOp::And {
                        self.emit(Instr::JmpIfFalse(0), *loc, 1, 0)?
                    } else {
                        self.emit(Instr::JmpIfTrue(0), *loc, 1, 0)?
                    };
                    self.emit(Instr::Pop, *loc, 1, 0)?;
                    let rty = self.compile_expr(rhs)?;
                    if rty != Type::Bool {
                        return Err(type_err(
                            self.path,
                            *loc,
                            format!("logical operand must be bool, found {}", rty.name()),
                        ));
                    }
                    let end = self.code.len();
                    self.patch_jump(j, end)?;
                    return Ok(Type::Bool);
                }
                let lty = self.compile_expr(lhs)?;
                let rty = self.compile_expr(rhs)?;
                let (op_ins, ret) = self.select_binop(*op, lty, rty, *loc)?;
                self.emit(op_ins, *loc, 2, 1)?;
                Ok(ret)
            }
            Expr::Call { .. } => self.compile_call(expr),
        }
    }

    fn select_binop(
        &self,
        op: BinOp,
        lty: Type,
        rty: Type,
        loc: Loc,
    ) -> Result<(Instr, Type), ScriptError> {
        use BinOp::*;
        use Type::*;
        let mismatch = || {
            type_err(
                self.path,
                loc,
                format!(
                    "operator cannot be applied to {} and {}",
                    lty.name(),
                    rty.name()
                ),
            )
        };
        Ok(match (op, lty, rty) {
            (Add, Int, Int) => (Instr::AddInt, Int),
            (Sub, Int, Int) => (Instr::SubInt, Int),
            (Mul, Int, Int) => (Instr::MulInt, Int),
            (Div, Int, Int) => (Instr::DivInt, Int),
            (Mod, Int, Int) => (Instr::ModInt, Int),
            (Add, Float, Float) => (Instr::AddFloat, Float),
            (Sub, Float, Float) => (Instr::SubFloat, Float),
            (Mul, Float, Float) => (Instr::MulFloat, Float),
            (Div, Float, Float) => (Instr::DivFloat, Float),
            (Lt, Int, Int) => (Instr::LtInt, Bool),
            (Le, Int, Int) => (Instr::LeInt, Bool),
            (Gt, Int, Int) => (Instr::GtInt, Bool),
            (Ge, Int, Int) => (Instr::GeInt, Bool),
            (Lt, Float, Float) => (Instr::LtFloat, Bool),
            (Le, Float, Float) => (Instr::LeFloat, Bool),
            (Gt, Float, Float) => (Instr::GtFloat, Bool),
            (Ge, Float, Float) => (Instr::GeFloat, Bool),
            (Eq, Int, Int) => (Instr::EqInt, Bool),
            (Ne, Int, Int) => (Instr::NeInt, Bool),
            (Eq, Float, Float) => (Instr::EqFloat, Bool),
            (Ne, Float, Float) => (Instr::NeFloat, Bool),
            (Eq, Bool, Bool) => (Instr::EqBool, Bool),
            (Ne, Bool, Bool) => (Instr::NeBool, Bool),
            (Eq, String, String) => (Instr::EqStr, Bool),
            (Ne, String, String) => (Instr::NeStr, Bool),
            _ => return Err(mismatch()),
        })
    }

    fn compile_call(&mut self, expr: &Expr) -> Result<Type, ScriptError> {
        let Expr::Call {
            ns,
            name,
            args,
            loc,
        } = expr
        else {
            return Err(syntax_err(self.path, expr.loc(), "expected call"));
        };
        if let Some(ns_name) = ns {
            if !is_reserved_namespace(ns_name) {
                return Err(undefined_err(
                    self.path,
                    *loc,
                    format!("unknown host namespace `{ns_name}`"),
                ));
            }
            let Some(spec) = lookup_host(ns_name, name) else {
                return Err(undefined_err(
                    self.path,
                    *loc,
                    format!("unknown host function `{ns_name}.{name}`"),
                ));
            };
            self.check_args(args, spec.params, *loc, &format!("{ns_name}.{name}"))?;
            self.emit(
                Instr::CallHost(spec.func),
                *loc,
                args.len(),
                usize::from(spec.ret != Type::Void),
            )?;
            Ok(spec.ret)
        } else if is_builtin_name(name) {
            let spec = lookup_builtin(name).unwrap();
            self.check_args(args, spec.params, *loc, name)?;
            self.emit(Instr::CallBuiltin(spec.func), *loc, args.len(), 1)?;
            Ok(spec.ret)
        } else {
            let Some(&fn_idx) = self.func_index.get(name) else {
                if is_reserved_namespace(name) {
                    return Err(syntax_err(
                        self.path,
                        *loc,
                        format!("host namespace `{name}` cannot be called directly"),
                    ));
                }
                return Err(undefined_err(
                    self.path,
                    *loc,
                    format!("unknown function `{name}`"),
                ));
            };
            let params = self.funcs[fn_idx].params.clone();
            let ret = self.funcs[fn_idx].ret;
            self.check_args(args, &params, *loc, name)?;
            self.emit(
                Instr::CallFn(fn_idx as u16),
                *loc,
                args.len(),
                usize::from(ret != Type::Void),
            )?;
            Ok(ret)
        }
    }

    fn check_args(
        &mut self,
        args: &[Expr],
        params: &[Type],
        loc: Loc,
        name: &str,
    ) -> Result<(), ScriptError> {
        if args.len() != params.len() {
            return Err(call_err(
                self.path,
                loc,
                format!(
                    "`{name}` expects {} argument(s), found {}",
                    params.len(),
                    args.len()
                ),
            ));
        }
        for (arg, param) in args.iter().zip(params.iter()) {
            let ty = self.compile_expr(arg)?;
            if ty != *param {
                return Err(type_err(
                    self.path,
                    arg.loc(),
                    format!(
                        "argument to `{name}` expects {}, found {}",
                        param.name(),
                        ty.name()
                    ),
                ));
            }
        }
        Ok(())
    }
}
