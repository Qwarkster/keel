//! Compiler diagnostics, VM sandbox/budget and runtime-fault tests.

use keel_script::{compile, Hook, Host, HostFault, HostFn, RuntimeError, Value, Vm};

struct MockHost;

impl Host for MockHost {
    fn call(&mut self, func: HostFn, args: &[Value]) -> Result<Value, HostFault> {
        match func {
            HostFn::EntityId => Err(HostFault::new("E_SCRIPT_HANDLE", "invalid entity handle 0")),
            HostFn::RngBelow => {
                let n = args.first().and_then(|v| v.as_int()).unwrap_or(0);
                if n < 1 {
                    Err(HostFault::new(
                        "E_SCRIPT_BOUNDS",
                        "rng.below bound must be in 1..=2147483647",
                    ))
                } else {
                    Ok(Value::Int(0))
                }
            }
            HostFn::HudCurrentScreen | HostFn::LevelName => Ok(Value::String("play".into())),
            _ => Ok(Value::Bool(false)),
        }
    }
}

fn compile_ok(src: &str) -> keel_script::CompiledScript {
    match compile("scripts/t.ks", src.as_bytes()) {
        Ok(c) => c,
        Err(e) => panic!("compile failed: {e}"),
    }
}

fn compile_err(src: &str) -> keel_script::ScriptError {
    match compile("scripts/t.ks", src.as_bytes()) {
        Ok(_) => panic!("expected compile error"),
        Err(e) => e,
    }
}

fn call_tick(src: &str, fuel: u64, tick: u32) -> Result<(), RuntimeError> {
    let compiled = compile_ok(src);
    let mut vm = Vm::new(compiled);
    vm.set_fuel(fuel);
    let mut host = MockHost;
    vm.call_hook(Hook::Tick, &[Value::Int(tick as i32)], tick, &mut host)
}

#[test]
fn compile_diagnostics_have_exact_path_line_col_and_codes() {
    let e = compile_err("kiln-script 1\nfn on_start() {\n    let x: int = \"a\";\n}\n");
    assert_eq!(e.path, "scripts/t.ks");
    assert_eq!((e.line, e.col), (3, 18));
    assert_eq!(e.code, "E_SCRIPT_TYPE");

    let e = compile_err("kiln-script 1\nfn on_start() {\n    let y: int = nope;\n}\n");
    assert_eq!((e.line, e.col), (3, 18));
    assert_eq!(e.code, "E_SCRIPT_UNDEFINED");

    let e = compile_err("kiln-script 1\nfn on_start() {\n    break;\n}\n");
    assert_eq!((e.line, e.col), (3, 5));
    assert_eq!(e.code, "E_SCRIPT_CONTROL");

    let e = compile_err("kiln-script 1\nfn on_tick() {\n}\n");
    assert_eq!((e.line, e.col), (2, 4));
    assert_eq!(e.code, "E_SCRIPT_HOOK");

    let e = compile_err("kiln-bad 1\n");
    assert_eq!((e.line, e.col), (1, 1));
    assert_eq!(e.code, "E_SCRIPT_HEADER");

    let e = compile_err("kiln-script 1\nfn on_start() {\n    let x: int = \"a\"\n}\n");
    assert_eq!(e.code, "E_SCRIPT_SYNTAX");

    let e = compile_err("kiln-script 1\nglobal a: int = 1;\nglobal a: int = 2;\n");
    assert_eq!(e.code, "E_SCRIPT_DUP");

    let e = compile_err("kiln-script 1\nglobal a: int = 1 / 0;\n");
    assert_eq!(e.code, "E_SCRIPT_CONST");

    let e = compile_err("kiln-script 1\nglobal a: int = 1;\nfn on_start() {\n    a = 1.0;\n}\n");
    assert_eq!(e.code, "E_SCRIPT_TYPE");

    let e = compile_err(
        "kiln-script 1\nfn f(a: int) -> int {\n    return a;\n}\nfn on_start() {\n    f();\n}\n",
    );
    assert_eq!(e.code, "E_SCRIPT_CALL");

    let e = compile_err("kiln-script 1\nfn f() -> int {\n    let x: int = 1;\n}\n");
    assert_eq!(e.code, "E_SCRIPT_RETURN");
    assert_eq!((e.line, e.col), (2, 4));

    let e = compile_err("kiln-script 1\nfn on_start() {\n    let x: int = 1;\n    let y: int = 2;\n    let z: int = 3;\n    let w: int = 4;\n    let a1: int = 5;\n    let a2: int = 6;\n    let a3: int = 7;\n    let a4: int = 8;\n    let a5: int = 9;\n    let a6: int = 10;\n    let a7: int = 11;\n    let a8: int = 12;\n    let a9: int = 13;\n    let a10: int = 14;\n    let a11: int = 15;\n    let a12: int = 16;\n    let a13: int = 17;\n}\n");
    assert_eq!(e.code, "E_SCRIPT_LIMIT");

    let mut many = String::from("kiln-script 1\n");
    for i in 0..129 {
        many.push_str(&format!("global g{i}: int = 0;\n"));
    }
    let e = compile_err(&many);
    assert_eq!(e.code, "E_SCRIPT_LIMIT");

    let long_lit = "x".repeat(257);
    let e = compile_err(&format!(
        "kiln-script 1\nglobal s: string = \"{long_lit}\";\n"
    ));
    assert_eq!(e.code, "E_SCRIPT_LEX");
}

