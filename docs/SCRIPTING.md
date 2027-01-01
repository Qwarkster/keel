# Keel script language and host API — version 2

This document is the normative specification of the Keel scripting language
(`.ks`) and its deterministic host API. It is implemented by
`crates/keel-script` (compiler and bounded stack VM) and driven by the engine
core. The content formats are specified in `docs/FORMATS.md` v2; the headless
replay, state hash, wasm ABI and golden-hash contracts are specified in
`docs/TESTING.md` v2.

Version 2 adds multi-script flat-namespace packages (`[scripts]` in the
manifest), raised compile/runtime limits, per-entity int/float variables,
transient script-spawned entities, content-declared screens with HUD
field/sprite slots, and the `to_string` builtin. Version 1 packages
(`kiln-manifest 1` with `kiln-script 1` files) keep the v1 rules and limits
unchanged and stay valid until migrated (DR-004). Where a rule differs by
package version, both are stated; `kiln-manifest 2` packages always use the
version 2 rules.

All game-specific rules — player tuning, weapons/hitscan, enemies, doors,
keys, triggers, pickups, HUD/menu flow, win/lose — are written in `.ks`
scripts. Engine crates contain only the generic systems exposed below
(plan §3.4).

License: this document and example `.ks` files are MIT OR Apache-2.0.

## 1. Execution model and sandbox

- A version 2 package lists one or more script files in the manifest
  `[scripts]` table (`docs/FORMATS.md` §3.7). All listed files are compiled in
  declaration order into exactly one program with a **flat namespace**: every
  top-level function and global shares one namespace across all files, hooks
  and level `script=` handlers may live in any listed file, and limits apply
  to the combined program. A version 1 package has exactly one entry script,
  named by `game.kiln`'s `entry_script`; its `kiln-script 1` file is compiled
  alone. There is no `import`, module loader, filesystem, network, wall-clock,
  environment or random-number API other than the deterministic `rng`
  namespace below; script files cannot reference each other by file name.
- The VM is a deterministic, statically typed stack machine. Compilation
  produces bytecode; the runtime has no dynamic heap, no garbage collector and
  no unbounded allocation. Memory is fixed: globals, call frames, operand
  stack and the string literal pool all have hard limits (§10).
- The only time concept is the simulation tick (`on_tick(tick)` receives the
  1-based integer tick index) and the fixed 60 Hz step rate in `game.kiln`.
- Execution is bounded by a per-tick instruction budget (`script_fuel`, default
  `100000`, §10). Exceeding the budget is a deterministic runtime fault; it is
  not possible to hang the host with a script loop.
- Runtime faults and compile errors always carry a source location
  `path:line:column` (§11). A runtime fault stops the simulation; the script
  never sees host clock, locale or OS state.
- Script code never touches memory pointers, file handles or OS calls. All
  interaction with the engine is through the namespaces in §8.
- Game state relevant to future simulation (globals, player, doors, entities,
  triggers, RNG, HUD timers) is serialized for the state hash exactly as
  specified in `docs/TESTING.md` §5.

## 2. Source files and lexical structure

### 2.1 Header and encoding

- A script file is UTF-8 without a byte-order mark, uses LF line endings (CR
  before LF accepted and ignored), has a final newline, and is at most
  512 KiB in a version 2 package (256 KiB in a version 1 package). Byte
  offsets are not used; line and column are 1-based positions of Unicode
  scalar values.
- The first line must be exactly `kiln-script 2` in a version 2 package
  (`kiln-script 1` in a version 1 package), with no leading/trailing spaces.
  Any other first line, or a header version that does not match the package
  version, is `E_SCRIPT_HEADER` at `1:1` of that file.
- `//` outside a string literal starts a comment that runs to the end of the
  line. Block comments `/* ... */` do not exist.
- Whitespace is space (`0x20`), tab (`0x09`), LF and CR; it separates tokens.
- Tokens: identifiers, keywords, integer literals, float literals, string
  literals, operators/punctuation.

### 2.2 Identifiers, keywords and names

- Identifier grammar: `[A-Za-z_][A-Za-z0-9_]*`, 1 to 32 bytes, case-sensitive.
  Identifiers starting with `_` are allowed for user names.
- Keywords: `global`, `fn`, `let`, `if`, `else`, `while`, `break`, `continue`,
  `return`, `true`, `false`, `int`, `float`, `bool`, `string`, `void`.
- Reserved host namespaces: `entity`, `player`, `level`, `audio`, `hud`, `rng`.
  They may not be used as global, function, parameter or local names.
- Reserved builtin functions: `to_float`, `to_int`, `to_string`, `iabs`,
  `fabs`, `imin`, `imax`, `fmin`, `fmax`, `sqrt`, `floor`, `ceil`. They may
  not be redeclared by user functions or variables. `to_string` is new in
  version 2.
- Reserved event hook names: `on_start`, `on_level_start`, `on_tick`, `on_use`.
  They are ordinary function names whose signature is checked when defined
  (§7.4).
- An identifier can resolve only to a declared global, a parameter/local in
  scope, a user function (in call position), or a builtin/host namespace. Any
  other name is `E_SCRIPT_UNDEFINED`.

### 2.3 Literals

- Integer literal: decimal digits `[0-9]+` or hexadecimal `0x[0-9A-Fa-f]+`
  representing a value in `0..=2147483647`. There is no integer literal for
  `-2147483648`; use unary `-` on `2147483647` plus arithmetic or a global
  constant expression. A literal outside the non-negative i32 range is
  `E_SCRIPT_LEX` (an explicit leading `-` is unary minus, not part of the
  literal, so `-2147483648` is parsed as unary minus applied to `2147483648`,
  which itself is out of range; scripts needing `INT_MIN` can compute
  `-2147483647 - 1`). An integer literal immediately followed by `.` or an
  identifier character is `E_SCRIPT_LEX`.
- Float literal: `[0-9]+\.[0-9]+` with optional exponent
  `[eE][+-]?[0-9]+`, parsed as IEEE-754 binary32 with round-to-nearest-even.
  A float literal must be finite (`E_SCRIPT_LEX` if it overflows to infinity
  or underflows to a subnormal? Underflow to zero is accepted; overflow to
  infinity is `E_SCRIPT_LEX`). There is no `f` suffix; `1` is an int and
  `1.0` is a float. There is no implicit int-to-float conversion.
- Boolean literals: `true`, `false`.
- String literal: double-quoted `"..."` containing bytes `0x20..0x7E` plus the
  escapes `\"`, `\\`, `\n` (LF), `\t` (TAB). Raw newlines, tabs or control
  bytes are `E_SCRIPT_LEX`; unknown escapes are `E_SCRIPT_LEX`. The decoded
  byte length is 0..=256 (`E_SCRIPT_LEX` if longer). Strings are immutable byte
  sequences; equality is bytewise. The empty string `""` is valid (used, for
  example, to clear a HUD prompt or stop music).

### 2.4 Operators and punctuation

```text
( ) { } , ; : .
+ - * / % ! = == != < <= > >= && ||
```

`=` is assignment in statements and is not an expression operator. No other
operators (`++`, `--`, `+=`, `&`, `|`, `^`, `~`, `?:`, arrays) exist; unknown
characters are `E_SCRIPT_LEX`.

## 3. Types and values

