//! Deterministic, bounded stack VM for compiled Keel scripts.

use crate::compiler::{int_div, int_mod, CompiledScript, Instr};
use crate::{Builtin, HostFn, Loc, RuntimeError, StackEntry, Type, Value};

pub const MAX_CALL_DEPTH: usize = 32;
pub const MAX_LOCALS: usize = 16;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Hook {
    Start,
    LevelStart,
    Tick,
    Use,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HostFault {
    pub code: &'static str,
    pub message: String,
}

impl HostFault {
    pub fn new(code: &'static str, message: impl Into<String>) -> Self {
        Self {
            code,
            message: message.into(),
        }
    }
}

/// Host interface implemented by the simulation / engine.
pub trait Host {
    fn call(&mut self, func: HostFn, args: &[Value]) -> Result<Value, HostFault>;
}

#[derive(Clone, Debug)]
struct Frame {
    fn_idx: usize,
    pc: usize,
    locals: [Value; MAX_LOCALS],
    stack_base: usize,
    /// Call site in the caller; for the outermost engine-hook frame this is
    /// the hook function's definition location.
    call_loc: Loc,
    /// Path index of `call_loc`.
    call_path: u16,
}

pub struct Vm {
    script: CompiledScript,
    globals: Vec<Value>,
    fuel: u64,
    tick: u32,
    frames: Vec<Frame>,
    stack: Vec<Value>,
    current_path: u16,
}

impl Vm {
    pub fn new(script: CompiledScript) -> Self {
        let globals = script.globals.iter().map(|g| g.value.clone()).collect();
        Self {
            script,
            globals,
            fuel: 0,
            tick: 0,
            frames: Vec::new(),
            stack: Vec::new(),
            current_path: 0,
        }
    }

    pub fn script(&self) -> &CompiledScript {
        &self.script
    }

    pub fn globals(&self) -> &[Value] {
        &self.globals
    }

    pub fn set_fuel(&mut self, fuel: u64) {
        self.fuel = fuel;
    }

    pub fn fuel(&self) -> u64 {
        self.fuel
    }

    pub fn tick(&self) -> u32 {
        self.tick
    }

    pub fn call_hook<H: Host>(
        &mut self,
        hook: Hook,
        args: &[Value],
        tick: u32,
        host: &mut H,
    ) -> Result<(), RuntimeError> {
        self.tick = tick;
        let idx = match hook {
            Hook::Start => self.script.hooks.on_start,
            Hook::LevelStart => self.script.hooks.on_level_start,
            Hook::Tick => self.script.hooks.on_tick,
            Hook::Use => self.script.hooks.on_use,
        };
        let Some(fn_idx) = idx else {
            return Ok(());
        };
        self.call_index(fn_idx, args, tick, host)
    }

    /// Call a top-level function by name as an engine record callback.
    pub fn call_function<H: Host>(
        &mut self,
        name: &str,
        args: &[Value],
        tick: u32,
        host: &mut H,
    ) -> Result<(), RuntimeError> {
        self.tick = tick;
        let Some(fn_idx) = self.script.function_index(name) else {
            let loc = Loc::new(1, 1);
            self.current_path = self
                .script
                .functions
                .first()
                .map(|f| f.path_idx)
                .unwrap_or(0);
            return Err(self.make_fault(
                loc,
                "E_SCRIPT_CALL",
                format!("unknown script function `{name}`"),
                &[],
            ));
        };
        self.call_index(fn_idx, args, tick, host)
    }

    fn call_index<H: Host>(
        &mut self,
        fn_idx: usize,
        args: &[Value],
        tick: u32,
        host: &mut H,
    ) -> Result<(), RuntimeError> {
        self.tick = tick;
        let def_loc = self.script.functions[fn_idx].loc;
        let entry = self.script.functions[fn_idx].entry;
        let def_path = self.script.functions[fn_idx].path_idx;
        self.current_path = def_path;
        if self.frames.len() >= MAX_CALL_DEPTH {
            return Err(self.make_fault(
                def_loc,
                "E_SCRIPT_DEPTH",
                "call depth exceeded 32 frames",
                &[],
            ));
        }
        let mut locals: [Value; MAX_LOCALS] = core::array::from_fn(|_| Value::Int(0));
        for (slot, value) in locals.iter_mut().zip(args.iter()) {
            *slot = value.clone();
        }
        self.frames.push(Frame {
            fn_idx,
            pc: entry,
            locals,
            stack_base: self.stack.len(),
            call_loc: def_loc,
            call_path: def_path,
        });
        self.run(host)
    }

    fn build_stack(&self) -> Vec<StackEntry> {
        let mut out = Vec::new();
        if self.frames.is_empty() {
            return out;
        }
        for i in (0..self.frames.len().saturating_sub(1)).rev() {
            let caller = &self.frames[i];
            let loc = if i == 0 {
                caller.call_loc
            } else {
                self.frames[i + 1].call_loc
            };
            let path_idx = if i == 0 {
                caller.call_path
            } else {
                self.frames[i + 1].call_path
            };
            out.push(StackEntry {
                function: self.script.functions[caller.fn_idx].name.clone(),
                path: self
                    .script
                    .paths
                    .get(path_idx as usize)
                    .cloned()
                    .unwrap_or_else(|| self.script.path.clone()),
                line: loc.line,
                col: loc.col,
            });
        }
        if self.frames.len() == 1 {
            let f = &self.frames[0];
            out.push(StackEntry {
                function: self.script.functions[f.fn_idx].name.clone(),
                path: self
                    .script
                    .paths
                    .get(f.call_path as usize)
                    .cloned()
                    .unwrap_or_else(|| self.script.path.clone()),
                line: f.call_loc.line,
                col: f.call_loc.col,
            });
        }
        out
    }

    fn make_fault(
        &self,
        loc: Loc,
        code: &'static str,
        message: impl Into<String>,
        stack_override: &[StackEntry],
    ) -> RuntimeError {
        let stack = if stack_override.is_empty() && !self.frames.is_empty() {
            self.build_stack()
        } else {
            stack_override.to_vec()
        };
        RuntimeError {
            path: self
                .script
                .paths
                .get(self.current_path as usize)
                .cloned()
                .unwrap_or_else(|| self.script.path.clone()),
            line: loc.line,
            col: loc.col,
            code,
            message: message.into(),
            tick: self.tick,
            stack,
        }
    }

    fn run<H: Host>(&mut self, host: &mut H) -> Result<(), RuntimeError> {
        loop {
            let Some(frame) = self.frames.last() else {
                return Ok(());
            };
            let fn_idx = frame.fn_idx;
            let pc = frame.pc;
            let Some(instr) = self.script.code.get(pc).cloned() else {
                let loc = self.script.functions[fn_idx].loc;
                return Err(self.make_fault(
                    loc,
                    "E_SCRIPT_FUEL",
                    "instruction pointer out of range",
                    &[],
                ));
            };
            let loc = self.script.locs.get(pc).copied().unwrap_or(Loc::new(1, 1));
            if let Some(&pid) = self.script.loc_paths.get(pc) {
                self.current_path = pid;
            }
            if self.fuel == 0 {
                return Err(self.make_fault(
                    loc,
                    "E_SCRIPT_FUEL",
                    "instruction fuel exhausted",
                    &[],
                ));
            }
            self.fuel -= 1;
            self.frames.last_mut().unwrap().pc = pc + 1;

            match instr {
                Instr::ConstInt(v) => self.stack.push(Value::Int(v)),
                Instr::ConstFloat(v) => self.stack.push(Value::Float(v)),
                Instr::ConstBool(v) => self.stack.push(Value::Bool(v)),
                Instr::ConstStr(idx) => {
                    let s = self
                        .script
                        .literals
                        .get(idx as usize)
                        .cloned()
                        .unwrap_or_default();
                    self.stack.push(Value::String(s));
                }
                Instr::LoadGlobal(idx) => {
                    if let Some(v) = self.globals.get(idx as usize).cloned() {
                        self.stack.push(v);
                    }
                }
                Instr::StoreGlobal(idx) => {
                    let Some(v) = self.stack.pop() else {
                        return Err(self.make_fault(
                            loc,
                            "E_SCRIPT_TYPE",
                            "operand stack underflow",
                            &[],
                        ));
                    };
                    if let Some(slot) = self.globals.get_mut(idx as usize) {
                        *slot = v;
                    }
                }
                Instr::LoadLocal(slot) => {
                    let v = self
                        .frames
                        .last()
                        .map(|f| f.locals[(slot as usize).min(MAX_LOCALS - 1)].clone())
                        .unwrap_or(Value::Int(0));
                    self.stack.push(v);
                }
                Instr::StoreLocal(slot) => {
                    let Some(v) = self.stack.pop() else {
                        return Err(self.make_fault(
                            loc,
                            "E_SCRIPT_TYPE",
                            "operand stack underflow",
                            &[],
                        ));
                    };
                    if let Some(f) = self.frames.last_mut() {
                        f.locals[(slot as usize).min(MAX_LOCALS - 1)] = v;
                    }
                }
                Instr::Pop => {
                    self.stack.pop();
                }
                Instr::Dup => {
                    if let Some(v) = self.stack.last().cloned() {
                        self.stack.push(v);
                    }
                }
                Instr::NegInt => {
                    if let Some(Value::Int(a)) = self.stack.pop() {
                        self.stack.push(Value::Int(a.wrapping_neg()));
                    }
                }
                Instr::NegFloat => {
                    if let Some(Value::Float(a)) = self.stack.pop() {
                        self.stack.push(Value::Float(-a));
                    }
                }
                Instr::Not => {
                    if let Some(Value::Bool(a)) = self.stack.pop() {
                        self.stack.push(Value::Bool(!a));
                    }
                }
                Instr::AddInt | Instr::SubInt | Instr::MulInt | Instr::DivInt | Instr::ModInt => {
                    let b = pop_int(&mut self.stack);
                    let a = pop_int(&mut self.stack);
                    let r = match instr {
                        Instr::AddInt => a.wrapping_add(b),
                        Instr::SubInt => a.wrapping_sub(b),
                        Instr::MulInt => a.wrapping_mul(b),
                        Instr::DivInt => {
                            if b == 0 {
                                return Err(self.make_fault(
                                    loc,
                                    "E_SCRIPT_DIV_ZERO",
                                    "integer division by zero",
                                    &[],
                                ));
                            }
                            int_div(a, b)
                        }
                        _ => {
                            if b == 0 {
                                return Err(self.make_fault(
                                    loc,
                                    "E_SCRIPT_DIV_ZERO",
                                    "integer modulo by zero",
                                    &[],
                                ));
                            }
                            int_mod(a, b)
                        }
                    };
                    self.stack.push(Value::Int(r));
                }
                Instr::AddFloat | Instr::SubFloat | Instr::MulFloat | Instr::DivFloat => {
                    let b = pop_float(&mut self.stack);
                    let a = pop_float(&mut self.stack);
                    let r = match instr {
                        Instr::AddFloat => a + b,
                        Instr::SubFloat => a - b,
                        Instr::MulFloat => a * b,
                        _ => {
                            if b == 0.0 {
                                return Err(self.make_fault(
                                    loc,
                                    "E_SCRIPT_DIV_ZERO",
                                    "float division by zero",
                                    &[],
                                ));
                            }
                            a / b
                        }
                    };
                    if !r.is_finite() {
                        return Err(self.make_fault(
                            loc,
                            "E_SCRIPT_NUM",
                            "non-finite float result",
                            &[],
                        ));
                    }
                    self.stack.push(Value::Float(r));
                }
                Instr::LtInt | Instr::LeInt | Instr::GtInt | Instr::GeInt => {
                    let b = pop_int(&mut self.stack);
                    let a = pop_int(&mut self.stack);
                    let r = match instr {
                        Instr::LtInt => a < b,
                        Instr::LeInt => a <= b,
                        Instr::GtInt => a > b,
                        _ => a >= b,
                    };
                    self.stack.push(Value::Bool(r));
                }
                Instr::LtFloat | Instr::LeFloat | Instr::GtFloat | Instr::GeFloat => {
                    let b = pop_float(&mut self.stack);
                    let a = pop_float(&mut self.stack);
                    let r = match instr {
                        Instr::LtFloat => a < b,
                        Instr::LeFloat => a <= b,
                        Instr::GtFloat => a > b,
                        _ => a >= b,
                    };
                    self.stack.push(Value::Bool(r));
                }
                Instr::EqInt | Instr::NeInt => {
                    let b = pop_int(&mut self.stack);
                    let a = pop_int(&mut self.stack);
                    self.stack
                        .push(Value::Bool(if matches!(instr, Instr::EqInt) {
                            a == b
                        } else {
                            a != b
                        }));
                }
                Instr::EqFloat | Instr::NeFloat => {
                    let b = pop_float(&mut self.stack);
                    let a = pop_float(&mut self.stack);
                    self.stack
                        .push(Value::Bool(if matches!(instr, Instr::EqFloat) {
                            a == b
                        } else {
                            a != b
                        }));
                }
                Instr::EqBool | Instr::NeBool => {
                    let b = pop_bool(&mut self.stack);
                    let a = pop_bool(&mut self.stack);
                    self.stack
                        .push(Value::Bool(if matches!(instr, Instr::EqBool) {
                            a == b
                        } else {
                            a != b
                        }));
                }
                Instr::EqStr | Instr::NeStr => {
                    let b = pop_string(&mut self.stack);
                    let a = pop_string(&mut self.stack);
                    self.stack
                        .push(Value::Bool(if matches!(instr, Instr::EqStr) {
                            a == b
                        } else {
                            a != b
                        }));
                }
                Instr::Jmp(target) => {
                    self.frames.last_mut().unwrap().pc = target as usize;
                }
                Instr::JmpIfFalse(target) => {
                    let cond = pop_bool(&mut self.stack);
                    if !cond {
                        self.frames.last_mut().unwrap().pc = target as usize;
                    }
                }
                Instr::JmpIfTrue(target) => {
                    let cond = pop_bool(&mut self.stack);
                    if cond {
                        self.frames.last_mut().unwrap().pc = target as usize;
                    }
                }
                Instr::CallFn(target) => {
                    let Some(fn_info) = self.script.functions.get(target as usize) else {
                        return Err(self.make_fault(
                            loc,
                            "E_SCRIPT_CALL",
                            "invalid function target",
                            &[],
                        ));
                    };
                    let nargs = fn_info.params.len();
                    let entry = fn_info.entry;
                    if self.frames.len() >= MAX_CALL_DEPTH {
                        return Err(self.make_fault(
                            loc,
                            "E_SCRIPT_DEPTH",
                            "call depth exceeded 32 frames",
                            &[],
                        ));
                    }
                    let mut args: Vec<Value> = Vec::with_capacity(nargs);
                    for _ in 0..nargs {
                        args.push(self.stack.pop().unwrap_or(Value::Int(0)));
                    }
                    args.reverse();
                    let mut locals: [Value; MAX_LOCALS] = core::array::from_fn(|_| Value::Int(0));
                    for (slot, value) in locals.iter_mut().zip(args) {
                        *slot = value;
                    }
                    let base = self.stack.len();
                    self.frames.push(Frame {
                        fn_idx: target as usize,
                        pc: entry,
                        locals,
                        stack_base: base,
                        call_loc: loc,
                        call_path: self.current_path,
                    });
                }
                Instr::CallBuiltin(builtin) => {
                    let spec = crate::BUILTINS.iter().find(|b| b.func == builtin).unwrap();
                    let nargs = spec.params.len();
                    let ret = spec.ret;
                    let mut args: Vec<Value> = Vec::with_capacity(nargs);
                    for _ in 0..nargs {
                        args.push(self.stack.pop().unwrap_or(Value::Int(0)));
                    }
                    args.reverse();
                    match self.exec_builtin(builtin, &args, loc) {
                        Ok(v) => {
                            if ret != Type::Void {
                                self.stack.push(v);
                            }
                        }
                        Err((code, msg)) => {
                            return Err(self.make_fault(loc, code, msg, &[]));
                        }
                    }
                }
                Instr::CallHost(func) => {
                    let spec = lookup_host_spec(func);
                    let nargs = spec.params.len();
                    let ret = spec.ret;
                    let mut args: Vec<Value> = Vec::with_capacity(nargs);
                    for _ in 0..nargs {
                        args.push(self.stack.pop().unwrap_or(Value::Int(0)));
                    }
                    args.reverse();
                    match host.call(func, &args) {
                        Ok(v) => {
                            if ret != Type::Void {
                                self.stack.push(v);
                            }
                        }
                        Err(fault) => {
                            return Err(self.make_fault(loc, fault.code, fault.message, &[]));
                        }
                    }
                }
                Instr::Return => {
                    let frame = self.frames.pop().unwrap();
                    let ret = self.script.functions[frame.fn_idx].ret;
                    let value = if ret != Type::Void {
                        self.stack.pop().unwrap_or(Value::Int(0))
                    } else {
                        Value::Bool(false)
                    };
                    self.stack.truncate(frame.stack_base);
                    if self.frames.is_empty() {
                        return Ok(());
                    }
                    if ret != Type::Void {
                        self.stack.push(value);
                    }
                }
            }
        }
    }

    fn exec_builtin(
        &self,
        builtin: Builtin,
        args: &[Value],
        _loc: Loc,
    ) -> Result<Value, (&'static str, &'static str)> {
        let int = |i: usize| args.get(i).and_then(|v| v.as_int()).unwrap_or(0);
        let float = |i: usize| args.get(i).and_then(|v| v.as_float()).unwrap_or(0.0);
        Ok(match builtin {
            Builtin::ToFloat => Value::Float(int(0) as f32),
            Builtin::ToString => Value::String(int(0).to_string()),
            Builtin::ToInt => {
                let f = float(0);
                let t = f.trunc();
                if !t.is_finite() || t < -2_147_483_648.0 || t >= 2_147_483_648.0 {
                    return Err(("E_SCRIPT_NUM", "to_int value out of i32 range"));
                }
                Value::Int(t as i32)
            }
            Builtin::IAbs => Value::Int(int(0).wrapping_abs()),
            Builtin::FAbs => Value::Float(float(0).abs()),
            Builtin::IMin => Value::Int(int(0).min(int(1))),
            Builtin::IMax => Value::Int(int(0).max(int(1))),
            Builtin::FMin => Value::Float(if float(0) <= float(1) {
                float(0)
            } else {
                float(1)
            }),
            Builtin::FMax => Value::Float(if float(0) >= float(1) {
                float(0)
            } else {
                float(1)
            }),
            Builtin::Sqrt => {
                let f = float(0);
                if f < 0.0 {
                    return Err(("E_SCRIPT_NUM", "sqrt of negative float"));
                }
                let r = f.sqrt();
                if !r.is_finite() {
                    return Err(("E_SCRIPT_NUM", "non-finite sqrt result"));
                }
                Value::Float(r)
            }
            Builtin::Floor => Value::Float(float(0).floor()),
            Builtin::Ceil => Value::Float(float(0).ceil()),
        })
    }
}

fn lookup_host_spec(func: HostFn) -> &'static crate::HostSpec {
    crate::HOST_FUNCS.iter().find(|h| h.func == func).unwrap()
}

fn pop_int(stack: &mut Vec<Value>) -> i32 {
    stack.pop().and_then(|v| v.as_int()).unwrap_or(0)
}

fn pop_float(stack: &mut Vec<Value>) -> f32 {
    stack.pop().and_then(|v| v.as_float()).unwrap_or(0.0)
}

fn pop_bool(stack: &mut Vec<Value>) -> bool {
    stack.pop().and_then(|v| v.as_bool()).unwrap_or(false)
}

fn pop_string(stack: &mut Vec<Value>) -> String {
    match stack.pop() {
        Some(Value::String(s)) => s,
        _ => String::new(),
    }
}

/// Helper for host implementations: extract the function's signature from
/// the fixed tables.
pub fn host_params(func: HostFn) -> &'static [Type] {
    lookup_host_spec(func).params
}

pub use crate::lookup_host as _lookup_host; // keep import used in doc contexts
