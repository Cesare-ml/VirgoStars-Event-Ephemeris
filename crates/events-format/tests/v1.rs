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
use std::io::Write;
use virgostars_events_format::v1::{Archive, Details, Error, Family, Phase, Record, BODIES};

// Hand-authored 1.0 header, three index entries and six records.
// CRC fields independently checked with Python zlib.crc32.
#[rustfmt::skip]
const GOLDEN: &[u8] = &[
    86,83,69,80,72,1,0,0, 32,0,32,0,3,0,0,0,
    147,0,0,0,0,0,0,0, 6,0,0,0, 0xd0,0xa0,0xd1,0x1e,
    0,2,3,0, 128,255,255,255,255,255,255,255, 5,0,0,0,0,0,0,0,
    128,0,0,0, 15,0,0,0, 0x5a,0x22,0x18,0x60,
    1,3,2,0, 0,0,0,0,0,0,0,0, 1,0,0,0,0,0,0,0,
    143,0,0,0, 3,0,0,0, 0xab,0x92,0xae,0x6d,
    2,1,1,0, 0,0,0,0,0,0,0,0, 0,0,0,0,0,0,0,0,
    146,0,0,0, 1,0,0,0, 0xa1,0x8e,0x0c,0x3c,
    0,128,1,1,5,3,2,b'R',b'2',3,2,b'R',b'3',129,1,
    16,1,11,2,
];

fn crc(bytes: &[u8]) -> [u8; 4] {
    let mut state = u32::MAX;
    for byte in bytes {
        for bit in 0..8 {
            let flip = state & 1 != u32::from(byte >> bit) & 1;
            state >>= 1;
            if flip {
                state ^= 0xedb88320;
            }
        }
    }
    (!state).to_le_bytes()
}

fn seal_index(bytes: &mut [u8], end: usize) {
    let checksum = crc(&[&bytes[..28], &bytes[32..end]].concat());
    bytes[28..32].copy_from_slice(&checksum);
}

fn delta(bytes: &mut Vec<u8>, mut n: u64) {
    while n >= 128 {
        bytes.push(n as u8 | 128);
        n >>= 7;
    }
    bytes.push(n as u8);
}

// Independent, test-only serialization of the decoded golden rows.
fn encode(records: &[Record]) -> Vec<u8> {
    let mut out = Vec::new();
    let mut prev = None;
    for r in records {
        if let Some(at) = prev {
            delta(&mut out, r.at_us.abs_diff(at));
        }
        prev = Some(r.at_us);
        match &r.details {
            Details::Ingress { sign } => out.push(*sign),
            Details::Motion {
                sign,
                retrograde_after,
            } => out.push(*sign + 16 * u8::from(*retrograde_after)),
            Details::Synod(None) => out.push(0),
            Details::Synod(Some(phases)) => {
                out.push(1 + phases.len() as u8);
                let mut at = r.at_us;
                for phase in phases {
                    out.push(phase.name.len() as u8);
                    out.extend(phase.name.as_bytes());
                    delta(&mut out, phase.at_us.abs_diff(at));
                    at = phase.at_us;
                }
            }
        }
    }
    out
}

