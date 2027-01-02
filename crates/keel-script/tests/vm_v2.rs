//! Script VM/content v2 compiler, limit boundary, multi-script, entity-var and
//! transient API signature tests (docs/SCRIPTING.md v2, docs/TESTING.md §6.3).

use keel_script::{
    compile, compile_package, Hook, Host, HostFault, HostFn, ScriptSource, ScriptVersion, Value, Vm,
};

struct MockHost;

impl Host for MockHost {
    fn call(&mut self, _func: HostFn, _args: &[Value]) -> Result<Value, HostFault> {
        Ok(Value::Int(0))
    }
}

fn v2(
    files: &[(&str, &str)],
) -> Result<keel_script::CompiledScript, Vec<keel_script::ScriptError>> {
    let sources: Vec<ScriptSource<'_>> = files
        .iter()
        .map(|(path, src)| ScriptSource {
            path,
            bytes: src.as_bytes(),
        })
        .collect();
    compile_package(&sources, ScriptVersion::V2)
}

fn compile_v2_ok(files: &[(&str, &str)]) -> keel_script::CompiledScript {
    match v2(files) {
        Ok(c) => c,
        Err(errs) => panic!(
            "v2 compile failed: {}",
            errs.iter()
                .map(|e| e.to_string())
                .collect::<Vec<_>>()
                .join("; ")
        ),
    }
}

fn compile_v2_err(files: &[(&str, &str)]) -> keel_script::ScriptError {
    match v2(files) {
        Ok(_) => panic!("expected compile error"),
        Err(mut errs) => errs.remove(0),
    }
}

#[test]
fn v2_multi_script_flat_namespace_compiles_in_declaration_order_and_runs() {
    let b = "kiln-script 2\n\
fn on_tick(tick: int) {\n\
    if tick == 1 {\n\
        total = helper(4) + 3;\n\
    }\n\
}\n";
    let a = "kiln-script 2\n\
global total: int = 0;\n\
fn helper(v: int) -> int {\n\
    return v * 2;\n\
}\n";
    // Hooks, globals and callees may live in any listed file; b is listed
    // first and calls a function declared in a later file.
    let compiled = compile_v2_ok(&[("scripts/first.ks", b), ("scripts/second.ks", a)]);
    assert_eq!(compiled.functions.len(), 2);
    assert_eq!(compiled.globals.len(), 1);
    assert_eq!(
        compiled.paths,
        vec!["scripts/first.ks", "scripts/second.ks"]
    );
    let mut vm = Vm::new(compiled);
    vm.set_fuel(1000);
    vm.call_hook(Hook::Tick, &[Value::Int(1)], 1, &mut MockHost)
        .expect("tick");
    assert_eq!(vm.globals(), &[Value::Int(11)]);
}

#[test]
fn v2_duplicate_top_level_names_name_both_files_and_locations() {
    let a = "kiln-script 2\nglobal shared: int = 1;\nfn dup() {\n}\n";
    let b = "kiln-script 2\n\nfn dup() {\n}\n";
    let e = compile_v2_err(&[("scripts/a.ks", a), ("scripts/b.ks", b)]);
    assert_eq!(e.code, "E_SCRIPT_DUP");
    assert_eq!(e.path, "scripts/b.ks");
    assert_eq!((e.line, e.col), (3, 4));
    assert!(e.message.contains("scripts/a.ks:3:4"), "{}", e.message);
    assert!(e.message.contains("scripts/b.ks:3:4"), "{}", e.message);

    let c = "kiln-script 2\nglobal shared: int = 2;\n";
    let e = compile_v2_err(&[("scripts/a.ks", a), ("scripts/b.ks", c)]);
    assert_eq!(e.code, "E_SCRIPT_DUP");
    assert_eq!(e.path, "scripts/b.ks");
    assert_eq!((e.line, e.col), (2, 8));
    assert!(e.message.contains("scripts/a.ks:2:8"), "{}", e.message);
    assert!(e.message.contains("scripts/b.ks:2:8"), "{}", e.message);

    // A global and a function share one namespace across files.
    let d = "kiln-script 2\nfn shared() {\n}\n";
    let e = compile_v2_err(&[("scripts/a.ks", a), ("scripts/b.ks", d)]);
    assert_eq!(e.code, "E_SCRIPT_DUP");
    assert!(e.message.contains("scripts/a.ks:2:8"));
    assert!(e.message.contains("scripts/b.ks:2:4"));
}

#[test]
fn v2_compile_error_reports_the_real_file_line_and_column() {
    let a = "kiln-script 2\nfn ok() {\n}\n";
    let b = "kiln-script 2\nfn bad() {\n    let x: int = \"a\";\n}\n";
    let e = compile_v2_err(&[("scripts/a.ks", a), ("scripts/b.ks", b)]);
    assert_eq!(e.code, "E_SCRIPT_TYPE");
    assert_eq!(e.path, "scripts/b.ks");
    assert_eq!((e.line, e.col), (3, 18));

    let e = compile_v2_err(&[("scripts/a.ks", "kiln-script 1\nfn ok() {\n}\n")]);
    assert_eq!(e.code, "E_SCRIPT_HEADER");
    assert_eq!(e.path, "scripts/a.ks");
    assert_eq!((e.line, e.col), (1, 1));
}

