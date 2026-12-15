/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
//! Minimal synchronous bridge for the shared Rust TT catalog queries.
#![cfg(all(target_arch = "wasm32", target_os = "unknown"))]

use serde::Deserialize;
use serde_json::json;
use std::{cell::RefCell, collections::BTreeMap, path::Path};
use virgostars_event_ephemeris::{
    tt_aspects::{wasm_source, TtAspectDataset},
    tt_events::TtEventDataset,
    tt_supplement::TtSupplement,
};

const REQUEST_LIMIT: usize = 16 * 1024;
const MAX_READERS: usize = 8;

#[link(wasm_import_module = "catalog")]
extern "C" {
    fn read(path: *const u8, len: usize, output: *mut u8, max: usize) -> i32;
}

fn read_file(path: &Path, max: usize) -> Result<Vec<u8>, String> {
    let name = path.to_str().ok_or("invalid catalog path")?;
    let mut bytes = vec![0; max];
    // SAFETY: the bundled synchronous host copies at most max bytes into
    // this live buffer. Neither pointer escapes the callback.
    let count = unsafe { read(name.as_ptr(), name.len(), bytes.as_mut_ptr(), max) };
    if count < 0 || count as usize > max {
        return Err(format!("missing or oversized catalog file: {name}"));
    }
    bytes.truncate(count as usize);
    Ok(bytes)
}

#[derive(Deserialize)]
#[serde(rename_all = "snake_case")]
enum Kind {
    Aspects,
    Events,
}

#[derive(Deserialize)]
#[serde(rename_all = "snake_case", tag = "op", deny_unknown_fields)]
enum Request {
    Open {
        kind: Kind,
        sha256: String,
        allow: bool,
    },
    OpenSupplement {
        length: usize,
        allow: bool,
    },
    SupplementInfo {
        id: u32,
    },
    SupplementQuery {
        id: u32,
        query: serde_json::Value,
    },
    MoonRecovery {
        id: u32,
        query: serde_json::Value,
    },
    Close {
        id: u32,
    },
    Verify {
        id: u32,
    },
    Query {
        id: u32,
        at: f64,
        mode: Mode,
        filter: serde_json::Value,
    },
}