#[test]
fn golden_records_preserve_phase_presence_time_precision_and_direction() {
    let mut archive = Archive::from_bytes(GOLDEN).unwrap();
    assert_eq!(archive.record_count(), 6);
    assert_eq!(archive.blocks().len(), 3);
    assert_eq!(archive.blocks()[0].family, Family::Synod);
    assert_eq!(BODIES[archive.blocks()[0].body_id as usize], "Mercury");
    assert_eq!(archive.blocks()[0].first_us, -128);
    let records = archive.read_block(0).unwrap();
    assert_eq!(
        records,
        [
            Record {
                at_us: -128,
                details: Details::Synod(None)
            },
            Record {
                at_us: 0,
                details: Details::Synod(Some(vec![]))
            },
            Record {
                at_us: 5,
                details: Details::Synod(Some(vec![
                    Phase {
                        name: "R2".into(),
                        at_us: 8
                    },
                    Phase {
                        name: "R3".into(),
                        at_us: 137
                    },
                ]))
            },
        ]
    );
    assert_eq!(
        archive.read_block(1).unwrap()[0].details,
        Details::Motion {
            sign: 0,
            retrograde_after: true
        }
    );
    assert_eq!(
        archive.read_block(2).unwrap()[0].details,
        Details::Ingress { sign: 2 }
    );
    assert!(matches!(
        archive.read_block(usize::MAX),
        Err(Error::UnknownBlock)
    ));
    archive.verify_all().unwrap();
    for i in 0..3 {
        let bytes = encode(&archive.read_block(i).unwrap());
        let block = &archive.blocks()[i];
        let start = block.offset as usize;
        assert_eq!(bytes, &GOLDEN[start..start + block.length as usize]);
    }
}

#[test]
fn file_and_empty_archive() {
    let path = std::env::temp_dir().join(format!("vseph-golden-{}.bin", std::process::id()));
    let mut file = std::fs::OpenOptions::new()
        .create_new(true)
        .write(true)
        .open(&path)
        .unwrap();
    file.write_all(GOLDEN).unwrap();
    drop(file);
    let result = Archive::open(&path).and_then(|mut archive| archive.verify_all());
    std::fs::remove_file(path).unwrap();
    result.unwrap();
    let mut empty = GOLDEN[..32].to_vec();
    empty[12..].fill(0);
    empty[16] = 32;
    seal_index(&mut empty, 32);
    let mut reader = Archive::from_bytes(&empty).unwrap();
    assert_eq!(reader.record_count(), 0);
    reader.verify_all().unwrap();
}

#[test]
fn every_truncation_and_single_bit_change_fails_validation() {
    for n in 0..GOLDEN.len() {
        assert!(Archive::from_bytes(&GOLDEN[..n]).is_err());
        for bit in 0..8 {
            let mut changed = GOLDEN.to_vec();
            changed[n] ^= 1 << bit;
            assert!(Archive::from_bytes(&changed)
                .and_then(|mut a| a.verify_all())
                .is_err());
        }
    }
    let mut changed = GOLDEN.to_vec();
    changed[5..8].copy_from_slice(b"-P0");
    assert!(matches!(
        Archive::from_bytes(&changed),
        Err(Error::UnsupportedVersion { .. })
    ));
    let mut changed = GOLDEN.to_vec();
    changed[146] = 3;
    let mut reader = Archive::from_bytes(&changed).unwrap();
    reader.read_block(0).unwrap();
    assert!(matches!(reader.verify_all(), Err(Error::InvalidChecksum)));
}

#[test]
fn rejects_checksums_repaired_over_invalid_headers_and_index_fields() {
    for (offset, value) in [
        (5, 2),
        (6, 1),
        (7, 1),
        (8, 33),
        (10, 31),
        (15, 255),
        (23, 255),
        (24, 5),
        (32, 3),
        (33, 14),
        (34, 0),
        (35, 1),
        (51, 128),
        (52, 127),
        (55, 255),
        (56, 1),
        (59, 255),
        (84, 142),
        (84, 144),
        (108, 1),
    ] {
        let mut bytes = GOLDEN.to_vec();
        bytes[offset] = value;
        seal_index(&mut bytes, 128);
        assert!(Archive::from_bytes(&bytes).is_err(), "offset {offset}");
    }
    for key in [[0, 1], [0, 2]] {
        let mut bytes = GOLDEN.to_vec();
        bytes[64..66].copy_from_slice(&key);
        seal_index(&mut bytes, 128);
        assert!(Archive::from_bytes(&bytes).is_err());
    }
}

