/*
 * The contents of this file are subject to the Common Public Attribution
 * License Version 1.0 (the "License"); you may not use this file except in
 * compliance with the License. You may obtain a copy at
 * https://opensource.org/license/CPAL-1.0.
 *
 * The Original Code is VirgoStars-Event-Ephemeris source code.
 * The Original Developer and Initial Developer is Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY KIND.
 * See repository LICENSE (Exhibits A and B) and NOTICE.
 *
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
//! Candidate VSEPH 1.0 layout. Opening validates only the header and index.
//! Block reads verify CRC and decode a single bounded block. CRC checks detect
//! corruption but do not authenticate a dataset or certify coverage.

use crate::VSEPH_MAGIC;
use std::fmt;
use std::fs::File;
use std::io::{self, Cursor, Read, Seek, SeekFrom};
use std::path::Path;

const WIDTH: usize = 32;
const MAX_BLOCKS: u32 = 65_536;
const MAX_BLOCK_BYTES: u32 = 65_536;
const MAX_FILE_BYTES: u64 = 512 * 1024 * 1024;

/// Body ID is the position in this registry, independent of display locale.
pub const BODIES: [&str; 14] = [
    "Sun",
    "Moon",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Uranus",
    "Neptune",
    "Pluto",
    "true Node",
    "true Node Sud",
    "osc. Apogee",
    "osc. Perigee",
];

#[derive(Debug, Clone, Copy, Eq, PartialEq, Ord, PartialOrd)]
#[repr(u8)]
pub enum Family {
    Synod = 0,
    Motion = 1,
    Ingress = 2,
}

#[derive(Debug, Clone, Eq, PartialEq)]
pub struct Block {
    pub family: Family,
    pub body_id: u8,
    pub count: u16,
    pub first_us: i64,
    pub last_us: i64,
    pub offset: u32,
    pub length: u32,
    pub crc32: u32,
}

#[derive(Debug, Clone, Eq, PartialEq)]
pub struct Phase {
    pub name: String,
    pub at_us: i64,
}

#[derive(Debug, Clone, Eq, PartialEq)]
pub enum Details {
    Synod(Option<Vec<Phase>>),
    Motion { sign: u8, retrograde_after: bool },
    Ingress { sign: u8 },
}

#[derive(Debug, Clone, Eq, PartialEq)]
pub struct Record {
    pub at_us: i64,
    pub details: Details,
}

#[derive(Debug)]
pub enum Error {
    Io(io::Error),
    Truncated,
    InvalidMagic,
    UnsupportedVersion { major: u8, minor: u8 },
    UnsupportedFlags(u8),
    InvalidHeader,
    InvalidIndex,
    InvalidBlock,
    InvalidChecksum,
    UnknownBody,
    UnknownBlock,
}

impl From<io::Error> for Error {
    fn from(error: io::Error) -> Self {
        match error.kind() {
            io::ErrorKind::UnexpectedEof => Self::Truncated,
            _ => Self::Io(error),
        }
    }
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "VSEPH: {self:?}")
    }
}

impl std::error::Error for Error {}

fn read<const N: usize>(input: &mut impl Read) -> Result<[u8; N], Error> {
    let mut bytes = [0; N];
    input.read_exact(&mut bytes)?;
    Ok(bytes)
}

// Reflected CRC-32/ISO-HDLC over consecutive slices, without concatenating.
fn crc32(parts: &[&[u8]]) -> u32 {
    let mut crc = u32::MAX;
    for part in parts {
        for &byte in *part {
            crc ^= u32::from(byte);
            for _ in 0..8 {
                crc = (crc >> 1) ^ if crc & 1 == 1 { 0xedb8_8320 } else { 0 };
            }
        }
    }
    !crc
}

/// Borrowed bytes or a seekable file. Supply immutable storage for its lifetime.
#[derive(Debug)]
pub struct Archive<R> {
    reader: R,
    blocks: Vec<Block>,
    records: u32,
}

impl<'a> Archive<Cursor<&'a [u8]>> {
    pub fn from_bytes(bytes: &'a [u8]) -> Result<Self, Error> {
        Self::from_reader(Cursor::new(bytes))
    }
}

impl Archive<File> {
    pub fn open(path: impl AsRef<Path>) -> Result<Self, Error> {
        Self::from_reader(File::open(path)?)
    }
}

impl<R: Read + Seek> Archive<R> {
    pub fn from_reader(mut reader: R) -> Result<Self, Error> {
        let size = reader.seek(SeekFrom::End(0))?;
        reader.rewind()?;
        let header = read::<WIDTH>(&mut reader)?;
        let mut fields = header.as_slice();
        if read(&mut fields)? != VSEPH_MAGIC {
            return Err(Error::InvalidMagic);
        }
        let [major, minor, flags] = read(&mut fields)?;
        if (major, minor) != (1, 0) {
            return Err(Error::UnsupportedVersion { major, minor });
        }
        if flags != 0 {
            return Err(Error::UnsupportedFlags(flags));
        }
        let header_len = u16::from_le_bytes(read(&mut fields)?);
        let entry_len = u16::from_le_bytes(read(&mut fields)?);
        let count = u32::from_le_bytes(read(&mut fields)?);
        let declared_size = u64::from_le_bytes(read(&mut fields)?);
        let records = u32::from_le_bytes(read(&mut fields)?);
        let checksum = u32::from_le_bytes(read(&mut fields)?);
        if usize::from(header_len) != WIDTH
            || usize::from(entry_len) != WIDTH
            || count > MAX_BLOCKS
            || declared_size != size
            || size > MAX_FILE_BYTES
        {
            return Err(Error::InvalidHeader);
        }
        let mut offset = WIDTH as u64 * (u64::from(count) + 1);
        if offset > size {
            return Err(Error::Truncated);
        }
        let mut index = vec![0; WIDTH * count as usize];
        reader.read_exact(&mut index)?;
        if crc32(&[&header[..28], &index]) != checksum {
            return Err(Error::InvalidChecksum);
        }
        let mut blocks = Vec::with_capacity(count as usize);
        let mut total = 0u32;
        let mut previous = None;
        for mut entry in index.chunks_exact(WIDTH) {
            let [family, body_id] = read(&mut entry)?;
            let family = match family {
                0 => Family::Synod,
                1 => Family::Motion,
                2 => Family::Ingress,
                _ => return Err(Error::InvalidIndex),
            };
            let block = Block {
                family,
                body_id,
                count: u16::from_le_bytes(read(&mut entry)?),
                first_us: i64::from_le_bytes(read(&mut entry)?),
                last_us: i64::from_le_bytes(read(&mut entry)?),
                offset: u32::from_le_bytes(read(&mut entry)?),
                length: u32::from_le_bytes(read(&mut entry)?),
                crc32: u32::from_le_bytes(read(&mut entry)?),
            };
            if usize::from(body_id) >= BODIES.len()
                || !(1..=256).contains(&block.count)
                || block.last_us < block.first_us
                || (block.count == 1) != (block.first_us == block.last_us)
                || block.first_us.abs_diff(block.last_us) < u64::from(block.count - 1)
                || u64::from(block.offset) != offset
                || !(u32::from(block.count) * 2 - 1..=MAX_BLOCK_BYTES).contains(&block.length)
                || previous.is_some_and(|last| last >= (family, body_id, block.first_us))
            {
                return Err(Error::InvalidIndex);
            }
            // Widen before addition. Counts are bounded by 65,536 blocks of 256.
            offset += u64::from(block.length);
            if offset > size {
                return Err(Error::InvalidIndex);
            }
            total += u32::from(block.count);
            previous = Some((family, body_id, block.last_us));
            blocks.push(block);
        }
        if offset != size || total != records {
            return Err(Error::InvalidIndex);
        }
        Ok(Self {
            reader,
            blocks,
            records,
        })
    }

    pub fn record_count(&self) -> u32 {
        self.records
    }

    pub fn blocks(&self) -> &[Block] {
        &self.blocks
    }

    /// Last block whose first record is at or before the instant in this series.
    /// The instant may fall in a gap or beyond the last recorded event.
    pub fn block_at_or_before(
        &self,
        family: Family,
        body_id: u8,
        at_us: i64,
    ) -> Result<Option<usize>, Error> {
        if usize::from(body_id) >= BODIES.len() {
            return Err(Error::UnknownBody);
        }
        let end = self
            .blocks
            .partition_point(|b| (b.family, b.body_id, b.first_us) <= (family, body_id, at_us));
        Ok(end.checked_sub(1).filter(|&i| {
            let block = &self.blocks[i];
            (block.family, block.body_id) == (family, body_id)
        }))
    }

    /// Return records for a zero-based block ordinal in the validated index.
    pub fn read_block(&mut self, ordinal: usize) -> Result<Vec<Record>, Error> {
        let block = self.blocks.get(ordinal).ok_or(Error::UnknownBlock)?;
        self.reader.seek(SeekFrom::Start(u64::from(block.offset)))?;
        let mut bytes = vec![0; block.length as usize];
        self.reader.read_exact(&mut bytes)?;
        if crc32(&[&bytes]) != block.crc32 {
            return Err(Error::InvalidChecksum);
        }
        let next = self
            .blocks
            .get(ordinal + 1)
            .filter(|next| (next.family, next.body_id) == (block.family, block.body_id));
        decode(block, &bytes, next.map(|b| b.first_us))
    }

    /// Validate every payload without retaining the entire archive in memory.
    pub fn verify_all(&mut self) -> Result<(), Error> {
        for i in 0..self.blocks.len() {
            self.read_block(i)?;
        }
        Ok(())
    }
}

// Positive, shortest-form unsigned LEB128. A tenth byte can hold one bit.
fn advance(input: &mut &[u8], base: i64) -> Result<i64, Error> {
    let mut delta = 0u64;
    for shift in (0..64).step_by(7) {
        let [byte] = read(input)?;
        if byte == 0 || (shift == 63 && byte != 1) {
            return Err(Error::InvalidBlock);
        }
        delta |= u64::from(byte & 0x7f) << shift;
        if byte < 128 {
            return base.checked_add_unsigned(delta).ok_or(Error::InvalidBlock);
        }
    }
    Err(Error::InvalidBlock)
}

fn decode(block: &Block, mut input: &[u8], next: Option<i64>) -> Result<Vec<Record>, Error> {
    let mut records = Vec::with_capacity(usize::from(block.count));
    let mut at = block.first_us;
    let mut last = at;
    for i in 0..block.count {
        if i > 0 {
            at = advance(&mut input, at)?;
            if at <= last {
                return Err(Error::InvalidBlock);
            }
        }
        last = at;
        let [code] = read(&mut input)?;
        let details = match block.family {
            Family::Ingress if code < 12 => Details::Ingress { sign: code },
            Family::Motion if matches!(code, 0..=11 | 16..=27) => Details::Motion {
                sign: code & 15,
                retrograde_after: code & 16 != 0,
            },
            Family::Synod if code == 0 => Details::Synod(None),
            Family::Synod if code <= 17 => {
                let mut phases = Vec::with_capacity(usize::from(code - 1));
                for _ in 1..code {
                    let [length] = read(&mut input)?;
                    if !(1..=63).contains(&length) || usize::from(length) > input.len() {
                        return Err(Error::InvalidBlock);
                    }
                    let (name, rest) = input.split_at(usize::from(length));
                    let name = std::str::from_utf8(name).map_err(|_| Error::InvalidBlock)?;
                    if name.trim() != name || name.chars().any(char::is_control) {
                        return Err(Error::InvalidBlock);
                    }
                    input = rest;
                    last = advance(&mut input, last)?;
                    phases.push(Phase {
                        name: name.to_owned(),
                        at_us: last,
                    });
                }
                Details::Synod(Some(phases))
            }
            _ => return Err(Error::InvalidBlock),
        };
        records.push(Record { at_us: at, details });
    }
    if !input.is_empty() || at != block.last_us || next.is_some_and(|start| last >= start) {
        return Err(Error::InvalidBlock);
    }
    Ok(records)
}
