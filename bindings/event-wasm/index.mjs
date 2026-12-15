/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
const encode = new TextEncoder();
const decode = new TextDecoder('utf-8', { fatal: true });

function consent(options) {
  if (options?.allowUnreviewed !== true) throw new TypeError('explicit allowUnreviewed: true required');
}

function jd(value) {
  if (!Number.isFinite(value)) throw new TypeError('expected a finite JD TT');
  return value;
}

function object(value) {
  if (value === null || typeof value !== 'object' || Array.isArray(value) ||
      ![null, Object.prototype].includes(Object.getPrototypeOf(value))) {
    throw new TypeError('expected a plain object');
  }
  return value;
}

function filterOptions(input) {
  const filter = Object.create(null);
  for (const [key, value] of Object.entries(object(input))) {
    if (value === undefined) continue;
    if (key === 'targetDegrees' ? !Number.isInteger(value) : typeof value !== 'string') {
      throw new TypeError('invalid filter value for ' + key);
    }
    filter[key] = value;
  }
  return filter;
}

/** Create a synchronous source in a dedicated browser worker. No file is read until requested. */
export function browserFileSource(files) {
  if (typeof FileReaderSync === 'undefined') throw new Error('browserFileSource requires FileReaderSync in a worker');
  const catalog = new Map();
  for (const file of files) {
    const key = file.webkitRelativePath?.match(/(?:^|\/)((?:aspect|event)-mvp\/[^/]+)$/)?.[1];
    if (!key) continue;
    if (catalog.has(key)) throw new Error('duplicate catalog path: ' + key);
    catalog.set(key, file);
  }
  const reader = new FileReaderSync();
  return (key, max) => {
    const file = catalog.get(key);
    if (!file || file.size > max) throw new Error('missing or oversized file: ' + key);
    return new Uint8Array(reader.readAsArrayBuffer(file));
  };
}

/** Instantiate a trusted released module with local, synchronous catalog input. */
export async function loadEventWasm(bytes, readFile = () => { throw new Error('no catalog source provided'); }) {
  if (typeof readFile !== 'function') throw new TypeError('readFile must be a synchronous function');
  let wasm, busy = false, callbackError, supplement;
  function read(ptr, length, output, max) {
    try {
      const path = decode.decode(new Uint8Array(wasm.memory.buffer, ptr, length));
      if (!/^(?:event-mvp\/(?:manifest\.json|-?\d{4}\.json\.gz)|aspect-mvp\/(?:manifest\.json|run\.json|-?\d{4}\.vst)|supplement)$/.test(path)) {
        throw new Error('unexpected catalog path');
      }
      const data = path === 'supplement' ? supplement : readFile(path, max);
      if (!(data instanceof Uint8Array)) throw new TypeError('expected synchronous Uint8Array for ' + path);
      if (data.byteLength > max) throw new RangeError('oversized catalog file: ' + path);
      new Uint8Array(wasm.memory.buffer, output, max).set(data);
      return data.byteLength;
    } catch (error) {
      // Return through Rust so all temporary borrows and buffers are released.
      callbackError = error;
      return -1;
    }
  }
  const result = await WebAssembly.instantiate(bytes, { catalog: { read } });
  wasm = (result.instance ?? result).exports;

  function invoke(command, extra) {
    if (busy) throw new Error('reentrant WebAssembly query');
    busy = true;
    supplement = extra;
    try {
      const input = encode.encode(JSON.stringify(command, (_, value) => {
        if (typeof value === 'number' && !Number.isFinite(value)) throw new TypeError('non-finite request number');
        return value;
      }));
      if (input.length > wasm.command_limit()) throw new RangeError('request too large');
      const ptr = wasm.command_buffer();
      new Uint8Array(wasm.memory.buffer, ptr, input.length).set(input);
      const size = wasm.execute(input.length);
      if (callbackError !== undefined) throw callbackError;
      // Memory may have grown while decoding a shard. Never retain a previous view.
      const output = wasm.response_buffer();
      const response = JSON.parse(decode.decode(new Uint8Array(wasm.memory.buffer, output, size)));
      if (response?.error) throw new Error(response.error);
      return response;
    } finally {
      busy = false;
      callbackError = undefined;
      supplement = undefined;
    }
  }

  function handle(id) {
    let active = true;
    const check = () => { if (!active) throw new Error('reader is closed'); };
    return {
      check,
      run(op, fields) { check(); return invoke({ id, op, ...fields }); },
      close() {
        if (active) {
          invoke({ id, op: 'close' });
          active = false;
        }
      },
    };
  }

  function open(kind, digest, options) {
    consent(options);
    if (typeof digest !== 'string' || !/^[0-9a-f]{64}$/i.test(digest)) throw new TypeError('expected SHA-256');
    const sha256 = digest.toLowerCase();
    const { id, aspectsSha256 } = invoke({ op: 'open', kind, sha256, allow: true });
    const reader = handle(id);
    const checked = data => {
      if (data?.manifest_sha256 !== sha256 || data.time_scale !== 'TT' ||
          data.accuracy_verified !== false || data.coverage_certified !== false || data.safe_to_import !== false) {
        throw new Error('invalid TT dataset response');
      }
      return data;
    };
    const query = (at, mode, filter = {}) =>
      checked(reader.run('query', { at: jd(at), mode, filter: filterOptions(filter) }));
    return Object.freeze({
      verifyAll: () => checked(reader.run('verify')),
      betweenTtJd: (start, end, filter) => query(start, { between: jd(end) }, filter),
      nextTtJd: (at, filter) => query(at, 'next', filter),
      previousTtJd: (at, filter) => query(at, 'previous', filter),
      ...(kind === 'events' && {
        openAspects() {
          reader.check();
          return open('aspects', aspectsSha256, { allowUnreviewed: true });
        },
        moonRecovery: query => reader.run('moon_recovery', { query: object(query) }),
      }),
      close: reader.close,
    });
  }

  return Object.freeze({
    openEvents: (sha256, options) => open('events', sha256, options),
    openAspects: (sha256, options) => open('aspects', sha256, options),
    openSupplement(bytes, options) {
      consent(options);
      if (!(bytes instanceof Uint8Array) || bytes.byteLength === 0 || bytes.byteLength > 64 * 1024 * 1024) {
        throw new TypeError('expected nonempty Uint8Array of at most 64 MiB');
      }
      const { id } = invoke({ op: 'open_supplement', length: bytes.byteLength, allow: true }, bytes);
      const reader = handle(id);
      return Object.freeze({
        info: () => reader.run('supplement_info'),
        query: query => reader.run('supplement_query', { query: object(query) }),
        close: reader.close,
      });
    },
  });
}