| Type | Representation | Rules |
|---|---|---|
| `int` | signed 32-bit two's-complement integer | Arithmetic wraps modulo 2^32 (`+ - *`, unary `-`, `iabs`). Division truncates toward zero; `%` has the sign of the dividend. `/` or `%` by zero is a runtime fault (`E_SCRIPT_DIV_ZERO`); `INT_MIN / -1` wraps to `INT_MIN` and `INT_MIN % -1` is `0`. |
| `float` | IEEE-754 binary32 | Round-to-nearest-even for `+ - * /`, `sqrt`, `floor`, `ceil`. Division by zero is a runtime fault. Every arithmetic/builtin result must be finite; overflow/non-finite result is a runtime fault `E_SCRIPT_NUM`. No implicit conversions. |
| `bool` | `true`/`false` | Conditions must have type `bool` (there is no truthiness of int/float/string). `&&` and `||` short-circuit. |
| `string` | immutable byte sequence, max 256 bytes | Only `==` and `!=` are defined (bytewise). No concatenation, slicing or length builtins. In version 2 `to_string(int)` creates a decimal string value (at most 11 bytes, e.g. `"-2147483648"`); source literal pool bytes and runtime-created string values are bounded by the VM memory limit (§10). Runtime-created strings are ordinary byte values: equality is bytewise and they may be stored in globals/locals like literals. |
| `void` | no value | Function return type only; cannot declare variables/parameters of type `void`. |

- All variables are explicitly typed: globals `global name: type = const_expr;`,
  parameters `name: type`, locals `let name: type = expr;`. There are no
  arrays, structs, objects, closures, function values or user-defined types.
- `float` values are compared with IEEE comparison operators; scripts should
  compare exact integers converted to float or use explicit tolerances when
  needed. No NaN can exist because every float operation producing a
  non-finite value faults.
- `string` equality compares byte length and bytes; no ordering operators exist
  for strings.

## 4. Grammar

The complete EBNF (terminals in quotes, `EOF` end of file):

```ebnf
program        = header { top_decl } EOF ;
header         = "kiln-script" "1" ;

top_decl       = global_decl | fn_decl ;
global_decl    = "global" IDENT ":" type "=" const_expr ";" ;
fn_decl        = "fn" IDENT "(" [ param_list ] ")" [ "->" type ] block ;
param_list     = param { "," param } ;
param          = IDENT ":" type ;
type           = "int" | "float" | "bool" | "string" ;

block          = "{" { statement } "}" ;
statement      = let_stmt
               | assign_stmt
               | call_stmt
               | if_stmt
               | while_stmt
               | "break" ";"
               | "continue" ";"
               | "return" [ expr ] ";" ;
let_stmt       = "let" IDENT ":" type "=" expr ";" ;
assign_stmt    = IDENT "=" expr ";" ;
call_stmt      = call_expr ";" ;
if_stmt        = "if" expr block [ "else" ( block | if_stmt ) ] ;
while_stmt     = "while" expr block ;

expr           = logic_or ;
logic_or       = logic_and { "||" logic_and } ;
logic_and      = equality { "&&" equality } ;
equality       = comparison { ( "==" | "!=" ) comparison } ;
comparison     = additive { ( "<" | "<=" | ">" | ">=" ) additive } ;
additive       = multiplicative { ( "+" | "-" ) multiplicative } ;
multiplicative = unary { ( "*" | "/" | "%" ) unary } ;
unary          = ( "-" | "!" ) unary | primary ;
primary        = INT | FLOAT | STRING | "true" | "false"
               | IDENT
               | call_expr
               | "(" expr ")" ;
call_expr      = builtin_call | host_call ;
builtin_call   = BUILTIN "(" [ arg_list ] ")" ;
host_call      = NAMESPACE "." IDENT "(" [ arg_list ] ")" ;
arg_list       = expr { "," expr } ;
```

- `const_expr` is `expr` restricted to integer/float/bool/string literals,
  unary `-`/`!`, and binary arithmetic/comparison/logical operators applied to
  constant expressions. No identifiers, calls or host access are allowed.
  Constant expressions are evaluated at compile time with the same semantics
  and fault rules; a constant division by zero is `E_SCRIPT_CONST` and a
  non-finite float constant is `E_SCRIPT_CONST`.
- `call_stmt` accepts any `builtin_call` or `host_call`; discarding a return
  value is allowed. Any other expression used as a statement is
  `E_SCRIPT_SYNTAX`.
- `else if` is allowed through the recursive `if_stmt` branch. Braces are
  mandatory for `if`/`else`/`while` bodies.
- Empty statement `;` is not allowed; empty blocks `{ }` are allowed.
- Trailing commas in parameter/argument lists are not allowed.
- `header` is recognized by `E_SCRIPT_HEADER`; other violations of this
  grammar are `E_SCRIPT_SYNTAX` at the offending token (or at EOF if the file
  ends mid-construct).

## 5. Declarations, scopes and functions

- Global declarations appear only at top level, in any order before or after
  function declarations. Globals are initialized once, in declaration order,
  before any event hook runs. The initializer must be a `const_expr`; a
  non-constant initializer is `E_SCRIPT_CONST`. Globals are mutable and
  persist across level changes for the entire run. Maximum 512 globals in a
  version 2 package (128 in version 1); more is `E_SCRIPT_LIMIT`.
- In a version 2 package the combined program is flat-namespace: declaration
  order is `[scripts]` file declaration order, and within a file top-to-bottom.
  A duplicate top-level function or global name, including a global and a
  function with the same name, is `E_SCRIPT_DUP` reported at the later
  declaration; the diagnostic message names both files, lines and columns. A
  function may call a function declared in any listed file regardless of
  order; all top-level signatures across all files are resolved before bodies
  are compiled.
- Global names, function names, parameters and locals share one namespace for
  duplicate checks:
  - Duplicate global names, duplicate function names, or a global and function
    with the same name are `E_SCRIPT_DUP`.
  - Within a function, duplicate parameter names or a parameter/local with the
    same name as a global or another local visible from an enclosing block are
    `E_SCRIPT_DUP` (no shadowing).
  - A local declared in a block is visible from its `let` statement to the end
    of that block. Using a name before its declaration or outside its block is
    `E_SCRIPT_UNDEFINED`. Two sibling blocks may each declare the same local
    name; they are distinct bindings.
- `let` initializer is evaluated before the binding becomes visible. `let`
  without initialization is not allowed.
- Maximum 256 top-level functions in a version 2 package (64 in version 1),
  8 parameters per function, and 16 locals per function including parameters;
  expression nesting/operand stack depth must not exceed 64; bytecode must not
  exceed 262144 instructions in a version 2 package (65536 in version 1);
  string literal pool bytes must not exceed 256 KiB in a version 2 package
  (64 KiB in version 1). Violations are `E_SCRIPT_LIMIT`; all totals apply to
  the combined package program.
- Functions are top-level only, called by name, and are reentrant only through
  bounded recursion (maximum call depth 32, §10). Parameters are passed by
  value and evaluated left-to-right. Arguments must match parameter count and
  types exactly (`E_SCRIPT_CALL`, `E_SCRIPT_TYPE`).
- A function without `-> type` has return type `void`. A `return expr;` in a
  void function, a bare `return;` in a non-void function, or a returned
  expression of the wrong type is `E_SCRIPT_TYPE`/`E_SCRIPT_RETURN`.
- Every non-void function must have a `return expr;` reachable on all control
  paths. The compiler uses conservative structured flow analysis: a block
  completes normally unless it contains a `return`, a `break`, a `continue` or
  a nested statement that does not complete; an `if` without `else` always can
  complete; a `while` always can complete; `if/else` can complete only if a
  branch completes. If the function body can complete normally, emit
  `E_SCRIPT_RETURN` at the function name.
- No forward declarations are needed: functions may call functions declared
  later in the file (the compiler resolves all top-level function signatures
  before compiling bodies). Recursion is allowed and bounded at runtime.
- No local/function declaration may use a reserved namespace, builtin or
  keyword as its name (`E_SCRIPT_SYNTAX`/`E_SCRIPT_DUP`).

## 6. Statements and expressions

### 6.1 Statements

