//! Keel script language: `.ks` source to bytecode compiler and deterministic,
//! sandboxed stack VM with bounded fuel and line-numbered diagnostics
//! (docs/SCRIPTING.md).

use core::fmt;

pub mod ast;
pub mod compiler;
pub mod lexer;
pub mod parser;
pub mod vm;

pub use compiler::{
    compile, compile_package, CompiledScript, HandlerStatus, Hooks, ScriptSource, ScriptVersion,
};
pub use vm::{Hook, Host, HostFault, Vm};

/// A 1-based source location.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Loc {
    pub line: u32,
    pub col: u32,
}

impl Loc {
    pub const fn new(line: u32, col: u32) -> Self {
        Self { line, col }
    }
}

/// Static script type.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Type {
    Int,
    Float,
    Bool,
    String,
    Void,
}

impl Type {
    pub fn name(self) -> &'static str {
        match self {
            Type::Int => "int",
            Type::Float => "float",
            Type::Bool => "bool",
            Type::String => "string",
            Type::Void => "void",
        }
    }

    pub fn is_scalar(self) -> bool {
        !matches!(self, Type::Void)
    }
}

/// Runtime/constant value.
#[derive(Clone, Debug, PartialEq)]
pub enum Value {
    Int(i32),
    Float(f32),
    Bool(bool),
    String(String),
}

impl Value {
    pub fn ty(&self) -> Type {
        match self {
            Value::Int(_) => Type::Int,
            Value::Float(_) => Type::Float,
            Value::Bool(_) => Type::Bool,
            Value::String(_) => Type::String,
        }
    }

    pub fn as_int(&self) -> Option<i32> {
        match self {
            Value::Int(v) => Some(*v),
            _ => None,
        }
    }

    pub fn as_float(&self) -> Option<f32> {
        match self {
            Value::Float(v) => Some(*v),
            _ => None,
        }
    }

    pub fn as_bool(&self) -> Option<bool> {
        match self {
            Value::Bool(v) => Some(*v),
            _ => None,
        }
    }

    pub fn as_str(&self) -> Option<&str> {
        match self {
            Value::String(v) => Some(v),
            _ => None,
        }
    }
}

/// Compile-time diagnostic (one line).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ScriptError {
    pub path: String,
    pub line: u32,
    pub col: u32,
    pub code: &'static str,
    pub message: String,
}

impl ScriptError {
    pub fn new(
        path: &str,
        line: u32,
        col: u32,
        code: &'static str,
        message: impl Into<String>,
    ) -> Self {
        Self {
            path: path.to_string(),
            line,
            col,
            code,
            message: message.into(),
        }
    }
}

impl fmt::Display for ScriptError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "{}:{}:{}: {}: {}",
            self.path, self.line, self.col, self.code, self.message
        )
    }
}

/// One entry in a runtime fault call stack.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct StackEntry {
    pub function: String,
    pub path: String,
    pub line: u32,
    pub col: u32,
}

/// Runtime fault with source location, tick and call stack.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct RuntimeError {
    pub path: String,
    pub line: u32,
    pub col: u32,
    pub code: &'static str,
    pub message: String,
    pub tick: u32,
    pub stack: Vec<StackEntry>,
}

impl RuntimeError {
    /// Render in docs/SCRIPTING.md §11.1 form.
    pub fn format(&self) -> String {
        let mut out = format!(
            "{}:{}:{}: {}: {} (tick {})",
            self.path, self.line, self.col, self.code, self.message, self.tick
        );
        for entry in &self.stack {
            out.push_str(&format!(
                "\n  in fn {} at {}:{}:{}",
                entry.function, entry.path, entry.line, entry.col
            ));
        }
        out
    }
}

impl fmt::Display for RuntimeError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.format())
    }
}

/// Builtin function identifiers.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Builtin {
    ToFloat,
    ToInt,
    ToString,
    IAbs,
    FAbs,
    IMin,
    IMax,
    FMin,
    FMax,
    Sqrt,
    Floor,
    Ceil,
}

pub struct BuiltinSpec {
    pub func: Builtin,
    pub name: &'static str,
    pub params: &'static [Type],
    pub ret: Type,
}

