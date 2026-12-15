# WebAssembly TT reader

The [binding guide](../bindings/event-wasm/README.md) includes runnable
Node and browser examples. The release archive contains the compiled
`wasm32-unknown-unknown` module, ES module loader, TypeScript declarations,
checksums and attribution files. Catalog files are separate. A JavaScript
callback supplies requested bytes. The Rust crate verifies SHA-256, applies
the explicit review gate, decodes compressed years and runs the same
queries as native Node and Python.

## Build and test

Install the bare WebAssembly target with Rustup. Use Node 20 or later
and a system tar implementation. Run from the repository root.

```sh
rustup target add wasm32-unknown-unknown
cargo fmt --manifest-path bindings/event-wasm/Cargo.toml --check
cargo clippy --locked --manifest-path bindings/event-wasm/Cargo.toml --target wasm32-unknown-unknown -- -D warnings
node bindings/event-wasm/build.mjs
```

The build uses the isolated lockfile and collects upstream license files
from the resolved target graph. It tests the files staged in
`bindings/event-wasm/dist/package` before creating a release archive.
Synthetic checks require no private inputs. Supply the following environment
variables to enable additional integration tests.

| Variable | Input |
| --- | --- |
| `VSEPH_WASM_DATA` | Parent of the released `event-mvp` and `aspect-mvp` directories |
| `VSEPH_WASM_NATIVE` | Installed native Node 1.4.0 package directory for direct result comparisons |
| `VSEPH_WASM_FULL=1` | Verify every annual event and aspect shard |
| `VSEPH_WASM_SUPPLEMENT` | Path to the pinned compressed event supplement |

After building, repeat the tests with
`node --test bindings/event-wasm/test/catalog.test.mjs`.
Supplying all four variables checks every annual shard and compares all
84,751 supplemental rows against the native reader in bounded intervals.
With Playwright and Chromium installed, run
`node bindings/event-wasm/test/worker.smoke.mjs` to exercise a dedicated
browser worker with local files. Set `VSEPH_WASM_DATA` as above and
optionally set `VSEPH_CHROMIUM` to a custom Chromium executable.
The shared response limits and scientific warnings apply in WebAssembly.
No browser-side ephemeris calculation or automatic data download occurs.

## Standalone catalog

The separate `vs-event-ephemeris-tt-catalog-1.3.0.zip` distributes the
authenticated TE02 and TT01 pair without a language-specific package.
Use Python 3.11 or later to build it from released annual files.

```sh
python bindings/event-wasm/pack-catalog.py "$VSEPH_WASM_DATA" vs-event-ephemeris-tt-catalog-1.3.0.zip
```

The script checks both pinned manifests, their link, run metadata and
every shard before including them alongside `LICENSE-DATA.md`. It checks
the finished archive and prints the SHA-256 digest. Extract the ZIP and
set `VSEPH_WASM_DATA` to its `data` directory to repeat the integration
tests on the files users will download.