- `let name: type = expr;`: evaluates `expr`, checks its type equals `type`,
  binds it in the current block. Type mismatch is `E_SCRIPT_TYPE`.
- `name = expr;`: `name` must be a declared mutable global/local/parameter in
  scope; type must match exactly. Parameters are mutable locals. Assignment to
  an undeclared name is `E_SCRIPT_UNDEFINED`; type mismatch is
  `E_SCRIPT_TYPE`.
- `if cond block [else ...]`: `cond` must be `bool` (`E_SCRIPT_TYPE`);
  evaluate only the selected branch.
- `while cond block`: `cond` must be `bool`; execute body repeatedly.
  `break;` exits the innermost enclosing `while`; `continue;` jumps to
  re-evaluating the innermost enclosing `while` condition. A `break` or
  `continue` outside any `while` is `E_SCRIPT_CONTROL`.
- `return expr;` evaluates `expr` and returns; `return;` returns void.
- `call_stmt`: evaluate the call and discard its result (a runtime fault inside
  the call still occurs; the VM does not skip side effects of discarded
  values).

### 6.2 Expressions and operators

- Precedence from lowest to highest: `||`; `&&`; `== !=`; `< <= > >=`;
  `+ -`; `* / %`; unary `- !`; primary/call/parentheses. All binary operators
  are left-associative.
- `&&` and `||` require `bool` operands and result in `bool`; they
  short-circuit left-to-right: `a && b` does not evaluate `b` when `a` is
  `false`; `a || b` does not evaluate `b` when `a` is `true`.
- `!` requires `bool`. Unary `-` requires `int` (wrapping) or `float`.
- `+ - *`: both operands `int` (wrapping) or both `float` (binary32). `/`:
  both `int` (truncating toward zero, fault on zero) or both `float` (fault on
  zero). `%`: both `int` only (fault on zero). Mixing int and float is
  `E_SCRIPT_TYPE`.
- `== !=`: both operands of the same type among `int`, `float`, `bool`,
  `string`. `< <= > >=`: both `int` or both `float` only.
- Function calls: evaluate the callee name (must resolve) then arguments
  left-to-right, then enter the function. A call to a user function with the
  wrong number of arguments is `E_SCRIPT_CALL`; a wrong argument type is
  `E_SCRIPT_TYPE`. Host/builtin calls are statically checked against §8
  signatures; unknown namespace/function is `E_SCRIPT_UNDEFINED`, wrong arity
  is `E_SCRIPT_CALL`, wrong argument type is `E_SCRIPT_TYPE`.
- No side effects are hidden: host getters have no side effects; host
  mutators have only the effects documented in §8. Expression evaluation order
  is strictly left-to-right, including within argument lists and binary
  expressions.

## 7. Event hooks, callbacks and tick order

### 7.1 Engine hooks (fixed names)

The package program may define any subset of these top-level functions (in a
v2 package, in any listed file; a hook may be declared only once across the
program, `E_SCRIPT_DUP`). If defined, each must have the exact signature
shown; any mismatch is `E_SCRIPT_HOOK` at the function name. Undefined hooks
are simply not called.

| Hook | Signature | Called |
|---|---|---|
| `on_start` | `fn on_start()` | Once during package initialization, before the first tick. |
| `on_level_start` | `fn on_level_start(level_name: string)` | After the start level is loaded, and after every successful level change; receives the manifest `[levels]` id. |
| `on_tick` | `fn on_tick(tick: int)` | Once per simulation step, after event callbacks for that tick; receives the 1-based tick number. |
| `on_use` | `fn on_use(target_id: string)` | When the `use` action is pressed and an eligible target record is selected, before overlap callbacks. |

Hooks are ordinary functions; scripts may call them by name, and they count
against the same limits/fuel. The engine invokes them only at the points in
§7.3.

### 7.2 Player movement and look semantics

The engine performs player look and movement in every step where
`player.control_locked()` is `false`, before any script call in that step:

- Look: applies only when the package's `[meta] mouse_look` is `yes`
  (`docs/FORMATS.md` §3.3; version 1 packages always have mouse look). When
  `mouse_look = no`, mouse deltas are ignored for look: `yaw` and `pitch` are
  unchanged by look for that tick. When enabled,
  `yaw = normalize_deg(yaw + mouse_dx * turn_speed)`;
  `pitch = clamp(pitch - mouse_dy * turn_speed, -60.0, 60.0)`. Yaw is in
  `[0, 360)` degrees with `0` = east/+x, `90` = south/+y, and increases
  clockwise on the map. Pitch is degrees, positive looking up; default `0`.
  `mouse_dx`/`mouse_dy` are the input snapshot's summed deltas for the tick
  (positive dx = pointer moved right, positive dy = pointer moved down).
- Movement: forward unit vector `f = (dir_x, dir_y)` from yaw
  (`dir_x = cos(yaw)`, `dir_y = sin(yaw)`, using the engine's deterministic
  fixed-point/table math; see `docs/TESTING.md` §2); right vector
  `r = (-dir_y, dir_x)`. Let `fwd = held(move_forward) - held(move_back)` and
  `str = held(strafe_right) - held(strafe_left)` (each 0 or 1, so `fwd` and
  `str` are in `-1..=1`). Input vector `v = f*fwd + r*str`; if its length is
  greater than 1 it is normalised to length 1, otherwise it is used as is.
  Desired displacement is `v * move_speed` (tiles this tick). The player
  circle (radius `0.25`) is moved with sliding collision against solid cells
  and solid records; see §8.2/§8.3 for collision details shared with
  `entity.move`.
- Actions are derived from the manifest `[bindings]` and the input snapshot
  for the tick. `action_pressed(name)` is true only on the tick where the
  action transitions from up to down (including the first tick a key/button is
  reported down). `action_held(name)` is true on every tick it is down,
  including the pressed tick. Releasing then pressing again in a later tick
  produces another pressed tick. Unknown action names return `false` for both.
  In a version 2 package an action may be bound to several tokens: the action
  is held when any bound token is down, and pressed on a tick where any bound
  token has an up-to-down edge; the same token may feed several actions. The
  engine movement actions `move_forward`, `move_back`, `strafe_left`,
  `strafe_right` are read when bound; an unbound movement action contributes
  `0` to `fwd`/`str`.
- When `control_locked` is `true`, mouse look and movement are skipped
  entirely for that tick; action state is still available to scripts.
- Initial player state on package start: position/facing from the start
  level's `spawn`; pitch `0.0`; health `100`; ammo `0`; weapon `0` (valid
  weapon slots are `0..=7` in version 2 and `0..=1` in version 1); score `0`;
  keys empty; `control_locked` `false`; `move_speed = 0.08` tiles/tick;
  `turn_speed = 0.25` degrees per mouse count; radius `0.25`.

### 7.3 Per-tick execution order

Initialization (once, before tick 1) and the per-tick order are normative and
repeated in `docs/TESTING.md` §3:

Initialization (`tick = 0`):
1. Load and validate the pack, initialize RNG state from `manifest.seed`,
   initialize all script globals in declaration order, initialize player
   defaults, load `start_level` and instantiate its records deterministically
   in record declaration order. In version 2 also initialize HUD field slots
   (all 16 empty), sprite frame slots (all 16 `0`), the transient spawn pool
   (empty) and the next spawn sequence number (`1`).
2. Set tick fuel to `script_fuel`; call `on_start()` if defined, then
   `on_level_start(start_level_id)` if defined. Both share this budget; a
   fault is reported at tick `0`.
3. Present initial HUD/state; tick counter becomes `1` for the first step.

Per tick `t` (`1, 2, ...`):
1. **Input snapshot.** Apply replay events for tick `t` (or browser input) to
   the persistent key/mouse state, compute held/pressed actions and summed
   mouse deltas. Clear mouse delta after it is consumed by this step.