#[derive(Deserialize)]
#[serde(rename_all = "snake_case")]
enum Mode {
    Between(f64),
    Next,
    Previous,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct EventFilter {
    body: Option<String>,
    family: Option<String>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct AspectFilter {
    body_a: Option<String>,
    body_b: Option<String>,
    target_degrees: Option<u16>,
}

enum Reader {
    Events(TtEventDataset),
    Aspects(Box<TtAspectDataset>),
    Supplement(TtSupplement),
}

impl Reader {
    fn query(&self, at: f64, mode: Mode, filter: serde_json::Value) -> Result<String, String> {
        match self {
            Self::Supplement(_) => Err("expected event or aspect catalog".into()),
            Self::Events(reader) => {
                let f: EventFilter = serde_json::from_value(filter).map_err(|e| e.to_string())?;
                let (body, family) = (f.body.as_deref(), f.family.as_deref());
                match mode {
                    Mode::Between(end) => reader.query_json(at, end, body, family),
                    Mode::Next => reader.next_json(at, body, family),
                    Mode::Previous => reader.previous_json(at, body, family),
                }
            }
            Self::Aspects(reader) => {
                let f: AspectFilter = serde_json::from_value(filter).map_err(|e| e.to_string())?;
                let (a, b, target) = (f.body_a.as_deref(), f.body_b.as_deref(), f.target_degrees);
                match mode {
                    Mode::Between(end) => reader.query_json(at, end, a, b, target),
                    Mode::Next => reader.next_json(at, a, b, target),
                    Mode::Previous => reader.previous_json(at, a, b, target),
                }
            }
        }
    }
}

#[derive(Default)]
struct Bridge {
    last_id: u32,
    readers: BTreeMap<u32, Reader>,
    response: String,
}

impl Bridge {
    fn new_id(&self) -> Result<u32, String> {
        if self.readers.len() == MAX_READERS {
            return Err("too many open readers".into());
        }
        self.last_id
            .checked_add(1)
            .ok_or_else(|| "reader limit exceeded".into())
    }

    fn reader(&self, id: u32) -> Result<&Reader, String> {
        self.readers
            .get(&id)
            .ok_or_else(|| "reader is closed".into())
    }

    fn run(&mut self, command: &[u8]) -> Result<String, String> {
        let request: Request = serde_json::from_slice(command).map_err(|e| e.to_string())?;
        match request {
            Request::Open {
                kind,
                sha256,
                allow,
            } => {
                let id = self.new_id()?;
                let reader = match kind {
                    Kind::Events => {
                        Reader::Events(TtEventDataset::open("event-mvp", &sha256, allow)?)
                    }
                    Kind::Aspects => Reader::Aspects(Box::new(TtAspectDataset::open(
                        "aspect-mvp",
                        &sha256,
                        allow,
                    )?)),
                };
                let mut result = json!({"id": id});
                if let Reader::Events(events) = &reader {
                    result["aspectsSha256"] = events.aspects_sha256().into();
                }
                self.last_id = id;
                self.readers.insert(id, reader);
                Ok(result.to_string())
            }
            Request::OpenSupplement { length, allow } => {
                if !allow || !(1..=64 * 1024 * 1024).contains(&length) {
                    return Err("invalid supplement size or consent".into());
                }
                if self
                    .readers
                    .values()
                    .any(|r| matches!(r, Reader::Supplement(_)))
                {
                    return Err("a supplement is already open".into());
                }
                let id = self.new_id()?;
                let bytes = read_file(Path::new("supplement"), length)?;
                let supplement = TtSupplement::open_bytes(&bytes, allow)?;
                self.last_id = id;
                self.readers.insert(id, Reader::Supplement(supplement));
                Ok(json!({"id": id}).to_string())
            }
            Request::SupplementInfo { id } => match self.reader(id)? {
                Reader::Supplement(reader) => reader.info_json(),
                _ => Err("expected supplement".into()),
            },
            Request::SupplementQuery { id, query } => match self.reader(id)? {
                Reader::Supplement(reader) => reader.query_json(&query.to_string()),
                _ => Err("expected supplement".into()),
            },
            Request::MoonRecovery { id, query } => match self.reader(id)? {
                Reader::Events(reader) => reader.moon_recovery_json(&query.to_string()),
                _ => Err("expected event catalog".into()),
            },
            Request::Close { id } => {
                self.readers.remove(&id);
                Ok("null".into())
            }
            Request::Verify { id } => match self.reader(id)? {
                Reader::Events(reader) => reader.verify_all_json(),
                Reader::Aspects(reader) => reader.verify_all_json(),
                Reader::Supplement(_) => Err("expected event or aspect catalog".into()),
            },
            Request::Query {
                id,
                at,
                mode,
                filter,
            } => self.reader(id)?.query(at, mode, filter),
        }
    }
}

thread_local! {
    static COMMAND: RefCell<[u8; REQUEST_LIMIT]> = const { RefCell::new([0; REQUEST_LIMIT]) };
    static BRIDGE: RefCell<Bridge> = {
        wasm_source::install(read_file).expect("catalog callback installed once per instance");
        RefCell::new(Bridge::default())
    };
}

// Host writes into a fixed byte array, then copies the response immediately.
// No host-supplied pointer or capacity is used for a Rust allocation or free.
#[no_mangle]
pub extern "C" fn command_buffer() -> *mut u8 {
    COMMAND.with(|cell| cell.borrow_mut().as_mut_ptr())
}

#[no_mangle]
pub extern "C" fn command_limit() -> usize {
    REQUEST_LIMIT
}

#[no_mangle]
pub extern "C" fn execute(length: usize) -> usize {
    BRIDGE.with(|cell| {
        let mut bridge = cell.borrow_mut();
        let result = COMMAND.with(|buffer| {
            let input = buffer.borrow();
            bridge.run(input.get(..length).ok_or("request too large")?)
        });
        bridge.response = result.unwrap_or_else(|e| json!({"error": e}).to_string());
        bridge.response.len()
    })
}

#[no_mangle]
pub extern "C" fn response_buffer() -> *const u8 {
    BRIDGE.with(|cell| cell.borrow().response.as_ptr())
}