#[test]
fn v2_to_string_and_new_host_signatures_compile_only_in_version_2() {
    let src = "kiln-script 2\n\
global msg: string = \"\";\n\
global out: int = 0;\n\
fn on_tick(tick: int) {\n\
    msg = to_string(-2147483647 - 1);\n\
    let h: int = entity.find(\"x\");\n\
    entity.set_int(h, 0, 1);\n\
    entity.set_float(h, 3, 0.5);\n\
    out = entity.get_int(h, 0) + to_int(entity.get_float(h, 3));\n\
    h = entity.spawn(\"scout\", 1.0, 2.0, 10, 0.3, true);\n\
    let t: bool = entity.is_transient(h);\n\
    entity.despawn(h);\n\
    if t {\n\
        out = out + 1;\n\
    }\n\
}\n";
    let compiled = compile_v2_ok(&[("scripts/main.ks", src)]);
    assert_eq!(compiled.version, ScriptVersion::V2);
    let mut vm = Vm::new(compiled);
    vm.set_fuel(1000);
    vm.call_hook(Hook::Tick, &[Value::Int(1)], 1, &mut MockHost)
        .expect("tick");
    assert_eq!(vm.globals()[0], Value::String("-2147483648".into()));

    // to_string is v2-only; v1 reports undefined.
    let v1 = "kiln-script 1\nfn on_start() {\n    let s: string = to_string(1);\n}\n";
    let e = compile("scripts/v1.ks", v1.as_bytes()).unwrap_err();
    assert_eq!(e.code, "E_SCRIPT_UNDEFINED");
    // New entity host functions are v2-only.
    let v1 =
        "kiln-script 1\nfn on_start() {\n    entity.spawn(\"a\", 1.0, 1.0, 1, 0.2, true);\n}\n";
    let e = compile("scripts/v1.ks", v1.as_bytes()).unwrap_err();
    assert_eq!(e.code, "E_SCRIPT_UNDEFINED");
}

#[test]
fn v2_function_and_global_limit_boundaries() {
    let mut ok = String::from("kiln-script 2\n");
    for i in 0..256 {
        ok.push_str(&format!("fn f{i}() {{\n}}\n"));
    }
    assert!(v2(&[("scripts/l.ks", &ok)]).is_ok());
    let over = format!("{ok}fn f256() {{\n}}\n");
    let e = compile_v2_err(&[("scripts/l.ks", &over)]);
    assert_eq!(e.code, "E_SCRIPT_LIMIT");
    assert_eq!(e.path, "scripts/l.ks");

    let mut ok = String::from("kiln-script 2\n");
    for i in 0..512 {
        ok.push_str(&format!("global g{i}: int = 0;\n"));
    }
    assert!(v2(&[("scripts/l.ks", &ok)]).is_ok());
    let over = format!("{ok}global g512: int = 0;\n");
    let e = compile_v2_err(&[("scripts/l.ks", &over)]);
    assert_eq!(e.code, "E_SCRIPT_LIMIT");

    // Version 1 limits stay frozen (64 functions / 128 globals).
    let mut v1 = String::from("kiln-script 1\n");
    for i in 0..64 {
        v1.push_str(&format!("fn f{i}() {{\n}}\n"));
    }
    assert!(compile("scripts/v1.ks", v1.as_bytes()).is_ok());
    v1.push_str("fn f64() {\n}\n");
    assert_eq!(
        compile("scripts/v1.ks", v1.as_bytes()).unwrap_err().code,
        "E_SCRIPT_LIMIT"
    );
    let mut v1g = String::from("kiln-script 1\n");
    for i in 0..128 {
        v1g.push_str(&format!("global g{i}: int = 0;\n"));
    }
    assert!(compile("scripts/v1.ks", v1g.as_bytes()).is_ok());
    v1g.push_str("global g128: int = 0;\n");
    assert_eq!(
        compile("scripts/v1.ks", v1g.as_bytes()).unwrap_err().code,
        "E_SCRIPT_LIMIT"
    );
}

fn padded_source(header: &str, total: usize) -> String {
    let prefix = format!("{header}\n");
    let mut s = String::from(&prefix);
    // A single comment line fills the file to the exact size.
    let remaining = total - prefix.len();
    s.push_str("//");
    s.push_str(&"x".repeat(remaining - 3));
    s.push('\n');
    assert_eq!(s.len(), total);
    s
}

#[test]
fn v2_source_file_size_boundaries() {
    let ok = padded_source("kiln-script 2", 512 * 1024);
    assert!(v2(&[("scripts/big.ks", &ok)]).is_ok());
    let over = padded_source("kiln-script 2", 512 * 1024 + 1);
    let e = compile_v2_err(&[("scripts/big.ks", &over)]);
    assert_eq!(e.code, "E_SCRIPT_LIMIT");
    assert_eq!(e.path, "scripts/big.ks");

    let ok_v1 = padded_source("kiln-script 1", 256 * 1024);
    assert!(compile("scripts/big.ks", ok_v1.as_bytes()).is_ok());
    let over_v1 = padded_source("kiln-script 1", 256 * 1024 + 1);
    assert_eq!(
        compile("scripts/big.ks", over_v1.as_bytes())
            .unwrap_err()
            .code,
        "E_SCRIPT_LIMIT"
    );
}

