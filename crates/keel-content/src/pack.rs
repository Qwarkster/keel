//! `.kpak` deterministic writer and validated reader.

use std::collections::BTreeMap;

use crate::diag::Diag;
use crate::hash::{crc32, hex_bytes, sha256};
use crate::util::is_path;

pub const PACK_HEADER_SIZE: u32 = 32;
pub const PACK_MAX_TOTAL: u32 = 64 * 1024 * 1024;
pub const PACK_MAX_ENTRY: u32 = 16 * 1024 * 1024;

#[derive(Clone, Debug)]
pub struct PackEntry {
    pub path: String,
    pub data: Vec<u8>,
}

#[derive(Clone, Debug)]
pub struct Pack {
    pub version: u16,
    pub entries: Vec<PackEntry>,
    pub sha256: String,
}

impl Pack {
    pub fn get(&self, path: &str) -> Option<&[u8]> {
        self.entries
            .binary_search_by(|e| e.path.as_bytes().cmp(path.as_bytes()))
            .ok()
            .map(|i| self.entries[i].data.as_slice())
    }

    pub fn map(&self) -> BTreeMap<String, Vec<u8>> {
        self.entries
            .iter()
            .map(|e| (e.path.clone(), e.data.clone()))
            .collect()
    }
}

pub fn build_pack(files: &BTreeMap<String, Vec<u8>>) -> Vec<u8> {
    build_pack_versioned(files, 1)
}

pub fn build_pack_versioned(files: &BTreeMap<String, Vec<u8>>, version: u16) -> Vec<u8> {
    let entries: Vec<(String, Vec<u8>)> =
        files.iter().map(|(k, v)| (k.clone(), v.clone())).collect();
    build_pack_sorted_version(&entries, version)
}

pub fn build_pack_sorted(entries: &[(String, Vec<u8>)]) -> Vec<u8> {
    build_pack_sorted_version(entries, 1)
}

pub fn build_pack_sorted_version(entries: &[(String, Vec<u8>)], version: u16) -> Vec<u8> {
    let mut sorted: Vec<&(String, Vec<u8>)> = entries.iter().collect();
    sorted.sort_by(|a, b| a.0.as_bytes().cmp(b.0.as_bytes()));
    let mut data = Vec::new();
    let mut index = Vec::new();
    let mut offset = PACK_HEADER_SIZE;
    for (path, payload) in &sorted {
        let entry_crc = crc32(payload);
        index.extend_from_slice(&(path.len() as u16).to_le_bytes());
        index.extend_from_slice(path.as_bytes());
        index.extend_from_slice(&offset.to_le_bytes());
        index.extend_from_slice(&(payload.len() as u32).to_le_bytes());
        index.extend_from_slice(&entry_crc.to_le_bytes());
        offset = offset.wrapping_add(payload.len() as u32);
        data.extend_from_slice(payload);
    }
    let index_offset = PACK_HEADER_SIZE + data.len() as u32;
    let index_size = index.len() as u32;
    let total_size = index_offset + index_size;
    let mut out = Vec::with_capacity(total_size as usize);
    out.extend_from_slice(b"KPAK");
    out.extend_from_slice(&version.to_le_bytes());
    out.extend_from_slice(&(PACK_HEADER_SIZE as u16).to_le_bytes());
    out.extend_from_slice(&0u32.to_le_bytes());
    out.extend_from_slice(&(sorted.len() as u32).to_le_bytes());
    out.extend_from_slice(&index_offset.to_le_bytes());
    out.extend_from_slice(&index_size.to_le_bytes());
    out.extend_from_slice(&total_size.to_le_bytes());
    out.extend_from_slice(&0u32.to_le_bytes()); // crc placeholder
    out.extend_from_slice(&data);
    out.extend_from_slice(&index);
    let crc = crc32(&out[PACK_HEADER_SIZE as usize..]);
    out[28..32].copy_from_slice(&crc.to_le_bytes());
    out
}