macro_rules! builtin_specs {
    ($( $variant:ident => ($name:literal, [$($p:ident),*] -> $ret:ident) ),* $(,)?) => {
        pub const BUILTINS: &[BuiltinSpec] = &[
            $(BuiltinSpec { func: Builtin::$variant, name: $name, params: &[$(Type::$p),*], ret: Type::$ret }),*
        ];
    };
}

builtin_specs! {
    ToFloat => ("to_float", [Int] -> Float),
    ToInt => ("to_int", [Float] -> Int),
    ToString => ("to_string", [Int] -> String),
    IAbs => ("iabs", [Int] -> Int),
    FAbs => ("fabs", [Float] -> Float),
    IMin => ("imin", [Int, Int] -> Int),
    IMax => ("imax", [Int, Int] -> Int),
    FMin => ("fmin", [Float, Float] -> Float),
    FMax => ("fmax", [Float, Float] -> Float),
    Sqrt => ("sqrt", [Float] -> Float),
    Floor => ("floor", [Float] -> Float),
    Ceil => ("ceil", [Float] -> Float),
}

/// Host API function identifiers.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum HostFn {
    EntityFind,
    EntityCount,
    EntityNth,
    EntityId,
    EntityKind,
    EntityAlive,
    EntityX,
    EntityY,
    EntitySetPos,
    EntityMove,
    EntityMoveToward,
    EntityYaw,
    EntitySetYaw,
    EntitySprite,
    EntityFrame,
    EntitySetFrame,
    EntityRadius,
    EntityHp,
    EntitySetHp,
    EntityDamage,
    EntityGetInt,
    EntitySetInt,
    EntityGetFloat,
    EntitySetFloat,
    EntitySpawn,
    EntityDespawn,
    EntityIsTransient,
    PlayerPosX,
    PlayerPosY,
    PlayerYaw,
    PlayerPitch,
    PlayerDirX,
    PlayerDirY,
    PlayerSetPos,
    PlayerSetFacing,
    PlayerHealth,
    PlayerSetHealth,
    PlayerDamage,
    PlayerAlive,
    PlayerAmmo,
    PlayerSetAmmo,
    PlayerAddAmmo,
    PlayerSpendAmmo,
    PlayerWeapon,
    PlayerSetWeapon,
    PlayerScore,
    PlayerSetScore,
    PlayerAddScore,
    PlayerHasKey,
    PlayerGiveKey,
    PlayerTakeKey,
    PlayerControlLocked,
    PlayerSetControlLocked,
    PlayerMoveSpeed,
    PlayerSetMoveSpeed,
    PlayerTurnSpeed,
    PlayerSetTurnSpeed,
    PlayerActionHeld,
    PlayerActionPressed,
    LevelName,
    LevelWidth,
    LevelHeight,
    LevelChange,
    LevelOpenDoor,
    LevelCloseDoor,
    LevelDoorOpen,
    LevelDoorKey,
    LevelRemove,
    LevelTileKind,
    LevelSolidCell,
    LevelRayWall,
    LevelRayEntity,
    LevelLineOfSight,
    AudioPlay,
    AudioMusic,
    HudScreen,
    HudCurrentScreen,
    HudField,
    HudSprite,
    HudMessage,
    HudPrompt,
    HudFlash,
    RngBelow,
    RngRange,
    RngUnit,
}

pub struct HostSpec {
    pub func: HostFn,
    pub ns: &'static str,
    pub name: &'static str,
    pub params: &'static [Type],
    pub ret: Type,
}

macro_rules! host_specs {
    ($( $variant:ident => ($ns:literal, $name:literal, [$($p:ident),*] -> $ret:ident) ),* $(,)?) => {
        pub const HOST_FUNCS: &[HostSpec] = &[
            $(HostSpec { func: HostFn::$variant, ns: $ns, name: $name, params: &[$(Type::$p),*], ret: Type::$ret }),*
        ];
    };
}