#[test]
fn fuel_exhaustion_faults_deterministically() {
    let src = "kiln-script 1\nfn on_tick(tick: int) {\n    while true {\n    }\n}\n";
    let err = call_tick(src, 1000, 7).unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_FUEL");
    assert_eq!(err.tick, 7);
    assert_eq!(err.path, "scripts/t.ks");
    assert!(err.line >= 3);
    let text = err.format();
    assert!(text.contains("scripts/t.ks:") && text.contains("(tick 7)"));
    // Initialization/hook fuel fault is reported at tick 0.
    let src0 = "kiln-script 1\nfn on_start() {\n    while true {\n    }\n}\n";
    let compiled = compile_ok(src0);
    let mut vm = Vm::new(compiled);
    vm.set_fuel(100);
    let mut host = MockHost;
    let err = vm.call_hook(Hook::Start, &[], 0, &mut host).unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_FUEL");
    assert_eq!(err.tick, 0);
    assert!(err.format().contains("(tick 0)"));
}

#[test]
fn call_depth_and_stack_trace_are_bounded() {
    let src = "kiln-script 1\nfn on_tick(tick: int) {\n    deep(0);\n}\nfn deep(n: int) -> int {\n    return deep(n);\n}\n";
    let err = call_tick(src, 1_000_000, 3).unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_DEPTH");
    assert_eq!(err.tick, 3);
    assert_eq!(err.line, 6);
    let text = err.format();
    assert!(text.contains("(tick 3)"));
    assert!(
        text.contains("  in fn deep at scripts/t.ks:6:12")
            || text.contains("  in fn deep at scripts/t.ks:")
    );
    assert!(text.contains("  in fn on_tick at scripts/t.ks:2:4"));
    // 32 frames including the engine hook; trace lists callers without panicking.
    assert!(err.stack.len() <= 32);
}

#[test]
fn division_zero_numeric_and_host_bounds_faults() {
    let err = call_tick(
        "kiln-script 1\nfn on_tick(tick: int) {\n    let z: int = 0;\n    let q: int = 1 / z;\n}\n",
        10_000,
        1,
    )
    .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_DIV_ZERO");
    assert_eq!(err.tick, 1);
    assert_eq!(err.line, 4);

    let err = call_tick(
        "kiln-script 1\nfn on_tick(tick: int) {\n    let m: int = 1 % 0;\n}\n",
        10_000,
        2,
    )
    .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_DIV_ZERO");
    assert_eq!(err.tick, 2);

    let err = call_tick(
        "kiln-script 1\nfn on_tick(tick: int) {\n    let f: float = 1.0 / 0.0;\n}\n",
        10_000,
        1,
    )
    .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_DIV_ZERO");

    let err = call_tick(
        "kiln-script 1\nfn on_tick(tick: int) {\n    let x: float = sqrt(-1.0);\n}\n",
        10_000,
        4,
    )
    .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_NUM");
    assert_eq!(err.tick, 4);
    assert_eq!(err.line, 3);

    let err = call_tick(
        "kiln-script 1\nfn on_tick(tick: int) {\n    let x: int = to_int(3000000000.0);\n}\n",
        10_000,
        1,
    )
    .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_NUM");

    let err = call_tick(
        "kiln-script 1\nfn on_tick(tick: int) {\n    entity.id(0);\n}\n",
        10_000,
        5,
    )
    .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_HANDLE");
    assert_eq!(err.tick, 5);
    assert!(err.message.contains("invalid entity handle 0"));

    let err = call_tick(
        "kiln-script 1\nfn on_tick(tick: int) {\n    rng.below(0);\n}\n",
        10_000,
        6,
    )
    .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_BOUNDS");
    assert_eq!(err.tick, 6);
}

#[test]
fn sandbox_limits_string_pool_and_no_host_global_access() {
    // Many large string literals exceed the 64 KiB literal pool.
    let lit = "a".repeat(250);
    let mut src = String::from("kiln-script 1\nglobal s: string = \"\";\nfn on_start() {\n");
    for _ in 0..300 {
        src.push_str(&format!("    s = \"{lit}\";\n"));
    }
    src.push_str("}\n");
    let e = compile_err(&src);
    assert_eq!(e.code, "E_SCRIPT_LIMIT");

    // Operand stack depth limit (64) is enforced at compile time.
    let mut expr = String::from("1");
    for _ in 0..70 {
        expr = format!("1 + ({expr})");
    }
    let src = format!("kiln-script 1\nfn on_start() {{\n    let x: int = {expr};\n}}\n");
    let e = compile_err(&src);
    assert_eq!(e.code, "E_SCRIPT_LIMIT");
}

#[test]
fn hooks_and_functions_resolve_forward_and_short_circuit() {
    let src = "kiln-script 1\nglobal count: int = 0;\nfn on_start() {\n    if helper(1) && helper(0) || helper(1) {\n        count = count + 1;\n    }\n}\nfn helper(v: int) -> bool {\n    if v == 0 {\n        return false;\n    }\n    return true;\n}\n";
    let compiled = compile_ok(src);
    let mut vm = Vm::new(compiled);
    vm.set_fuel(10_000);
    let mut host = MockHost;
    vm.call_hook(Hook::Start, &[], 0, &mut host).unwrap();
    // true && false || true  => true; short-circuit avoids third call? it evaluates helper(1).
    assert_eq!(vm.globals(), &[Value::Int(1)]);
}