2. **Player control.** If not `control_locked`, apply look then movement as in
   §7.2 using the input snapshot. (Collision sliding resolves against the
   current level state.)
3. **Event collection.**
   - If `use` was pressed this tick, select at most one target: consider
     records of kind `door`, `key`, `item`, `entity`, `enemy`, `exit` whose
     reference point (door cell center; record center otherwise) is within
     `1.5` tiles of the player center and whose direction from the player has
     dot product `>= 0.5` with the player's forward vector `(dir_x, dir_y)`.
     In version 2 live transients participate as `entity` records with their
     current center; ordering for distance ties is the combined order of
     §8.1 (static declaration order, then transients in creation order). Pick
     the smallest center distance; ties pick the earliest record in that
     order. If a target is found, queue `on_use(id)` (with the record id, or
     `"~spawn:<n>"` for a transient) if the hook exists.
   - For every record of kind `trigger`, `key`, `item`, `exit`, `entity`,
     `enemy`, evaluate overlap with the player circle:
     - circle records overlap when center distance is `<= 0.25 + record_radius`
       (`record_radius` is `0.35` for `key`/`item`/`exit`, `radius` for
       `entity`/`enemy`); solid `entity`/`enemy` records stop movement at
       contact distance, which still counts as overlap;
     - a `trigger` overlaps when the distance from the player center to the
       trigger rectangle (clamped nearest point) is `< 0.25`.
     Each record has an `inside` flag (initially false). An overlap callback
     is queued only on a false-to-true transition of `inside` for the tick.
     For `once = yes` triggers, a `fired` flag (initially false) suppresses
     all later entries: if `fired` is true, no callback is queued; otherwise
     the entry sets `fired = true`. Records with no `script` attribute still
     maintain `inside`/`fired` state but queue no callback. Queue record
     callbacks in level declaration order after any `on_use`; in version 2
     live transients are evaluated after static records in creation order (a
     transient has no `script` callback, so it only updates `inside`).
4. **Script execution.** Set fuel to `script_fuel`, then with all calls
   sharing that budget:
   1. call `on_use(target_id)` if queued and defined;
   2. call each queued record `script(id)` in queue order, skipping an entry
      if that record was removed by an earlier call in this step; each call
      uses the function named by the record's `script` attribute;
   3. call `on_tick(t)` if defined.
5. **HUD timers.** At the end of the step (after all script calls), decrement
   `hud.message` remaining ticks by 1 (hiding at 0) and `hud.flash` remaining
   ticks by 1 (clearing at 0). A message set this tick with `ticks = 1` is
   visible for this tick's render and hidden by the next tick.
6. **Level change.** If `level.change(id)` succeeded during this step, apply
   the last successful requested id now: unload the current level and load the
   requested level; reset player position to its `spawn` center, yaw to its
   `spawn` facing, pitch to `0.0`; preserve health, ammo, weapon, score, keys,
   `control_locked`, move_speed and turn_speed; reset all level records, door
   open states, trigger `fired`/`inside` flags and all per-entity user vars;
   in version 2 clear all transient entities and reset next spawn sequence to
   `1`; preserve globals, RNG state, tick counter, audio trace and the HUD
   state (screen, message/prompt/flash, field slots, sprite slots). Then call
   `on_level_start(new_id)` if defined
   with the remaining fuel of this step (script calls in `on_level_start` can
   call `level.change`, which schedules a further change for the next tick).
   At most one level transition occurs per step.
7. **Render.** Render the post-step framebuffer for this tick; compute state
   and frame hashes as specified in `docs/TESTING.md`.
8. **Fault.** If any script call in steps 2–6 raises a runtime fault, stop
   script execution for the rest of the step, do not apply a pending level
   change, mark the simulation faulted at tick `t`, and stop stepping. No
   further ticks execute. The diagnostic includes the faulting source
   location, code, tick and call stack.

### 7.4 Record `script` callbacks

Level records of kind `trigger`, `key`, `item`, `exit`, `entity`, `enemy` may
carry `script=<fn>` as described in `docs/FORMATS.md` §4.5. The named function
must be a top-level function with signature `fn(string)` returning `void`; at
validation time, a missing name is `E_SCRIPT_HANDLE_MISSING` and a wrong
signature is `E_SCRIPT_HANDLE_SIG` (reported on the level record line). When
the record's overlap callback is queued, the VM calls that function with the
record's string id as its argument. A `door` has no `script` callback
attribute; doors are handled through `on_use` and `level.open_door`.

## 8. Host API

All host functions are deterministic and bounded. Namespace and function names
are fixed. Unless stated otherwise, a host function with an invalid string
argument returns `false`/`0`/`""` as documented rather than faulting; handle
faults and numeric boundary faults are listed in §11.

### 8.1 `entity`

Entity handles (`int`, nonzero) address records of kind `entity`, `enemy`,
`item`, `key` and `exit` in the current level, plus (version 2) live transient
entities created by `entity.spawn`. Handles are deterministic and stable for
the lifetime of a level load: static records are assigned handles `1..=N` in
level record declaration order over those five kinds; in version 2, transient
handles start at `N+1` and increase by one for each successful spawn for the
rest of the level (never reused after despawn). `spawn`, `door` and `trigger`
records have no entity handles (use `level`/`on_use`). On a level change all
old handles are invalid, and in version 2 transients are cleared and the
sequence restarts at `N+1` for the new level. A removed record's handle is no
longer valid for `entity.*` calls; use `entity.find(id)` again.

Any `entity.*` call with handle `0`, a handle from a previous level, a handle
of a removed/despawned record, or any other value is a runtime fault
`E_SCRIPT_HANDLE`, except `entity.find(id)`, `entity.despawn(h)` and
`entity.is_transient(h)`, which treat unknown/stale handles as "not found" /
`false` as documented below and never fault for the handle value.