host_specs! {
    EntityFind => ("entity", "find", [String] -> Int),
    EntityCount => ("entity", "count", [] -> Int),
    EntityNth => ("entity", "nth", [Int] -> Int),
    EntityId => ("entity", "id", [Int] -> String),
    EntityKind => ("entity", "kind", [Int] -> String),
    EntityAlive => ("entity", "alive", [Int] -> Bool),
    EntityX => ("entity", "x", [Int] -> Float),
    EntityY => ("entity", "y", [Int] -> Float),
    EntitySetPos => ("entity", "set_pos", [Int, Float, Float] -> Bool),
    EntityMove => ("entity", "move", [Int, Float, Float] -> Bool),
    EntityMoveToward => ("entity", "move_toward", [Int, Float, Float, Float] -> Bool),
    EntityYaw => ("entity", "yaw", [Int] -> Float),
    EntitySetYaw => ("entity", "set_yaw", [Int, Float] -> Void),
    EntitySprite => ("entity", "sprite", [Int] -> String),
    EntityFrame => ("entity", "frame", [Int] -> Int),
    EntitySetFrame => ("entity", "set_frame", [Int, Int] -> Bool),
    EntityRadius => ("entity", "radius", [Int] -> Float),
    EntityHp => ("entity", "hp", [Int] -> Int),
    EntitySetHp => ("entity", "set_hp", [Int, Int] -> Void),
    EntityDamage => ("entity", "damage", [Int, Int] -> Bool),
    EntityGetInt => ("entity", "get_int", [Int, Int] -> Int),
    EntitySetInt => ("entity", "set_int", [Int, Int, Int] -> Void),
    EntityGetFloat => ("entity", "get_float", [Int, Int] -> Float),
    EntitySetFloat => ("entity", "set_float", [Int, Int, Float] -> Void),
    EntitySpawn => ("entity", "spawn", [String, Float, Float, Int, Float, Bool] -> Int),
    EntityDespawn => ("entity", "despawn", [Int] -> Bool),
    EntityIsTransient => ("entity", "is_transient", [Int] -> Bool),
    PlayerPosX => ("player", "pos_x", [] -> Float),
    PlayerPosY => ("player", "pos_y", [] -> Float),
    PlayerYaw => ("player", "yaw", [] -> Float),
    PlayerPitch => ("player", "pitch", [] -> Float),
    PlayerDirX => ("player", "dir_x", [] -> Float),
    PlayerDirY => ("player", "dir_y", [] -> Float),
    PlayerSetPos => ("player", "set_pos", [Float, Float] -> Bool),
    PlayerSetFacing => ("player", "set_facing", [Float, Float] -> Void),
    PlayerHealth => ("player", "health", [] -> Int),
    PlayerSetHealth => ("player", "set_health", [Int] -> Void),
    PlayerDamage => ("player", "damage", [Int] -> Bool),
    PlayerAlive => ("player", "alive", [] -> Bool),
    PlayerAmmo => ("player", "ammo", [] -> Int),
    PlayerSetAmmo => ("player", "set_ammo", [Int] -> Void),
    PlayerAddAmmo => ("player", "add_ammo", [Int] -> Void),
    PlayerSpendAmmo => ("player", "spend_ammo", [Int] -> Bool),
    PlayerWeapon => ("player", "weapon", [] -> Int),
    PlayerSetWeapon => ("player", "set_weapon", [Int] -> Bool),
    PlayerScore => ("player", "score", [] -> Int),
    PlayerSetScore => ("player", "set_score", [Int] -> Void),
    PlayerAddScore => ("player", "add_score", [Int] -> Void),
    PlayerHasKey => ("player", "has_key", [String] -> Bool),
    PlayerGiveKey => ("player", "give_key", [String] -> Bool),
    PlayerTakeKey => ("player", "take_key", [String] -> Bool),
    PlayerControlLocked => ("player", "control_locked", [] -> Bool),
    PlayerSetControlLocked => ("player", "set_control_locked", [Bool] -> Void),
    PlayerMoveSpeed => ("player", "move_speed", [] -> Float),
    PlayerSetMoveSpeed => ("player", "set_move_speed", [Float] -> Bool),
    PlayerTurnSpeed => ("player", "turn_speed", [] -> Float),
    PlayerSetTurnSpeed => ("player", "set_turn_speed", [Float] -> Bool),
    PlayerActionHeld => ("player", "action_held", [String] -> Bool),
    PlayerActionPressed => ("player", "action_pressed", [String] -> Bool),
    LevelName => ("level", "name", [] -> String),
    LevelWidth => ("level", "width", [] -> Int),
    LevelHeight => ("level", "height", [] -> Int),
    LevelChange => ("level", "change", [String] -> Bool),
    LevelOpenDoor => ("level", "open_door", [String] -> Bool),
    LevelCloseDoor => ("level", "close_door", [String] -> Bool),
    LevelDoorOpen => ("level", "door_open", [String] -> Bool),
    LevelDoorKey => ("level", "door_key", [String] -> String),
    LevelRemove => ("level", "remove", [String] -> Bool),
    LevelTileKind => ("level", "tile_kind", [Int, Int] -> String),
    LevelSolidCell => ("level", "solid_cell", [Int, Int] -> Bool),
    LevelRayWall => ("level", "ray_wall", [Float, Float, Float, Float, Float] -> Float),
    LevelRayEntity => ("level", "ray_entity", [Float, Float, Float, Float, Float] -> Int),
    LevelLineOfSight => ("level", "line_of_sight", [Float, Float, Float, Float] -> Bool),
    AudioPlay => ("audio", "play", [String] -> Bool),
    AudioMusic => ("audio", "music", [String] -> Bool),
    HudScreen => ("hud", "screen", [String] -> Bool),
    HudCurrentScreen => ("hud", "current_screen", [] -> String),
    HudField => ("hud", "field", [Int, String] -> Bool),
    HudSprite => ("hud", "sprite", [Int, Int] -> Bool),
    HudMessage => ("hud", "message", [String, Int] -> Bool),
    HudPrompt => ("hud", "prompt", [String] -> Bool),
    HudFlash => ("hud", "flash", [Int] -> Bool),
    RngBelow => ("rng", "below", [Int] -> Int),
    RngRange => ("rng", "range", [Int, Int] -> Int),
    RngUnit => ("rng", "unit", [] -> Float),
}