pub fn parse_pack(path: &str, bytes: &[u8]) -> Result<Pack, Diag> {
    let err = |code: &'static str, msg: &str| Diag::new(path, 1, 1, code, msg);
    if bytes.len() < 4 || &bytes[0..4] != b"KPAK" {
        return Err(err("E_PACK_MAGIC", "bad or missing KPAK magic"));
    }
    if bytes.len() < PACK_HEADER_SIZE as usize {
        return Err(err("E_PACK_HEADER", "pack shorter than 32-byte header"));
    }
    let u16le = |off: usize| u16::from_le_bytes([bytes[off], bytes[off + 1]]);
    let u32le = |off: usize| {
        u32::from_le_bytes([bytes[off], bytes[off + 1], bytes[off + 2], bytes[off + 3]])
    };
    let version = u16le(4);
    if version != 1 && version != 2 {
        return Err(err("E_PACK_VERSION", "unsupported pack version"));
    }
    let header_size = u16le(6);
    let flags = u32le(8);
    let entry_count = u32le(12);
    let index_offset = u32le(16);
    let index_size = u32le(20);
    let total_size = u32le(24);
    let crc = u32le(28);
    if header_size != 32 || flags != 0 {
        return Err(err("E_PACK_HEADER", "invalid header size or flags"));
    }
    if entry_count == 0 || entry_count > 1024 {
        return Err(err("E_PACK_HEADER", "entry_count out of 1..=1024"));
    }
    if total_size as usize != bytes.len() || total_size > PACK_MAX_TOTAL {
        return Err(err("E_PACK_HEADER", "total_size does not match file size"));
    }
    if index_offset < PACK_HEADER_SIZE
        || index_size as u64 + index_offset as u64 != total_size as u64
        || index_offset as usize > bytes.len()
    {
        return Err(err("E_PACK_HEADER", "invalid index offset/size"));
    }
    let actual_crc = crc32(&bytes[PACK_HEADER_SIZE as usize..]);
    if actual_crc != crc {
        return Err(err("E_PACK_CRC", "whole-pack CRC32 mismatch"));
    }
    let index_end = index_offset as usize + index_size as usize;
    if index_end > bytes.len() {
        return Err(err("E_PACK_BOUNDS", "index extends past file"));
    }
    let mut entries: Vec<PackEntry> = Vec::with_capacity(entry_count as usize);
    let mut cursor = index_offset as usize;
    let mut expected_offset = PACK_HEADER_SIZE;
    let mut prev_path: Option<Vec<u8>> = None;
    for _ in 0..entry_count {
        if cursor + 2 > index_end {
            return Err(err("E_PACK_INDEX", "truncated index entry"));
        }
        let path_len = u16::from_le_bytes([bytes[cursor], bytes[cursor + 1]]) as usize;
        cursor += 2;
        if !(1..=96).contains(&path_len) || cursor + path_len + 12 > index_end {
            return Err(err("E_PACK_INDEX", "invalid index entry path length"));
        }
        let path_bytes = &bytes[cursor..cursor + path_len];
        let entry_path = match core::str::from_utf8(path_bytes) {
            Ok(s) if is_path(s) => s.to_string(),
            _ => return Err(err("E_PACK_INDEX", "invalid entry path")),
        };
        cursor += path_len;
        let offset = u32::from_le_bytes([
            bytes[cursor],
            bytes[cursor + 1],
            bytes[cursor + 2],
            bytes[cursor + 3],
        ]);
        let length = u32::from_le_bytes([
            bytes[cursor + 4],
            bytes[cursor + 5],
            bytes[cursor + 6],
            bytes[cursor + 7],
        ]);
        let entry_crc = u32::from_le_bytes([
            bytes[cursor + 8],
            bytes[cursor + 9],
            bytes[cursor + 10],
            bytes[cursor + 11],
        ]);
        cursor += 12;
        if let Some(prev) = &prev_path {
            if path_bytes <= prev.as_slice() {
                return Err(err(
                    "E_PACK_INDEX",
                    "index paths are unsorted or duplicated",
                ));
            }
        }
        prev_path = Some(path_bytes.to_vec());
        if offset != expected_offset || length > PACK_MAX_ENTRY {
            return Err(err(
                "E_PACK_BOUNDS",
                "entry offset/length violates data layout",
            ));
        }
        let end = offset as usize + length as usize;
        if end > index_offset as usize || end > bytes.len() {
            return Err(err(
                "E_PACK_BOUNDS",
                "entry payload extends past data section",
            ));
        }
        let payload = &bytes[offset as usize..end];
        if crc32(payload) != entry_crc {
            return Err(err("E_PACK_CRC", "entry CRC32 mismatch"));
        }
        expected_offset = end as u32;
        entries.push(PackEntry {
            path: entry_path,
            data: payload.to_vec(),
        });
    }
    if cursor != index_end {
        return Err(err("E_PACK_INDEX", "index size does not match entry_count"));
    }
    if expected_offset != index_offset {
        return Err(err("E_PACK_BOUNDS", "gap between data section and index"));
    }
    let sha = hex_bytes(&sha256(bytes));
    Ok(Pack {
        version,
        entries,
        sha256: sha,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pack_roundtrip_and_determinism() {
        let mut files = BTreeMap::new();
        files.insert("b.txt".to_string(), b"hello".to_vec());
        files.insert("a.txt".to_string(), b"world".to_vec());
        let p1 = build_pack(&files);
        let p2 = build_pack(&files);
        assert_eq!(p1, p2);
        let pack = parse_pack("test.kpak", &p1).unwrap();
        assert_eq!(pack.get("a.txt"), Some(b"world".as_slice()));
        assert_eq!(pack.get("b.txt"), Some(b"hello".as_slice()));
        let mut bad = p1.clone();
        bad[40] ^= 0xFF;
        assert_eq!(
            parse_pack("test.kpak", &bad).unwrap_err().code,
            "E_PACK_CRC"
        );
        let mut bad_magic = p1.clone();
        bad_magic[0] = b'X';
        assert_eq!(
            parse_pack("test.kpak", &bad_magic).unwrap_err().code,
            "E_PACK_MAGIC"
        );
    }
}