| Signature | Semantics |
|---|---|
| `entity.find(id: string) -> int` | Handle for the current (unremoved) record with that record id, or `0` if absent/removed/not an entity-kind record. In version 2 a transient is found by its generated id `"~spawn:<n>"` (for example `"~spawn:3"`). Accepts arbitrary strings (bounded by the string length limit). |
| `entity.count() -> int` | Number of current entity-kind records (including dead but not removed once; removed records are gone). In version 2 this is static unremoved entity-kind records plus live (not yet despawned) transients. |
| `entity.nth(index: int) -> int` | Handle of the `index`-th current entity-kind record (0-based), or `0` if `index < 0` or `index >= count`. In version 2 the ordered list is static unremoved entity-kind records in declaration order followed by live transients in creation order. |
| `entity.id(h: int) -> string` | Record id; for a version 2 transient, its generated id `"~spawn:<n>"`. |
| `entity.kind(h: int) -> string` | One of `"entity"`, `"enemy"`, `"item"`, `"key"`, `"exit"`; a transient always returns `"entity"`. |
| `entity.alive(h: int) -> bool` | `true` iff `hp(h) > 0` and record exists. |
| `entity.x(h: int) -> float`, `entity.y(h: int) -> float` | Current center position in tiles. |
| `entity.set_pos(h: int, x: float, y: float) -> bool` | Teleport to `(x,y)` if inside `[0,width] x [0,height]` and the cell containing `(x,y)` is not solid (wall/void/closed door); returns `true` and sets position exactly (does not check record overlap), or `false` leaving position unchanged. |
| `entity.move(h: int, dx: float, dy: float) -> bool` | Attempt to move by `(dx,dy)` with forward-substep sliding collision (§8.3). Returns `true` if the requested displacement was fully applied; `false` if any component was blocked (the applied clamped/slid position still takes effect). |
| `entity.move_toward(h: int, tx: float, ty: float, distance: float) -> bool` | Move up to `distance` tiles along the straight line from the current position toward `(tx,ty)` using the same sliding collision; distance `<= 0` or already at target returns `true` without moving; returns `false` if blocked before reaching the target or the requested distance. |
| `entity.yaw(h: int) -> float`, `entity.set_yaw(h: int, deg: float) -> void` | Scripted facing in degrees; `set_yaw` normalizes to `[0,360)`. Does not affect sprite billboarding. |
| `entity.sprite(h: int) -> string` | Sprite id declared on the record. |
| `entity.frame(h: int) -> int`, `entity.set_frame(h: int, index: int) -> bool` | Current frame and frame setter; index must be in `0..frames-1` of the sprite `.ktex`; out-of-range returns `false` without change. Initial frame is `0`. |
| `entity.radius(h: int) -> float` | Collision/overlap radius from the record (`0.35` for key/item/exit, record `radius` for entity/enemy). |
| `entity.hp(h: int) -> int`, `entity.set_hp(h: int, hp: int) -> void` | Health; setter clamps to `0..=9999`. |
| `entity.damage(h: int, amount: int) -> bool` | If `amount <= 0` or already dead, returns `false` and changes nothing. Otherwise subtracts `amount` clamping at 0; returns `true` iff this call changed hp from `> 0` to `0`. |
| `entity.get_int(h: int, slot: int) -> int` | Version 2. Returns the int user variable at slot `0..=3` (initially `0`). Invalid slot (`< 0` or `> 3`) faults `E_SCRIPT_BOUNDS`. |
| `entity.set_int(h: int, slot: int, v: int) -> void` | Version 2. Stores `v` in the int user variable at slot `0..=3`. Invalid slot faults `E_SCRIPT_BOUNDS`. |
| `entity.get_float(h: int, slot: int) -> float` | Version 2. Returns the float user variable at slot `0..=3` (initially `0.0`). Invalid slot faults `E_SCRIPT_BOUNDS`. |
| `entity.set_float(h: int, slot: int, v: float) -> void` | Version 2. Stores `v` in the float user variable at slot `0..=3`; `v` must be finite (fault `E_SCRIPT_NUM` otherwise, as for any float). Invalid slot faults `E_SCRIPT_BOUNDS`. |
| `entity.spawn(sprite: string, x: float, y: float, hp: int, radius: float, solid: bool) -> int` | Version 2. Attempt to create a transient `entity` record; returns its handle, or `0` with no state change when placement/pool/argument validation fails (§8.1.2). |
| `entity.despawn(h: int) -> bool` | Version 2. Remove a live transient entity; returns `true` iff `h` was a live transient in the current level, `false` for a static record handle or any other value (never faults for the handle). |
| `entity.is_transient(h: int) -> bool` | Version 2. `true` iff `h` is a live transient handle in the current level; `false` for static handles, stale/despawned/zero handles and any other value (never faults for the handle). |

#### 8.1.1 User variables (version 2)

Every entity handle (static `entity`/`enemy`/`item`/`key`/`exit` record and
live transient) carries 4 `int` variables (slots `0..=3`) and 4 `float`
variables (slots `0..=3`), all initially `0`/`0.0`. Variables are ordinary
runtime state: they are part of the state hash (`docs/TESTING.md` §5.2),
survive across ticks for surviving entities, are removed with an entity, and
are reset to `0`/`0.0` on every level change (new level records start fresh;
transients are cleared). Invalid/stale handles fault `E_SCRIPT_HANDLE` exactly
as for other `entity.*` calls; invalid slots fault `E_SCRIPT_BOUNDS`.

#### 8.1.2 Transient entities (version 2)

A package may spawn up to **64 live transient entities per level** (live =
spawned and not yet despawned, including dead-at-0-hp ones until despawned).
`entity.spawn(sprite, x, y, hp, radius, solid)` validates in this order and
returns `0` with no state change if any check fails:

1. Pool has fewer than 64 live transients.
2. `sprite` is a sprite id declared in the manifest `[sprites]`.
3. `hp` is an integer `1..=9999`.
4. `radius` is a finite float `0.1..=1.0`.
5. `x` and `y` are finite floats inside map bounds (`0 <= x <= width`,
   `0 <= y <= height`), the cell containing `(x, y)` has
   `level.tile_kind == "floor"` (not wall, door, vault or outside), and the
   circle of radius `radius` at `(x, y)` does not overlap any solid cell
   (wall/void/closed door) or any living player or living solid entity/enemy
   circle using the collision test in `docs/TESTING.md` §3.

On success the new record has kind `entity`, generated id `"~spawn:<n>"` where
`n` is the next spawn sequence number for the level (starting at `1`, 1-based,
incremented on each successful spawn and never reused within the level), yaw
`0.0`, frame `0`, `inside = false`, `solid` as given, `radius`, `hp`, the
declared `sprite`, and zeroed user variables. The return value is its
deterministic handle (`N + n`, where `N` is the number of static entity-kind
records for the level; handles are strictly increasing and never reused within
the level). A transient behaves as an `entity` record for every host API:
`entity.*` accessors/setters, `entity.move`/`move_toward`/`set_pos`,
`entity.damage`, `level.ray_entity`, `level.line_of_sight` is unaffected by
records, player/entity collision and overlap callbacks (a transient has no
`script` callback, so overlap only maintains its `inside` flag), and
`level.close_door` blocks closing on living solid transients. `entity.count`,
`entity.nth` and `entity.find` include transients as specified in §8.1.
`level.remove` removes static records only; a transient id passed to
`level.remove` returns `false`. Transients are cleared on level change and
their handles become stale.

### 8.2 `player`

The player is always present; there is no player handle. Getters read the
current state after engine movement for this tick.

| Signature | Semantics |
|---|---|
| `player.pos_x() -> float`, `player.pos_y() -> float` | Player center in tiles. |
| `player.yaw() -> float`, `player.pitch() -> float` | Current yaw in `[0,360)`, pitch in `[-60,60]` degrees. |
| `player.dir_x() -> float`, `player.dir_y() -> float` | Current horizontal forward unit vector `(cos yaw, sin yaw)` using engine deterministic math. |
| `player.set_pos(x: float, y: float) -> bool` | Teleport player center to `(x,y)` if inside map bounds and the containing cell is not solid (wall/void/closed door); returns true/false; does not check entity overlap. |
| `player.set_facing(yaw: float, pitch: float) -> void` | Sets yaw normalized to `[0,360)` and pitch clamped to `[-60,60]`. |
| `player.health() -> int`, `player.set_health(hp: int) -> void` | Health; setter clamps to `0..=9999`. |
| `player.damage(amount: int) -> bool` | Same rule as `entity.damage`: amount `<= 0` or already dead (`health <= 0`) returns false; otherwise subtracts with floor 0 and returns true iff health transitioned from `> 0` to `0`. |
| `player.alive() -> bool` | `health() > 0`. |
| `player.ammo() -> int`, `player.set_ammo(n: int) -> void`, `player.add_ammo(delta: int) -> void` | Single ammo pool; setter clamps `0..=9999`; `add_ammo` adds then clamps `0..=9999` (negative delta allowed). In version 2 this pool remains available for compatibility; game content may keep its own ammo pools in ordinary script globals (DR-005). |
| `player.spend_ammo(n: int) -> bool` | `n < 0` returns false; `n == 0` returns true; if ammo is at least `n`, subtracts and returns true; otherwise returns false unchanged. |
| `player.weapon() -> int`, `player.set_weapon(index: int) -> bool` | Selected weapon slot `0..=7` in version 2 (`0` or `1` in version 1); initial `0`. `set_weapon` returns false without change for indices outside the valid range. The `.kui` `[weapon_overlay]` section maps slots to overlay sprites (`docs/FORMATS.md` §13.4); the engine does not assign weapon names or ammo to slots. |
| `player.score() -> int`, `player.set_score(n: int) -> void`, `player.add_score(delta: int) -> void` | Score; setter/add clamp to `0..=999999`. |
| `player.has_key(name: string) -> bool`, `player.give_key(name: string) -> bool`, `player.take_key(name: string) -> bool` | Key set operations with key name `ident` (1..=32 lowercase bytes); invalid names return false for `has_key`/`take_key`/`give_key` and do not change state. `give_key` returns true iff newly added; `take_key` returns true iff removed. Keys are stored in bytewise-sorted order. |
| `player.control_locked() -> bool`, `player.set_control_locked(locked: bool) -> void` | When locked, engine look/movement in §7.2 is skipped. |
| `player.move_speed() -> float`, `player.set_move_speed(s: float) -> bool` | Tiles per tick; default `0.08`; valid `0.0..=0.5`; invalid returns false unchanged. |
| `player.turn_speed() -> float`, `player.set_turn_speed(s: float) -> bool` | Degrees per mouse count; default `0.25`; valid `0.0..=2.0`; invalid returns false unchanged. |
| `player.action_held(name: string) -> bool`, `player.action_pressed(name: string) -> bool` | Manifest binding action state for this tick (§7.2); any action key declared in `[bindings]` is readable by name. Unknown action names return false. |