pub const RESERVED_NAMESPACES: &[&str] = &["entity", "player", "level", "audio", "hud", "rng"];

pub fn is_reserved_namespace(name: &str) -> bool {
    RESERVED_NAMESPACES.contains(&name)
}

pub fn is_builtin_name(name: &str) -> bool {
    BUILTINS.iter().any(|b| b.name == name)
}

/// Whether `name` is reserved/available as a builtin in `version`.
pub fn is_builtin_name_for(version: ScriptVersion, name: &str) -> bool {
    if name == "to_string" {
        return version == ScriptVersion::V2;
    }
    is_builtin_name(name)
}

pub fn lookup_builtin(name: &str) -> Option<&'static BuiltinSpec> {
    BUILTINS.iter().find(|b| b.name == name)
}

/// Version-aware builtin lookup (`to_string` exists only in version 2).
pub fn lookup_builtin_for(version: ScriptVersion, name: &str) -> Option<&'static BuiltinSpec> {
    if name == "to_string" && version != ScriptVersion::V2 {
        return None;
    }
    lookup_builtin(name)
}

pub fn lookup_host(ns: &str, name: &str) -> Option<&'static HostSpec> {
    HOST_FUNCS.iter().find(|h| h.ns == ns && h.name == name)
}

/// Host functions added in version 2.
pub fn is_v2_host(f: HostFn) -> bool {
    matches!(
        f,
        HostFn::EntityGetInt
            | HostFn::EntitySetInt
            | HostFn::EntityGetFloat
            | HostFn::EntitySetFloat
            | HostFn::EntitySpawn
            | HostFn::EntityDespawn
            | HostFn::EntityIsTransient
            | HostFn::HudField
            | HostFn::HudSprite
    )
}

/// Version-aware host lookup.
pub fn lookup_host_for(version: ScriptVersion, ns: &str, name: &str) -> Option<&'static HostSpec> {
    let spec = lookup_host(ns, name)?;
    if version == ScriptVersion::V1 && is_v2_host(spec.func) {
        return None;
    }
    Some(spec)
}

pub const HOOK_NAMES: &[&str] = &["on_start", "on_level_start", "on_tick", "on_use"];