fn one(first: i64, last: i64, payload: &[u8]) -> Vec<u8> {
    let mut bytes = GOLDEN[..64].to_vec();
    bytes[12] = 1;
    bytes[16..24].copy_from_slice(&(64 + payload.len() as u64).to_le_bytes());
    bytes[24] = 2;
    bytes[34] = 2;
    bytes[36..44].copy_from_slice(&first.to_le_bytes());
    bytes[44..52].copy_from_slice(&last.to_le_bytes());
    bytes[52] = 64;
    bytes[56..60].copy_from_slice(&(payload.len() as u32).to_le_bytes());
    bytes[60..64].copy_from_slice(&crc(payload));
    seal_index(&mut bytes, 64);
    bytes.extend(payload);
    bytes
}

#[test]
fn rejects_overflows_noncanonical_deltas_and_invalid_phase_lists() {
    let full = [0, 255, 255, 255, 255, 255, 255, 255, 255, 255, 1, 1];
    let bytes = one(i64::MIN, i64::MAX, &full);
    assert_eq!(
        Archive::from_bytes(&bytes).unwrap().read_block(0).unwrap()[1].at_us,
        i64::MAX
    );
    for payload in [
        full.as_slice(),
        &[0, 255, 255, 255, 255, 255, 255, 255, 255, 255, 2, 1],
        &[0, 0, 1],
        &[0, 129, 0, 1],
        &[0, 128, 128],
        &[0, 1, 1, 0],
        &[0, 2, 1],
        &[18, 1, 0],
        &[2, 0, 1, 1, 0],
        &[2, 1, 255, 1, 1, 0],
        &[2, 1, b'X', 1, 1, 0],
        &[2, 1, b'X', 0, 1, 0],
        &[2, 63, 0],
        &[0, 1, 2, 1, 0, 1],
    ] {
        let bytes = one(0, 1, payload);
        assert!(
            Archive::from_bytes(&bytes).unwrap().verify_all().is_err(),
            "{payload:?}"
        );
    }
}

#[test]
fn synod_phases_end_strictly_before_the_next_block_anchor() {
    // The final extra in the first block occurs at +137 microseconds.
    for first in [137i64, 138] {
        let mut bytes = GOLDEN.to_vec();
        bytes[64..66].copy_from_slice(&[0, 2]);
        bytes[68..76].copy_from_slice(&first.to_le_bytes());
        bytes[76..84].copy_from_slice(&(first + 1).to_le_bytes());
        bytes[143..146].copy_from_slice(&[0, 1, 1]);
        let checksum = crc(&bytes[143..146]);
        bytes[92..96].copy_from_slice(&checksum);
        seal_index(&mut bytes, 128);
        let mut reader = Archive::from_bytes(&bytes).unwrap();
        let find = |body, at| reader.block_at_or_before(Family::Synod, body, at);
        assert_eq!(find(2, -129).unwrap(), None);
        assert_eq!(find(2, -128).unwrap(), Some(0));
        assert_eq!(find(2, first - 1).unwrap(), Some(0));
        assert_eq!(find(2, first).unwrap(), Some(1));
        assert_eq!(find(3, first).unwrap(), None);
        assert!(matches!(find(14, first), Err(Error::UnknownBody)));
        assert_eq!(reader.verify_all().is_ok(), first == 138);
    }
}

#[test]
fn rejects_invalid_signs_and_reserved_motion_bits() {
    for (at, code) in [
        (143, 12),
        (143, 28),
        (143, 32),
        (143, 255),
        (146, 12),
        (146, 16),
    ] {
        let mut bytes = GOLDEN.to_vec();
        bytes[at] = code;
        let (start, end, checksum) = if at == 143 {
            (143, 146, 92)
        } else {
            (146, 147, 124)
        };
        let check = crc(&bytes[start..end]);
        bytes[checksum..checksum + 4].copy_from_slice(&check);
        seal_index(&mut bytes, 128);
        assert!(Archive::from_bytes(&bytes).unwrap().verify_all().is_err());
    }
}