### 8.3 `level`

| Signature | Semantics |
|---|---|
| `level.name() -> string` | Current manifest `[levels]` id (for example `"room1"`). |
| `level.width() -> int`, `level.height() -> int` | Grid dimensions from the level `size`. |
| `level.change(id: string) -> bool` | If `id` is a manifest `[levels]` id, records it as the pending level change (the last successful call in a step wins) and returns true; otherwise returns false without changing any pending request. Applied at step 6 of the tick order (§7.3). |
| `level.open_door(id: string) -> bool` | If `id` is a door record, sets it open (passable) and returns true; returns true if already open; returns false for missing/non-door ids. |
| `level.close_door(id: string) -> bool` | If `id` is a door record already closed, returns true. If open, closes it only when no player or living `solid=yes` entity/enemy circle (including version 2 transients) would overlap the door cell (door cell square `[cx,cx+1]x[cy,cy+1]`; overlap if circle distance to square < radius); otherwise leaves it open and returns false. Missing/non-door returns false. |
| `level.door_open(id: string) -> bool` | True iff `id` is an existing door and currently open; false otherwise. |
| `level.door_key(id: string) -> string` | Door's `key` attribute name, or `""` if the door has no key or `id` is not a door. |
| `level.remove(id: string) -> bool` | Removes a current static record of kind `entity`, `enemy`, `item`, `key` or `exit` by record id; returns true if removed, false if absent or another kind. Removed records no longer produce overlap callbacks and their handles become invalid. A removed `exit` still leaves the cell walkable. Version 2 transients are removed only with `entity.despawn`; passing a generated transient id returns false. |
| `level.tile_kind(cx: int, cy: int) -> string` | `"void"` if `(cx,cy)` outside grid; `"wall"` for wall tiles; `"door"` for a door cell; `"floor"` otherwise (including cells under other records). |
| `level.solid_cell(cx: int, cy: int) -> bool` | True if outside grid, a wall tile, or a door cell whose door is currently closed; false for floor cells and open doors. |
| `level.ray_wall(x: float, y: float, dx: float, dy: float, max_dist: float) -> float` | Cast a ray from `(x,y)` in direction `(dx,dy)` (normalized internally; zero direction faults `E_SCRIPT_BOUNDS`; `max_dist < 0` faults) and return the smallest distance `t` in `[0,max_dist]` at which the ray hits a solid cell (wall, door closed, or outside grid), or `max_dist` if none. The origin may be inside a solid cell, in which case `t = 0.0`. |
| `level.ray_entity(x: float, y: float, dx: float, dy: float, max_dist: float) -> int` | Cast the same ray, first computing `wall_dist = ray_wall(...)`; return the handle of the nearest living `entity` or `enemy` record (excluding already dead records; version 2 includes living transients) whose circle is intersected at smallest `t` with `0 <= t <= min(max_dist, wall_dist)`, or `0` if none. Ties pick the earliest record in the combined order of §8.1 (static declaration order, then transients in creation order). Self-hits are not excluded; scripts offset origins as needed. |
| `level.line_of_sight(x0: float, y0: float, x1: float, y1: float) -> bool` | True iff the segment from `(x0,y0)` to `(x1,y1)` does not intersect any solid cell (walls/closed doors/outside grid); endpoints are allowed to touch floor/non-solid positions. Ignores records. Zero-length segment is true iff the point is not in a solid cell. |

Ray/collision routines use deterministic grid traversal and binary32 math; no
host libm is used.

### 8.4 `audio`

Audio calls append events to the deterministic per-tick audio queue; the host
drains the queue after the simulation step (browser WebAudio or headless
event trace). `audio.play` only accepts `sfx` entries; `audio.music` only
accepts `music` entries. At most 16 queued audio calls per tick are accepted;
once 16 calls have been accepted in a tick, further calls return `false`
without enqueuing.

| Signature | Semantics |
|---|---|
| `audio.play(name: string) -> bool` | If `name` is a sound bank id of kind `sfx` and the tick queue has room, enqueue a one-shot event `(tick, name, gain)` and return true; otherwise false. |
| `audio.music(name: string) -> bool` | If `name` is `""`, enqueue a stop-music event and return true. Otherwise if `name` is a bank id of kind `music` and queue has room, enqueue a start/replace-music event `(tick, name, gain)`. Unknown/wrong-kind names return false. Playing the already-current music again is allowed and emits an event (host treats it as restart). |

### 8.5 `hud`

HUD state is part of the simulation state and is serialized in the state hash
(`docs/TESTING.md` §5.2). Defaults: screen `"play"`, empty message, empty
prompt, zero flash, zero message ticks, all 16 field slots empty and all 16
sprite frame slots `0`. HUD state is preserved across level changes and reset
at package initialization.

In a version 2 package screens, field widgets and sprite widgets are declared
by the pack's `.kui` file (`docs/FORMATS.md` §13); the engine renders the active
screen only from that descriptor. In a version 1 package there is no `.kui`:
`hud.screen` accepts the fixed v1 screen set and the legacy Redoubt renderer
draws screens (`docs/HUD.md`, DR-003).

| Signature | Semantics |
|---|---|
| `hud.screen(name: string) -> bool` | Set active screen. Version 2: `name` must be a screen id declared in the pack's `.kui` (the initial screen is the required `play`); returns true if set, false (unchanged) otherwise. Version 1: `name` must be one of `"play"`, `"title"`, `"controls"`, `"credits"`, `"pause"`, `"death"`, `"win"`. The renderer draws the active screen. |
| `hud.current_screen() -> string` | Active screen id. |
| `hud.field(index: int, text: string) -> bool` | Version 2 only. If `index` is in `0..=15` and referenced by at least one `field` widget somewhere in the pack's `.kui`, and `text` is 0..=64 printable ASCII bytes (`0x20..=0x7E`), store `text` as field slot `index` (empty string clears it) and return true; otherwise return false and change nothing. Field text is display data (use `to_string` for integers). Rendering and optional `digits=`/`label` formatting follow `docs/FORMATS.md` §13.2. |
| `hud.sprite(index: int, frame: int) -> bool` | Version 2 only. If `index` is in `0..=15`, referenced by at least one `sprite` widget in the `.kui`, and `frame` is in `0..=frames-1` of that widget's sprite, store `frame` as sprite slot `index` and return true; otherwise return false and change nothing. |
| `hud.message(text: string, ticks: int) -> bool` | Show a transient message (drawn by `message` widgets on the active screen). `text` must be 1..=64 printable ASCII bytes (`0x20..=0x7E`), `ticks` must be `1..=600`; otherwise returns false unchanged. On success replaces any existing message and sets its remaining ticks to `ticks`; returns true. |
| `hud.prompt(text: string) -> bool` | Set a persistent one-line prompt (drawn by `prompt` widgets on the active screen); empty string clears it, non-empty must be 1..=64 printable ASCII bytes; returns false (unchanged) if invalid. |
| `hud.flash(ticks: int) -> bool` | Trigger/replace the damage flash drawn by `flash` widgets (only on the active screen while ticks > 0) for `ticks` in `1..=60`; returns false unchanged for invalid ticks. |

