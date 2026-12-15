/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
//! Shared selection over sorted, authenticated annual TT shards.

use super::tt_aspects::january1;

const MAX_QUERY: usize = 10_000;

#[derive(Clone, Copy)]
pub(super) enum Query {
    Between(f64, f64),
    Next(f64),
    Previous(f64),
}

impl Query {
    pub fn is_navigation(self) -> bool {
        !matches!(self, Self::Between(..))
    }

    /// Both readers validate the manifest's contiguous year ordering on open.
    /// An instant at the exclusive upper boundary can still look backwards.
    pub fn shards<S>(self, years: &[S], year: impl Fn(&S) -> i16) -> Result<&[S], String> {
        let first = january1(year(&years[0]));
        let end = january1(year(&years[years.len() - 1]) + 1);
        let (from, until) = match self {
            Self::Between(a, b) if first <= a && a < b && b <= end => (a, b),
            Self::Next(at) if (first..=end).contains(&at) => (at, end),
            Self::Previous(at) if (first..=end).contains(&at) => (first, at),
            _ => return Err("query interval must lie within the scanned TT years".into()),
        };
        let lo = years.partition_point(|part| january1(year(part) + 1) <= from);
        let hi = years.partition_point(|part| january1(year(part)) < until);
        Ok(&years[lo..hi])
    }

    pub fn matches(self, jd: f64) -> bool {
        match self {
            Self::Between(start, end) => start <= jd && jd < end,
            Self::Next(at) => jd > at,
            Self::Previous(at) => jd < at,
        }
    }

    fn step<I: DoubleEndedIterator>(self, iter: &mut I) -> Option<I::Item> {
        match self {
            Self::Previous(_) => iter.next_back(),
            _ => iter.next(),
        }
    }

    /// Authenticate and decode one shard at a time. Navigation stops at the
    /// first match in the requested direction, even for sparse filters.
    pub fn scan<S, R, T>(
        self,
        years: &[S],
        read: impl Fn(&S) -> Result<(f64, Vec<R>), String>,
        project: impl Fn(f64, R) -> Option<T>,
    ) -> Result<Vec<T>, String> {
        let mut found = Vec::new();
        let mut parts = years.iter();
        while let Some(part) = self.step(&mut parts) {
            let (origin, rows) = read(part)?;
            let mut rows = rows.into_iter();
            while let Some(row) = self.step(&mut rows) {
                if let Some(item) = project(origin, row) {
                    if found.len() == MAX_QUERY {
                        return Err("more than 10000 records; narrow the query".into());
                    }
                    found.push(item);
                    if self.is_navigation() {
                        return Ok(found);
                    }
                }
            }
        }
        Ok(found)
    }
}