#[test]
fn v2_string_literal_pool_boundaries() {
    let lit = "a".repeat(256);
    let mut src = String::from("kiln-script 2\nglobal s: string = \"\";\nfn fill() {\n");
    for _ in 0..1024 {
        src.push_str(&format!("    s = \"{lit}\";\n"));
    }
    src.push_str("}\n");
    assert!(v2(&[("scripts/lit.ks", &src)]).is_ok());

    let mut over = String::from("kiln-script 2\nglobal s: string = \"\";\nfn fill() {\n");
    for _ in 0..1024 {
        over.push_str(&format!("    s = \"{lit}\";\n"));
    }
    over.push_str("    s = \"b\";\n}\n");
    let e = compile_v2_err(&[("scripts/lit.ks", &over)]);
    assert_eq!(e.code, "E_SCRIPT_LIMIT");
}

#[test]
fn v2_bytecode_instruction_limit_boundaries() {
    // Each `x=` + k unary minuses + `x;` statement emits k+2 instructions and
    // costs k+4 source bytes; n=6000 keeps the source under 512 KiB.
    fn program(total_instr: usize) -> String {
        let n = 6000usize;
        let sum_k = total_instr - 1 - 2 * n;
        let base = sum_k / n;
        let extra = sum_k % n;
        let mut src = String::from("kiln-script 2\nglobal x: int = 0;\nfn spin() {\n");
        for i in 0..n {
            let k = base + usize::from(i < extra);
            src.push_str("    x=");
            for _ in 0..k {
                src.push('-');
            }
            src.push_str("x;\n");
        }
        src.push_str("}\n");
        src
    }

    let ok = program(262_144);
    assert!(ok.len() < 512 * 1024);
    assert!(v2(&[("scripts/bc.ks", &ok)]).is_ok());
    let over = program(262_145);
    let e = compile_v2_err(&[("scripts/bc.ks", &over)]);
    assert_eq!(e.code, "E_SCRIPT_LIMIT");
}

#[test]
fn v2_vm_memory_limit_boundaries_are_independent_of_string_pool() {
    // Memory = literal_bytes + 16*(globals+32*16+64) + 256*(string_globals+32*max_string_locals+64).
    // With 512 string globals and 16 string locals the fixed part is 295936
    // bytes; 892 * 256-byte literals = 228352 -> exactly 524288 bytes.
    fn program(extra_literal: bool) -> String {
        let mut s = String::from("kiln-script 2\n");
        for i in 0..512 {
            s.push_str(&format!("global g{i}: string = \"\";\n"));
        }
        s.push_str("fn fill(a0: string, a1: string, a2: string, a3: string, a4: string, a5: string, a6: string, a7: string) {\n");
        for i in 0..8 {
            s.push_str(&format!("    let l{i}: string = \"\";\n"));
        }
        let lit = "z".repeat(256);
        for _ in 0..892 {
            s.push_str(&format!("    g0 = \"{lit}\";\n"));
        }
        if extra_literal {
            s.push_str("    g0 = \"q\";\n");
        }
        s.push_str("}\n");
        s
    }
    assert!(v2(&[("scripts/mem.ks", &program(false))]).is_ok());
    let e = compile_v2_err(&[("scripts/mem.ks", &program(true))]);
    assert_eq!(e.code, "E_SCRIPT_LIMIT");
}

#[test]
fn v2_hud_field_and_sprite_are_version_2_only() {
    let src =
        "kiln-script 2\nfn on_start() {\n    hud.field(0, \"87\");\n    hud.sprite(0, 1);\n}\n";
    let compiled = compile_v2_ok(&[("scripts/hud.ks", src)]);
    struct Rec(Vec<HostFn>);
    impl Host for Rec {
        fn call(&mut self, f: HostFn, _args: &[Value]) -> Result<Value, HostFault> {
            self.0.push(f);
            Ok(Value::Bool(true))
        }
    }
    let mut vm = Vm::new(compiled);
    vm.set_fuel(1000);
    let mut rec = Rec(Vec::new());
    vm.call_hook(Hook::Start, &[], 0, &mut rec).expect("start");
    assert_eq!(rec.0, vec![HostFn::HudField, HostFn::HudSprite]);

    let v1src = "kiln-script 1\nfn on_start() {\n    hud.field(0, \"87\");\n}\n";
    let errs = compile_package(
        &[ScriptSource {
            path: "hud.ks",
            bytes: v1src.as_bytes(),
        }],
        ScriptVersion::V1,
    )
    .unwrap_err();
    assert_eq!(errs[0].code, "E_SCRIPT_UNDEFINED");
    assert_eq!(errs[0].line, 3);
    assert!(errs[0].message.contains("hud.field"), "{}", errs[0].message);
}