### 8.6 `rng`

The deterministic PRNG is SplitMix64. State is an unsigned 64-bit integer
initialized to `manifest.seed` at package initialization and preserved across
level changes. One call to `rng.below`, `rng.range` or `rng.unit` advances the
state by exactly one SplitMix64 output:

```text
state = state + 0x9E3779B97F4A7C15 (mod 2^64)
z = state
z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9 (mod 2^64)
z = (z ^ (z >> 27)) * 0x94D049BB133111EB (mod 2^64)
z = z ^ (z >> 31)
return z            // 64-bit unsigned result
```

| Signature | Semantics |
|---|---|
| `rng.below(n: int) -> int` | `n` must be `1..=2147483647` (otherwise runtime fault `E_SCRIPT_BOUNDS`); returns `(next_u64() % n)` as an `int` in `0..=n-1`. |
| `rng.range(lo: int, hi: int) -> int` | Requires `lo <= hi` and `hi - lo + 1 <= 2147483647` (otherwise `E_SCRIPT_BOUNDS`); returns `lo + (next_u64() % (hi - lo + 1))` — inclusive on both ends. |
| `rng.unit() -> float` | Returns `((next_u64() >> 40) as int as float) / 16777216.0`; the 24-bit integer is exactly representable in binary32, so the result is an exact binary32 in `[0, 1 - 2^-24]`. |

### 8.7 Builtin functions

| Signature | Semantics |
|---|---|
| `to_float(i: int) -> float` | Convert i32 to binary32 with round-to-nearest-even; integers with magnitude above 2^24 may round to the nearest representable binary32. |
| `to_int(f: float) -> int` | Truncates toward zero; runtime fault `E_SCRIPT_NUM` if the truncated value is `< -2147483648.0` or `>= 2147483648.0`. |
| `iabs(i: int) -> int` | Absolute value with two's-complement wrap (`iabs(-2147483648) == -2147483648`). |
| `fabs(f: float) -> float` | Absolute value. |
| `imin(a: int, b: int) -> int`, `imax(a: int, b: int) -> int` | Integer min/max. |
| `fmin(a: float, b: float) -> float`, `fmax(a: float, b: float) -> float` | Float min/max (ordinary comparison; no NaNs exist). |
| `sqrt(f: float) -> float` | Non-negative square root; negative input faults `E_SCRIPT_NUM`; result finite. |
| `floor(f: float) -> float`, `ceil(f: float) -> float` | Round toward `-inf`/`+inf`. |
| `to_string(i: int) -> string` | Version 2 only. Decimal ASCII representation of `i` with no leading zeros and a leading `-` for negative values (`0` -> `"0"`, `-2147483648` -> `"-2147483648"`); result length 1..=11 bytes. The result is an ordinary string value (bytewise equality, storable in globals/locals); deterministic and finite. |

No other builtins exist: no `sin`/`cos`/`atan2` (use player direction vectors
and host movement), no string concatenation/slicing/length/parse, no
print/log, no clock/OS calls. `to_string` is the only conversion to string and
is the intended source for numeric `hud.field` text (the `.kui` `digits=`
attribute handles zero-padding for display, `docs/FORMATS.md` §13.2).

### 8.8 Selection globals, ABI v2 and `games.json` metadata

Version 2 packages use content-declared screens and selector globals instead
of the fixed v1 menu conventions:

- **Selection global convention.** For a screen with `n > 0` menu rows, the
  script owns an ordinary `int` global named `ui_sel_<screen_id>` (for
  example `ui_sel_title`, `ui_sel_pause`, `ui_sel_chapters`, `ui_sel_win`).
  Its value names the selected row and is wrapped by
  `((sel % n) + n) % n`; absence of the global means `0`. The engine renders
  the selected row from this global and the shell reads it read-only via ABI
  v2 `keel_ui_selection` (`docs/TESTING.md` §7.1). Scripts update the global
  from input actions. The v1 globals `menu_sel`, `pause_sel`, `death_sel` and
  `win_sel` remain the v1 ABI contract only (`keel_menu_sel`,
  `keel_pause_sel`, `keel_death_sel`, `keel_win_sel`); they are not required
  or reserved in v2.
- **Wasm ABI v2.** Additive exports (`docs/TESTING.md` §7.1):
  `keel_abi_version() -> i32` returns `2`; `keel_ui_selection(screen_ptr,
  screen_len) -> i32` returns the read-only `ui_sel_<screen>` value (0 when
  absent/unknown); `keel_ui_field_ptr(index)`/`keel_ui_field_len(index)` expose
  the current text of field slot `0..=15`; `keel_ui_sprite_frame(index)` returns
  the current frame of sprite slot `0..=15` (`-1` when not declared). All v1
  exports remain (`keel_hud_screen_*`, legacy selection exports, sound-file,
  input, step, hash, framebuffer, palette, error); none changes meaning.
  Read-only accessors never mutate state, hashes or the audio queue.
- **`games.json` metadata contract.** The build emits `dist/games.json` from
  the pack's manifest and `.kui` for the accessible DOM shell; the exact JSON
  schema and derivation are normative in `docs/FORMATS.md` §14. The contract
  in brief: one object per built game sorted by `slug`, carrying `slug`,
  `title`, `tagline`, `pack` (`games/<slug>.kpak`), `abi` (`2`), `mouse_look`,
  `crosshair`, `weapon_overlay`, `screens` (id, world flag, static `texts`,
  `rows` with `label`/`action`, `bindings` flag, `host` controls) and
  `controls` (each `[bindings]` action with humanized `label` and `tokens`).
  The engine renders screens from `.kui`; the shell renders accessible overlays
  from `games.json`; both derive from the same pack data and must agree. No
  game-specific copy, screen id, control label or action tag is hard-coded in
  `crates/**` or `web/**` after migration.

## 9. Input, timing and determinism guarantees

- Scripts see only the current tick number, input actions/deltas, host state
  and their own globals. No script call can read wall-clock time, host
  randomness, environment variables, files, DOM or network.
- All host calls in a tick execute in the fixed order of §7.3; all collection
  and DOM input is reduced to the input snapshot defined in
  `docs/TESTING.md` §4 before the step.
- Same pack bytes, seed and input replay produce the exact same bytecode
  execution, state hash and frame hash on native and wasm targets. Simulation
  math avoids host libm transcendentals; the engine provides its own
  deterministic `sin`/`cos`/raycast/collision routines.
- `rng` is the only source of pseudo-randomness and every call advances it by
  exactly one SplitMix64 step.

## 10. Budgets and limits

Compile-time limits (exceeding any is `E_SCRIPT_LIMIT` unless noted). Totals
apply to the whole package program (all files in `[scripts]`, or the single
v1 entry script):

