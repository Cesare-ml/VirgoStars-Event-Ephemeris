/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
//! Optional parity check against the separately supplied 2026-11-10 snapshot.

use std::collections::BTreeSet;
use std::fs::File;
use std::io::Read;
use std::path::Path;
use virgostars_events_core::{
    BodyId, EventFamily, EventIndex, TimestampMicros, MAX_CHRONOLOGICAL_PAGE_SIZE,
};
use virgostars_events_p0::{P0Archive, P0Record};

const SHA256: &str = "c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e";
const RECORDS: usize = 380_844;

// Discover the series directly from the authenticated header. Never use a
// chronological query to choose which series or rows the oracle should see.
fn series(path: &Path) -> BTreeSet<(EventFamily, BodyId)> {
    let mut file = File::open(path).unwrap();
    let mut prefix = [0; 12];
    file.read_exact(&mut prefix).unwrap();
    assert_eq!(&prefix[..8], b"VSEPH-P0");
    let len = u32::from_le_bytes(prefix[8..].try_into().unwrap());
    assert!(len <= 1024 * 1024);
    let header: serde_json::Value = serde_json::from_reader(file.take(u64::from(len))).unwrap();
    header["table_of_contents"]
        .as_array()
        .unwrap()
        .iter()
        .map(|block| {
            let family = match block["family"].as_str().unwrap() {
                "synod" => EventFamily::Synod,
                "motion" => EventFamily::Motion,
                "ingress" => EventFamily::Ingress,
                _ => panic!("unexpected snapshot family"),
            };
            (
                family,
                BodyId::try_from(block["body"].as_str().unwrap()).unwrap(),
            )
        })
        .collect()
}

fn key(record: &P0Record) -> (i64, u8, &str) {
    let rank = match record.event.family() {
        EventFamily::Synod => 0,
        EventFamily::Motion => 1,
        EventFamily::Ingress => 2,
    };
    (record.at().as_i64(), rank, record.event.body().as_str())
}

#[test]
#[ignore = "requires VSEPH_P0_PATH pointing to the authorized 2026-11-10 snapshot"]
fn every_record_matches_the_sorted_series_and_both_cursor_apis() {
    let path = std::env::var_os("VSEPH_P0_PATH").expect("set VSEPH_P0_PATH");
    let path = Path::new(&path);
    let archive = P0Archive::open(path).unwrap();
    archive.verify_archive_sha256(SHA256).unwrap();
    let audit = archive.verify_all().unwrap();
    assert_eq!(audit.records, RECORDS as u64);
    assert_eq!(audit.blocks, 761);
    let start = TimestampMicros::new(i64::MIN);
    let end = TimestampMicros::new(i64::MAX);
    let mut expected = Vec::with_capacity(RECORDS);
    for (family, body) in series(path) {
        let rows = archive.between(family, &body, start, end).unwrap();
        assert!(!rows.is_empty());
        expected.extend(rows);
    }
    assert_eq!(expected.len(), RECORDS);
    let index =
        EventIndex::from_events(expected.iter().map(|record| record.event.clone())).unwrap();
    expected.sort_unstable_by(|a, b| key(a).cmp(&key(b)));
    assert!(expected
        .windows(2)
        .all(|pair| key(&pair[0]) < key(&pair[1])));

    let mut archive_cursor = None;
    let mut index_cursor = None;
    let mut offset = 0;
    let mut pages = 0;
    let sizes = [1, 513, 4093, MAX_CHRONOLOGICAL_PAGE_SIZE];
    while offset < RECORDS {
        let limit = sizes[pages % sizes.len()];
        let file = archive
            .chronological_between(start, end, limit, archive_cursor.as_ref())
            .unwrap();
        let memory = index
            .chronological_between(start, end, limit, index_cursor.as_ref())
            .unwrap();
        let count = limit.min(RECORDS - offset);
        assert_eq!(file.events.len(), count);
        assert_eq!(memory.events.len(), count);
        for i in 0..count {
            let row = &expected[offset + i];
            assert!(
                file.events[i] == *row,
                "file mismatch at row {}",
                offset + i
            );
            assert!(
                memory.events[i] == &row.event,
                "memory mismatch at row {}",
                offset + i
            );
        }
        offset += count;
        pages += 1;
        archive_cursor = file.next_cursor;
        index_cursor = memory.next_cursor;
        assert_eq!(archive_cursor.is_some(), offset < RECORDS);
        assert_eq!(index_cursor.is_some(), offset < RECORDS);
        if let Some(cursor) = &archive_cursor {
            let last = &expected[offset - 1];
            assert_eq!(cursor.source_id(), last.source_id);
            assert_eq!(cursor.at(), last.at());
            assert_eq!(cursor.family(), last.event.family());
            assert_eq!(cursor.body(), last.event.body());
        }
    }
    archive.verify_archive_sha256(SHA256).unwrap();
    println!("{offset} records matched across {pages} pages per reader");
}