| Resource | Version 1 | Version 2 |
|---|---|---|
| Source file size | 256 KiB | 512 KiB per file |
| Top-level functions | 64 | 256 |
| Globals | 128 | 512 |
| Parameters per function | 8 | 8 (unchanged) |
| Locals per function including parameters | 16 | 16 (unchanged) |
| Expression/operand stack depth | 64 | 64 (unchanged) |
| Bytecode instructions | 65536 | 262144 |
| String literal pool | 64 KiB total; 256 bytes per literal | 256 KiB total; 256 bytes per literal |
| Constant expression depth | 64 | 64 (unchanged) |
| VM memory | 128 KiB total for globals, call frames, operand stack, string literal pool and runtime strings | 512 KiB total for the same |

Runtime limits:

| Resource | Limit | On exceed |
|---|---|---|
| Fuel per tick | `manifest.script_fuel` (default `100000`, range `1000..=1000000`) | Fault `E_SCRIPT_FUEL` |
| Fuel for initialization | One full `script_fuel` shared by `on_start` + `on_level_start` | Fault `E_SCRIPT_FUEL` at tick 0 |
| Fuel sharing | Each tick's callbacks, `on_tick`, transition `on_level_start` share one budget | Fault `E_SCRIPT_FUEL` |
| Call depth | 32 function frames including engine hooks and recursive user calls | Fault `E_SCRIPT_DEPTH` |
| VM memory | v1 128 KiB / v2 512 KiB total (compile-time bound; includes runtime-created strings) | Compile-time `E_SCRIPT_LIMIT` |
| Audio events per tick | 16 accepted calls | Further calls return `false` |
| String length | 256 bytes; `to_string` results are at most 11 bytes | Compile-time literal error; host-returned strings are bounded by pack limits |
| Entity user variables | v2: 4 int + 4 float slots per entity handle | Fault `E_SCRIPT_BOUNDS` for a slot outside `0..=3` |
| Live transient entities | v2: 64 per level | `entity.spawn` returns `0` |
| Script files per package | v1: 1; v2: 1..=32 (`docs/FORMATS.md` §3.7) | `E_MANIFEST_VALUE` |

Every bytecode instruction executed costs one unit of fuel, including calls,
returns, branches, loads/stores and host/builtin call instructions. Fuel is
not refunded. A loop that does not terminate deterministically exhausts fuel
and faults; there is no host timeout or preemption.

## 11. Diagnostics and error codes

### 11.1 Format

Compile errors are reported as:

```text
scripts/main.ks:14:9: E_SCRIPT_TYPE: expected int, found string
```

Runtime faults are reported as:

```text
scripts/main.ks:42:17: E_SCRIPT_HANDLE: invalid entity handle 0 (tick 37)
  in fn on_tick at scripts/main.ks:30:1
  in fn on_start at scripts/main.ks:5:1
```

- The first line is `path:line:column: CODE: message`; runtime faults append
  ` (tick N)`.
- Runtime faults then list the call stack from innermost caller to outermost,
  each `  in fn <name> at <path>:<line>:<column>`, using the call site of the
  function in its caller (the innermost faulting function is in the first line;
  the first stack line is its caller). `on_start`/`on_level_start`/`on_tick`
  engine entry points appear as `in fn <hook> at <path>:<line>:<column>` at
  their definition.
- Columns are 1-based Unicode scalar columns of the offending token or the
  first character of the line for end-of-input errors.
- Compile errors do not prevent collecting further independent compile errors;
  runtime faults stop the simulation at the first fault.

### 11.2 Compile-time codes

| Code | Meaning |
|---|---|
| `E_SCRIPT_HEADER` | Missing/wrong header line, or header version does not match the package version (`kiln-script 1` for v1, `kiln-script 2` for v2). |
| `E_SCRIPT_LEX` | Invalid character, literal, escape or oversized string. |
| `E_SCRIPT_SYNTAX` | Grammar violation or reserved name misuse. |
| `E_SCRIPT_TYPE` | Type mismatch in variable, expression, condition, argument or return. |
| `E_SCRIPT_UNDEFINED` | Unknown variable, function, builtin, namespace or host function. |
| `E_SCRIPT_DUP` | Duplicate global, function, parameter or local (including shadowing); in a v2 package a duplicate top-level name in or across files reports the later declaration and names both locations. |
| `E_SCRIPT_CALL` | Wrong argument count for a call. |
| `E_SCRIPT_RETURN` | Missing/incorrect return in a non-void function or bare/mismatched return. |
| `E_SCRIPT_CONTROL` | `break`/`continue` outside a `while` loop. |
| `E_SCRIPT_CONST` | Non-constant global initializer or constant evaluation fault. |
| `E_SCRIPT_LIMIT` | Compile-time limit from §10 exceeded. |
| `E_SCRIPT_HOOK` | Reserved hook defined with wrong signature. |

### 11.3 Cross-file validation codes

Reported by `kiln validate`/`kiln pack` on the level record line that names a
script function. In a version 2 package the function is resolved in the
combined flat-namespace program and may be defined in any listed file:

| Code | Meaning |
|---|---|
| `E_SCRIPT_HANDLE_MISSING` | Level record `script=<fn>` names no top-level function. |
| `E_SCRIPT_HANDLE_SIG` | Named function does not have signature `fn(string)` returning `void`. |

### 11.4 Runtime fault codes

| Code | Meaning |
|---|---|
| `E_SCRIPT_FUEL` | Instruction budget exhausted in this tick/initialization. |
| `E_SCRIPT_DEPTH` | Call depth exceeded 32 frames. |
| `E_SCRIPT_DIV_ZERO` | Integer or float division/modulo by zero. |
| `E_SCRIPT_NUM` | Non-finite float result, negative `sqrt`, or out-of-range `to_int`. |
| `E_SCRIPT_HANDLE` | Invalid/removed/despawned/stale entity handle passed to `entity.*` (except the non-faulting `entity.find`, `entity.despawn`, `entity.is_transient`). |
| `E_SCRIPT_BOUNDS` | Invalid numeric bound, direction or slot: `rng.below`/`rng.range` bounds, zero ray direction, negative `max_dist`, entity user-variable slot outside `0..=3`. |

## 12. Worked example

`content/examples/scripts/main.ks` is the normative version 1 example fixture.
It exercises every v1 hook (`on_start`, `on_level_start`, `on_tick`, `on_use`),
record callbacks, `entity.find`/`move_toward`/`frame`/`set_frame`/`damage`,
player health/ammo/keys/score/actions, `level.ray_entity`/`remove`/`change`/
door operations, `audio.play`/`music`, `hud.screen`/`message`/`flash`, and
globals. It uses only the grammar and signatures in this document and compiles
under the §10 version 1 limits. Version 2 constructs (multi-file packages,
entity vars, transient spawn/despawn, `hud.field`/`hud.sprite`, `to_string`,
content-declared screens) are specified above and covered by the v2 fixture
and native unit/golden tests landed with the VM v2 runtime
(`docs/TESTING.md` §6.3, §10).

## 13. Versioning

- Version 1 grammar, types, hooks, host signatures, budgets and serialization
  remain frozen for v1 packages. Version 2 adds host functions (`entity.
  get_int/set_int/get_float/set_float`, `entity.spawn/despawn/is_transient`,
  `hud.field/sprite`, `to_string`), raised limits, multi-script packages and
  the `.kui`/ABI v2 screen model. New keywords, operators, builtins, host
  functions, hooks or fields in future require another version bump and a
  matching `docs/TESTING.md` serialization/ABI version.
- Script files declare their version in the header: `kiln-script 1` only in a
  `kiln-manifest 1` package, `kiln-script 2` only in a `kiln-manifest 2`
  package (`docs/FORMATS.md` §1.1, §3.10).
- Manifests declare `script_fuel` and tick rate for the VM; limits and host
  API are selected by the manifest version, not by individual scripts.
